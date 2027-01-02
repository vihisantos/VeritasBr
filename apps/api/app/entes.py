"""API pública somente leitura de entes federativos, issue #11.

Serve o artefato normalizado produzido pela ingestão do IBGE
(``normalizado.json`` de ``app.ingestion.pipeline``, formato de
``app.ingestion.ibge_localidades.to_dataset``), cujo caminho vem da
configuração ``VERITASBR_ENTES_DATASET_PATH``. Sem banco, sem segredo
e sem rota de escrita.

Honestidade do dado, como gate:

- nenhum ente é inventado e nenhum valor ausente é estimado, o que a
  fonte não informou vai nulo com o motivo registrado no artefato;
- artefato ausente, não configurado ou inválido não vira lista vazia
  nem dado presumido, as rotas respondem 503 nomeando o estado;
- só se serve artefato na forma conhecida que a ingestão produz,
  proveniência da fonte oficial do IBGE Localidades com as URLs e
  os hashes dos dois endpoints, validação aprovada sem erros,
  contagens da fonte e dos carregados obrigatórias e conferidas
  contra os registros, hierarquia e composição revalidadas e
  vigência só na forma ausente registrada, então toda resposta
  carrega a proveniência da coleta que sustenta o dado. Artefato
  fora dessa forma é recusado com 503, nunca servido torto. O gate
  confere a forma conhecida, ele não autentica o arquivo
  provisionado pelo operador, limite nomeado na documentação;
- cobertura parcial nunca é vendida como completa, exclusões nomeadas
  da ingestão, como Brasília (5300108) fora dos municípios com o
  Distrito Federal (53) como ente distrital, vão declaradas na
  resposta e no detalhe do código excluído;
- a União não tem código IBGE e nenhum é inventado para ela, o
  detalhe dela é pelo alias ``uniao``, declarado como alias.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse

TYPE_CODES = ("union", "state", "federal_district", "municipality")
_TYPE_ORDER = {type_code: index for index, type_code in enumerate(TYPE_CODES)}
_UF_CODE_RE = re.compile(r"^\d{2}$")
_MUNICIPALITY_CODE_RE = re.compile(r"^\d{7}$")
_SIGLA_RE = re.compile(r"^[A-Z]{2}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
BRASILIA_LOCALITY_CODE = "5300108"
MAX_PAGE_SIZE = 200

# Forma conhecida da proveniência que a ingestão produz, travada no
# gate. Se a ingestão mudar de fonte, URL ou texto, este gate muda
# junto, em vez de servir forma desconhecida com rótulo.
EXPECTED_SOURCE_NAME = "IBGE, API de Localidades"
EXPECTED_SOURCE_URLS = [
    "https://servicodados.ibge.gov.br/api/v1/localidades/estados",
    "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
]
EXPECTED_COVERAGE_NOTE = (
    "base vigente na data da coleta, sem vigência histórica; "
    "cobertura histórica não é afirmada"
)
EXPECTED_EXCLUDED = [
    {
        "ibge_code": BRASILIA_LOCALITY_CODE,
        "name": "Brasília",
        "reason": (
            "localidade listada pela API entre os municípios, "
            "mas Brasília não é município; o Distrito Federal "
            "já é o ente distrital de código 53"
        ),
    }
]
# Conjunto real de UFs, código IBGE para sigla. Código fora do
# conjunto, sigla trocada ou duplicada e DF fora do código 53 são
# recusados, nenhum ente inventado é servido.
UF_SIGLA_BY_CODE = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA",
    "16": "AP", "17": "TO", "21": "MA", "22": "PI", "23": "CE",
    "24": "RN", "25": "PB", "26": "PE", "27": "AL", "28": "SE",
    "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP",
    "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT",
    "52": "GO", "53": "DF",
}
DF_UF_CODE = "53"
_UNIT_KEYS = {
    "id", "type_code", "official_name", "short_name", "ibge_code",
    "parent_id", "valid_from", "valid_to", "valid_precision",
    "absence_reason",
}
# Coleta plausível desta fonte, com folga pequena para relógio.
_EARLIEST_COLLECTION = datetime(2020, 1, 1, tzinfo=UTC)
_CLOCK_SKEW = timedelta(minutes=5)


class _DatasetUnavailable(Exception):
    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason
        self.message = message


def _error(status_code: int, code: str, message: str, **extra: Any) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, **extra}},
    )


def _unavailable(exc: _DatasetUnavailable) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={
            "error": {
                "code": "entes_dataset_unavailable",
                "message": exc.message,
                "reason": exc.reason,
            },
            "dataset": {
                "status": "unavailable",
                "reason": exc.reason,
                "published_data_label_available": False,
                "published_data_label_reason": (
                    "no_valid_normalized_artifact_loaded"
                ),
            },
        },
    )


def _invalid(message: str) -> _DatasetUnavailable:
    return _DatasetUnavailable("invalid_artifact", message)


def _validate_provenance(provenance: Any) -> dict[str, Any]:
    """Trava a forma conhecida da proveniência IBGE da ingestão.

    Fonte, URLs oficiais, nota de cobertura e chaves são exatas, os
    hashes são dos dois endpoints e a coleta tem fuso e data
    plausível, sem coleta futura. Isto confere a forma, não
    autentica o arquivo provisionado pelo operador.
    """
    if not isinstance(provenance, dict):
        raise _invalid("Artefato sem proveniência registrada não é servido")
    if set(provenance) != {
        "source_name", "source_urls", "collected_at", "content_sha256",
        "coverage_note",
    }:
        raise _invalid("Proveniência fora da forma conhecida não é servida")
    if provenance.get("source_name") != EXPECTED_SOURCE_NAME:
        raise _invalid("Proveniência de fonte fora da oficial não é servida")
    if provenance.get("source_urls") != EXPECTED_SOURCE_URLS:
        raise _invalid("Proveniência sem as URLs oficiais do IBGE não é servida")
    if provenance.get("coverage_note") != EXPECTED_COVERAGE_NOTE:
        raise _invalid("Nota de cobertura fora da forma conhecida não é servida")
    collected_at = provenance.get("collected_at")
    if not isinstance(collected_at, str):
        raise _invalid("Proveniência sem data de coleta não é servida")
    try:
        collected = datetime.fromisoformat(collected_at)
    except ValueError:
        raise _invalid("Data de coleta da proveniência fora do formato ISO") from None
    if collected.tzinfo is None:
        raise _invalid("Data de coleta sem fuso horário não é servida")
    if collected < _EARLIEST_COLLECTION or collected > datetime.now(UTC) + _CLOCK_SKEW:
        raise _invalid("Data de coleta implausível ou futura não é servida")
    hashes = provenance.get("content_sha256")
    if (
        not isinstance(hashes, dict)
        or set(hashes) != set(EXPECTED_SOURCE_URLS)
        or not all(
            isinstance(value, str) and _SHA256_RE.match(value)
            for value in hashes.values()
        )
    ):
        raise _invalid(
            "Proveniência sem sha256 dos dois endpoints oficiais não é servida"
        )
    return provenance


def _validate_units(units: Any) -> list[dict[str, Any]]:
    """Revalida hierarquia e composição, não só formato de código."""
    if not isinstance(units, list) or not units:
        raise _invalid("Artefato sem registros de entes não é servido")
    seen_ids: set[str] = set()
    seen_codes: set[str] = set()
    seen_siglas: set[str] = set()
    for unit in units:
        if not isinstance(unit, dict) or set(unit) != _UNIT_KEYS:
            raise _invalid("Registro de ente fora da forma conhecida")
        unit_id = unit.get("id")
        type_code = unit.get("type_code")
        official_name = unit.get("official_name")
        short_name = unit.get("short_name")
        ibge_code = unit.get("ibge_code")
        parent_id = unit.get("parent_id")
        if not isinstance(unit_id, str) or not unit_id or unit_id in seen_ids:
            raise _invalid("Registro de ente sem id único")
        seen_ids.add(unit_id)
        if type_code not in TYPE_CODES:
            raise _invalid(f"Tipo de ente fora do cadastro: {type_code!r}")
        if not isinstance(official_name, str) or not official_name.strip():
            raise _invalid("Registro de ente sem nome oficial")
        if parent_id is not None and not isinstance(parent_id, str):
            raise _invalid("Vínculo de ente pai fora do formato esperado")
        # A fonte deste corte nunca informa vigência, a única forma
        # que a ingestão produz é ausência registrada. Vigência
        # inventada é recusada, nunca servida como registrada.
        if (
            unit.get("valid_from") is not None
            or unit.get("valid_to") is not None
            or unit.get("valid_precision") != "unknown"
            or unit.get("absence_reason") != "not_provided_by_source"
        ):
            raise _invalid(
                "Vigência fora da forma que a fonte informa não é servida"
            )
        if type_code == "union":
            if ibge_code is not None:
                raise _invalid("União com código IBGE não é servida, código não existe")
            if official_name != "União" or short_name is not None:
                raise _invalid("União fora da forma conhecida não é servida")
            if parent_id is not None:
                raise _invalid("União com ente pai não é servida")
        elif type_code in ("state", "federal_district"):
            if not isinstance(ibge_code, str) or not _UF_CODE_RE.match(ibge_code):
                raise _invalid("UF sem código IBGE de 2 dígitos não é servida")
            if ibge_code not in UF_SIGLA_BY_CODE:
                raise _invalid(f"Código de UF fora do conjunto real: {ibge_code}")
            if (type_code == "federal_district") != (ibge_code == DF_UF_CODE):
                raise _invalid("Distrito Federal fora do código 53 não é servido")
            if short_name != UF_SIGLA_BY_CODE[ibge_code]:
                raise _invalid("Sigla de UF divergente do código não é servida")
            if short_name in seen_siglas:
                raise _invalid(f"Sigla de UF duplicada no artefato: {short_name}")
            seen_siglas.add(short_name)
        else:
            if not isinstance(ibge_code, str) or not _MUNICIPALITY_CODE_RE.match(
                ibge_code
            ):
                raise _invalid("Município sem código IBGE de 7 dígitos não é servido")
            if ibge_code == BRASILIA_LOCALITY_CODE:
                raise _invalid(
                    "Brasília como município duplicaria o Distrito Federal, "
                    "artefato recusado"
                )
            if short_name is not None:
                raise _invalid("Município com nome curto fora da forma conhecida")
        if ibge_code is not None:
            if ibge_code in seen_codes:
                raise _invalid(f"Código IBGE duplicado no artefato: {ibge_code}")
            seen_codes.add(ibge_code)
    by_id = {unit["id"]: unit for unit in units}
    counts = {
        type_code: sum(1 for unit in units if unit["type_code"] == type_code)
        for type_code in TYPE_CODES
    }
    if counts["union"] != 1:
        raise _invalid("Artefato sem exatamente uma União não é servido")
    if counts["federal_district"] != 1:
        raise _invalid("Artefato sem exatamente um Distrito Federal não é servido")
    if counts["state"] < 1 or counts["municipality"] < 1:
        raise _invalid("Artefato sem estado ou sem município não é servido")
    union = next(unit for unit in units if unit["type_code"] == "union")
    for unit in units:
        parent_id = unit.get("parent_id")
        if unit["type_code"] == "union":
            continue
        parent = by_id.get(parent_id or "")
        if parent is None:
            raise _invalid("Ente com pai ausente no artefato não é servido")
        if unit["type_code"] in ("state", "federal_district"):
            if parent["id"] != union["id"]:
                raise _invalid("UF fora da hierarquia da União não é servida")
        else:
            # Pai é o estado do prefixo do código IBGE. Município sob
            # outra UF ou sob o DF, que não tem municípios, é recusado.
            if parent["type_code"] != "state":
                raise _invalid("Município sem estado pai não é servido")
            if unit["ibge_code"][:2] != parent["ibge_code"]:
                raise _invalid(
                    "Município com prefixo divergente da UF pai não é servido"
                )
    return units


def _count(value: Any) -> int | None:
    """Contagem válida é inteiro não negativo, booleano não conta."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _validate_dataset(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict) or set(payload) != {
        "provenance", "validation", "territorial_units",
    }:
        raise _invalid("Artefato normalizado fora da forma conhecida")
    provenance = _validate_provenance(payload.get("provenance"))
    validation = payload.get("validation")
    if not isinstance(validation, dict) or set(validation) != {
        "ok", "source_counts", "loaded_counts", "excluded", "errors",
    }:
        raise _invalid("Validação fora da forma conhecida não é servida")
    if validation.get("ok") is not True or validation.get("errors") != []:
        raise _invalid(
            "Artefato sem validação de ingestão aprovada não é servido"
        )
    units = _validate_units(payload.get("territorial_units"))
    actual = {
        type_code: sum(1 for unit in units if unit["type_code"] == type_code)
        for type_code in TYPE_CODES
    }
    loaded_counts = validation.get("loaded_counts")
    if (
        not isinstance(loaded_counts, dict)
        or set(loaded_counts) != set(TYPE_CODES)
        or any(_count(loaded_counts[t]) != actual[t] for t in TYPE_CODES)
    ):
        raise _invalid(
            "Contagem de carregados ausente, incompleta ou divergente "
            "dos registros não é servida"
        )
    # A única exclusão que a ingestão produz é Brasília nomeada. Sem
    # ela a cobertura parcial some e o 5.570 de 5.571 da coleta real
    # deixaria de ser declarado, então exclusão ausente, malformada
    # ou desconhecida recusa o artefato inteiro.
    if validation.get("excluded") != EXPECTED_EXCLUDED:
        raise _invalid(
            "Exclusão nomeada de Brasília ausente ou malformada não é servida"
        )
    excluded = validation["excluded"]
    source_counts = validation.get("source_counts")
    if (
        not isinstance(source_counts, dict)
        or set(source_counts) != {"estados_endpoint", "municipios_endpoint"}
        or _count(source_counts.get("estados_endpoint"))
        != actual["state"] + actual["federal_district"]
        or _count(source_counts.get("municipios_endpoint"))
        != actual["municipality"] + len(excluded)
    ):
        raise _invalid(
            "Contagem da fonte ausente ou divergente de carregados mais "
            "excluídos não é servida"
        )
    return {
        "provenance": provenance,
        "validation": validation,
        "units": sorted(
            units,
            key=lambda unit: (
                _TYPE_ORDER[unit["type_code"]],
                unit["ibge_code"] or "",
                unit["official_name"],
            ),
        ),
    }


class _DatasetStore:
    """Carrega o artefato com cache pelo sha256 do conteúdo.

    O arquivo é lido a cada carga e o cache só vale para o mesmo
    conteúdo, troca preservando tamanho e mtime não serve artefato
    velho e arquivo removido responde indisponível.
    """

    def __init__(self, dataset_path: str | None) -> None:
        self._path = Path(dataset_path) if dataset_path else None
        self._cache_key: tuple[str, str] | None = None
        self._cache: dict[str, Any] | None = None

    def load(self) -> dict[str, Any]:
        if self._path is None:
            raise _DatasetUnavailable(
                "not_configured",
                "Nenhum artefato normalizado de entes configurado, "
                "dado de ente ainda não publicado por esta API",
            )
        try:
            raw = self._path.read_bytes()
        except FileNotFoundError:
            raise _DatasetUnavailable(
                "not_found",
                "Artefato normalizado de entes configurado não encontrado, "
                "dado de ente ainda não publicado por esta API",
            ) from None
        except OSError:
            raise _invalid(
                "Artefato normalizado de entes ilegível não é servido"
            ) from None
        cache_key = (str(self._path), hashlib.sha256(raw).hexdigest())
        if self._cache is not None and self._cache_key == cache_key:
            return self._cache
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise _invalid(
                "Artefato normalizado de entes ilegível não é servido"
            ) from None
        dataset = _validate_dataset(payload)
        self._cache_key = cache_key
        self._cache = dataset
        return dataset


def _coverage(dataset: dict[str, Any]) -> dict[str, Any]:
    """Cobertura já validada no gate, sempre parcial e nomeada."""
    validation = dataset["validation"]
    excluded = validation["excluded"]
    loaded_counts = {
        type_code: sum(
            1 for unit in dataset["units"] if unit["type_code"] == type_code
        )
        for type_code in TYPE_CODES
    }
    source_counts = validation["source_counts"]
    municipalities_in_source = source_counts["municipios_endpoint"]
    names = ", ".join(item["name"] for item in excluded)
    return {
        "status": "partial",
        "text": (
            f"Cobertura parcial: {loaded_counts['municipality']} de "
            f"{municipalities_in_source} localidades do endpoint de "
            f"municípios servidas como município; exclusões nomeadas: {names}"
        ),
        "loaded_counts": loaded_counts,
        "source_counts": source_counts,
        "excluded": excluded,
    }


def _dataset_block(dataset: dict[str, Any]) -> dict[str, Any]:
    provenance = dataset["provenance"]
    coverage = _coverage(dataset)
    return {
        "status": "available",
        "provenance": provenance,
        "coverage": coverage,
        "published_data_label_available": True,
        "published_data_label": {
            "source_name": provenance["source_name"],
            "source_urls": provenance["source_urls"],
            "collected_at": provenance["collected_at"],
            "content_sha256": provenance["content_sha256"],
            "coverage_status": coverage["status"],
            "coverage_text": coverage["text"],
        },
    }


def _summary(unit: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": unit["id"],
        "type_code": unit["type_code"],
        "official_name": unit["official_name"],
        "short_name": unit.get("short_name"),
        "ibge_code": unit.get("ibge_code"),
        "parent_id": unit.get("parent_id"),
    }


def _detail(dataset: dict[str, Any], unit: dict[str, Any]) -> dict[str, Any]:
    by_id = {item["id"]: item for item in dataset["units"]}
    parent = by_id.get(unit.get("parent_id") or "")
    children = [
        item for item in dataset["units"] if item.get("parent_id") == unit["id"]
    ]
    payload = _summary(unit)
    payload.update(
        {
            "valid_from": unit.get("valid_from"),
            "valid_to": unit.get("valid_to"),
            "valid_precision": unit.get("valid_precision", "unknown"),
            "absence_reason": unit.get("absence_reason"),
            "parent": _summary(parent) if parent is not None else None,
            "children_count": len(children),
            "dataset": _dataset_block(dataset),
        }
    )
    return payload


def register_entes_routes(app: FastAPI, dataset_path: str | None = None) -> None:
    """Registra GET /entes e GET /entes/{codigo}, somente leitura."""
    store = _DatasetStore(dataset_path)

    @app.get("/entes")
    def list_entes(
        tipo: str | None = Query(default=None),
        uf: str | None = Query(default=None),
        pagina: str = Query(default="1"),
        por_pagina: str = Query(default="50"),
    ):
        tipo_normalized = tipo.strip().lower() if tipo is not None else None
        if tipo_normalized is not None and tipo_normalized not in TYPE_CODES:
            return _error(
                422,
                "invalid_type_filter",
                f"Tipo de ente fora do cadastro: {tipo}",
                tipo=tipo,
                allowed=list(TYPE_CODES),
            )
        uf_normalized = uf.strip().upper() if uf is not None else None
        if uf_normalized is not None and not (
            _SIGLA_RE.match(uf_normalized) or _UF_CODE_RE.match(uf_normalized)
        ):
            return _error(
                422,
                "invalid_uf_filter",
                f"UF fora do formato de sigla ou código de 2 dígitos: {uf}",
                uf=uf,
            )
        # Paginação é conferida aqui, não pelo formato padrão do
        # framework, para todo erro sair no error.code estruturado.
        if not (
            re.fullmatch(r"-?\d+", pagina.strip())
            and re.fullmatch(r"-?\d+", por_pagina.strip())
        ):
            return _error(
                422,
                "invalid_pagination",
                "Página e tamanho de página são inteiros, página a "
                f"partir de 1 e tamanho entre 1 e {MAX_PAGE_SIZE}",
                pagina=pagina,
                por_pagina=por_pagina,
            )
        pagina_num = int(pagina)
        por_pagina_num = int(por_pagina)
        if pagina_num < 1 or not 1 <= por_pagina_num <= MAX_PAGE_SIZE:
            return _error(
                422,
                "invalid_pagination",
                "Página a partir de 1 e tamanho de página entre 1 e "
                f"{MAX_PAGE_SIZE}",
                pagina=pagina_num,
                por_pagina=por_pagina_num,
            )
        try:
            dataset = store.load()
        except _DatasetUnavailable as exc:
            return _unavailable(exc)
        units = dataset["units"]
        if uf_normalized is not None:
            uf_unit = next(
                (
                    unit
                    for unit in units
                    if unit["type_code"] in ("state", "federal_district")
                    and uf_normalized
                    in (unit.get("short_name"), unit.get("ibge_code"))
                ),
                None,
            )
            if uf_unit is None:
                return _error(
                    404,
                    "uf_not_found",
                    f"UF fora do cadastro servido: {uf_normalized}",
                    uf=uf_normalized,
                )
            units = [
                unit
                for unit in units
                if unit["id"] == uf_unit["id"]
                or unit.get("parent_id") == uf_unit["id"]
            ]
        if tipo_normalized is not None:
            units = [
                unit for unit in units if unit["type_code"] == tipo_normalized
            ]
        total = len(units)
        start = (pagina_num - 1) * por_pagina_num
        page = units[start : start + por_pagina_num]
        return {
            "total": total,
            "pagina": pagina_num,
            "por_pagina": por_pagina_num,
            "total_paginas": (total + por_pagina_num - 1) // por_pagina_num,
            "filters": {"tipo": tipo_normalized, "uf": uf_normalized},
            "items": [_summary(unit) for unit in page],
            "dataset": _dataset_block(dataset),
        }

    @app.get("/entes/{codigo}")
    def detail_ente(codigo: str):
        normalized = codigo.strip().lower()
        if normalized != "uniao" and not (
            _UF_CODE_RE.match(normalized) or _MUNICIPALITY_CODE_RE.match(normalized)
        ):
            return _error(
                422,
                "invalid_ibge_code",
                "Código fora do formato IBGE de UF (2 dígitos) ou de "
                f"município (7 dígitos): {codigo}",
                codigo=codigo,
            )
        try:
            dataset = store.load()
        except _DatasetUnavailable as exc:
            return _unavailable(exc)
        if normalized == "uniao":
            unit = next(
                (item for item in dataset["units"] if item["type_code"] == "union"),
                None,
            )
            if unit is None:
                return _error(
                    404,
                    "ente_not_found",
                    "União ausente no artefato servido, nenhum ente inventado",
                    codigo=codigo,
                )
            payload = _detail(dataset, unit)
            payload["alias"] = "uniao"
            payload["alias_note"] = (
                "Alias de rota, a União não tem código IBGE e nenhum foi "
                "inventado para ela"
            )
            return payload
        unit = next(
            (
                item
                for item in dataset["units"]
                if item.get("ibge_code") == normalized
            ),
            None,
        )
        if unit is None:
            excluded = next(
                (
                    item
                    for item in dataset["validation"].get("excluded") or []
                    if isinstance(item, dict)
                    and str(item.get("ibge_code")) == normalized
                ),
                None,
            )
            if excluded is not None:
                return _error(
                    404,
                    "ente_excluded_named",
                    f"{excluded.get('name')} ({normalized}) não é ente "
                    "servido: "
                    f"{excluded.get('reason')}",
                    codigo=normalized,
                    excluded=excluded,
                )
            return _error(
                404,
                "ente_not_found",
                f"Ente fora do cadastro servido: {normalized}",
                codigo=normalized,
            )
        return _detail(dataset, unit)
