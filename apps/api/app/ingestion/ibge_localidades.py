"""Carga inicial do cadastro de entes federativos a partir do IBGE.

Fonte oficial: API de Localidades do IBGE, registrada no inventário de
fontes (docs/06-fontes/inventario-fontes-oficiais.md). Somente biblioteca
padrão, sem dependência nova, sem segredo e sem escrita em banco: o módulo
busca a fonte, valida a integridade, transforma em registros normalizados
e, a pedido de quem roda, grava um JSON normalizado e/ou um SQL de carga
inicial para o PostgreSQL local de desenvolvimento.

Regras de honestidade aplicadas aqui:

- a União não tem código IBGE de UF ou de município e nenhum código é
  inventado para ela;
- o Distrito Federal (UF 53) é um único ente do tipo ``federal_district``;
  a localidade "Brasília" (5300108) que a API lista entre os municípios
  não vira município nem duplica o DF, ela é registrada como exclusão
  nomeada no relatório de validação;
- a API reflete a base vigente e não informa vigência histórica, então
  ``valid_from`` e ``valid_to`` ficam nulos com precisão ``unknown`` e
  motivo ``not_provided_by_source``, nunca estimados;
- divergência de contagem ou de integridade vira erro nomeado no
  relatório e código de saída diferente de zero, nunca cobertura
  vendida como completa;
- a composição esperada do cadastro é exigida, não só a coerência com
  a própria resposta: exatamente 26 estados e 1 Distrito Federal, e
  municípios acima de um piso de sanidade registrado. Fonte vazia,
  truncada ou sem o Distrito Federal falha com erro nomeado, sem gerar
  carga declarada íntegra.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request
import uuid
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SOURCE_NAME = "IBGE, API de Localidades"
STATES_URL = "https://servicodados.ibge.gov.br/api/v1/localidades/estados"
MUNICIPALITIES_URL = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"

# Namespace fixo para UUIDs internos determinísticos. O id interno é
# derivado da chave estável do ente (tipo + código oficial, ou "union"),
# o que torna a carga reproduzível e idempotente sem transformar código
# externo em chave primária, conforme o modelo lógico (docs/03-dados).
_ID_NAMESPACE = uuid.UUID("6f9619ff-8b86-d011-b42d-00c04fc964ff")

DF_UF_CODE = "53"
BRASILIA_LOCALITY_CODE = "5300108"

# Composição esperada do cadastro, exigida na validação. Os 26 estados
# mais o Distrito Federal são fato constitucional estável (27 UFs), então
# a exigência é exata. Municípios mudam com o tempo, por isso não se fixa
# a contagem vigente como constante de cobertura completa: o piso de
# 5.000 é só sanidade contra fonte vazia ou truncada. O Brasil tem mais
# de cinco mil municípios há décadas e a contagem vigente passa de
# 5.500, então cair abaixo do piso indica resposta degradada da fonte,
# não mudança legítima do cadastro. Se um dia a contagem real se
# aproximar do piso, ele deve ser revisto com fonte, não afrouxado em
# silêncio.
EXPECTED_STATE_COUNT = 26
EXPECTED_FEDERAL_DISTRICT_COUNT = 1
MIN_MUNICIPALITY_COUNT = 5_000

_UF_CODE_RE = re.compile(r"^\d{2}$")
_MUNICIPALITY_CODE_RE = re.compile(r"^\d{7}$")
_SIGLA_RE = re.compile(r"^[A-Z]{2}$")


def _entity_id(stable_key: str) -> str:
    return str(uuid.uuid5(_ID_NAMESPACE, f"veritasbr:territorial_unit:{stable_key}"))


@dataclass(frozen=True)
class TerritorialUnit:
    """Um ente federativo normalizado, pronto para a camada normalizada."""

    id: str
    type_code: str  # union, state, federal_district ou municipality
    official_name: str
    short_name: str | None
    ibge_code: str | None  # None só para a União, sem código inventado
    parent_id: str | None
    valid_from: str | None = None
    valid_to: str | None = None
    valid_precision: str = "unknown"
    absence_reason: str = "not_provided_by_source"


@dataclass
class ValidationReport:
    """Resultado da validação de integridade contra a resposta da fonte."""

    source_counts: dict[str, int] = field(default_factory=dict)
    loaded_counts: dict[str, int] = field(default_factory=dict)
    excluded: list[dict[str, str]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


@dataclass
class LoadResult:
    units: list[TerritorialUnit]
    report: ValidationReport
    provenance: dict[str, Any]


def _clean_name(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def transform(
    states_payload: Any,
    municipalities_payload: Any,
    *,
    collected_at: datetime,
    states_sha256: str,
    municipalities_sha256: str,
    expected_state_count: int = EXPECTED_STATE_COUNT,
    expected_federal_district_count: int = EXPECTED_FEDERAL_DISTRICT_COUNT,
    min_municipality_count: int = MIN_MUNICIPALITY_COUNT,
) -> LoadResult:
    """Transforma as respostas da fonte em entes validados.

    Não levanta exceção por dado ruim da fonte: acumula erros nomeados no
    relatório e só inclui registros íntegros. Quem chama decide abortar
    quando ``report.ok`` é falso, e a CLI aborta sem gravar saída.

    A composição esperada é exigida por padrão: exatamente
    ``EXPECTED_STATE_COUNT`` estados e ``EXPECTED_FEDERAL_DISTRICT_COUNT``
    Distrito Federal, e pelo menos ``MIN_MUNICIPALITY_COUNT``
    municípios. Os parâmetros de composição existem para fixtures de
    teste em escala reduzida declararem a própria escala; a carga real,
    via CLI, usa sempre os padrões e não os afrouxa.
    """
    report = ValidationReport()
    units: list[TerritorialUnit] = []

    if not isinstance(states_payload, list) or not isinstance(municipalities_payload, list):
        report.errors.append("resposta da fonte não é uma lista JSON nos dois endpoints")
        states_payload = states_payload if isinstance(states_payload, list) else []
        municipalities_payload = (
            municipalities_payload if isinstance(municipalities_payload, list) else []
        )
    report.source_counts = {
        "estados_endpoint": len(states_payload),
        "municipios_endpoint": len(municipalities_payload),
    }

    union = TerritorialUnit(
        id=_entity_id("union"),
        type_code="union",
        official_name="União",
        short_name=None,
        ibge_code=None,
        parent_id=None,
    )
    units.append(union)

    uf_by_code: dict[str, TerritorialUnit] = {}
    seen_uf_codes: set[str] = set()
    uf_code_by_sigla: dict[str, str] = {}
    for raw in states_payload:
        if not isinstance(raw, dict):
            report.errors.append(f"registro de UF não é objeto: {raw!r}")
            continue
        code = str(raw.get("id", ""))
        name = _clean_name(raw.get("nome"))
        sigla = _clean_name(raw.get("sigla"))
        if not _UF_CODE_RE.match(code):
            report.errors.append(f"código de UF fora do formato de 2 dígitos: {code!r}")
            continue
        if code in seen_uf_codes:
            report.errors.append(f"código de UF duplicado na fonte: {code}")
            continue
        seen_uf_codes.add(code)
        if not name:
            report.errors.append(f"UF {code} com nome em branco na fonte")
            continue
        if not _SIGLA_RE.match(sigla):
            report.errors.append(f"UF {code} com sigla fora do formato esperado: {sigla!r}")
            continue
        if sigla in uf_code_by_sigla:
            report.errors.append(
                f"sigla de UF duplicada na fonte: {sigla} "
                f"(UFs {uf_code_by_sigla[sigla]} e {code})"
            )
            continue
        uf_code_by_sigla[sigla] = code
        unit = TerritorialUnit(
            id=_entity_id(f"uf:{code}"),
            type_code="federal_district" if code == DF_UF_CODE else "state",
            official_name=name,
            short_name=sigla,
            ibge_code=code,
            parent_id=union.id,
        )
        uf_by_code[code] = unit
        units.append(unit)

    seen_municipality_codes: set[str] = set()
    for raw in municipalities_payload:
        if not isinstance(raw, dict):
            report.errors.append(f"registro de município não é objeto: {raw!r}")
            continue
        code = str(raw.get("id", ""))
        name = _clean_name(raw.get("nome"))
        if not _MUNICIPALITY_CODE_RE.match(code):
            report.errors.append(f"código de município fora do formato de 7 dígitos: {code!r}")
            continue
        if code in seen_municipality_codes:
            report.errors.append(f"código de município duplicado na fonte: {code}")
            continue
        seen_municipality_codes.add(code)
        if code == BRASILIA_LOCALITY_CODE:
            # Brasília não é município e o DF já entrou como ente
            # distrital. A exclusão nomeada não contorna a validação:
            # duplicidade já foi conferida acima e nome em branco aqui
            # também é erro nomeado, nunca silêncio.
            if not name:
                report.errors.append(
                    f"localidade {code} (Brasília) com nome em branco na fonte"
                )
            report.excluded.append(
                {
                    "ibge_code": code,
                    "name": name,
                    "reason": (
                        "localidade listada pela API entre os municípios, "
                        "mas Brasília não é município; o Distrito Federal "
                        "já é o ente distrital de código 53"
                    ),
                }
            )
            continue
        if not name:
            report.errors.append(f"município {code} com nome em branco na fonte")
            continue
        uf_code = code[:2]
        parent = uf_by_code.get(uf_code)
        if parent is None:
            report.errors.append(
                f"município {code} com prefixo de UF inexistente no cadastro: {uf_code}"
            )
            continue
        if parent.type_code == "federal_district":
            report.errors.append(
                f"município {code} sob o Distrito Federal, que não tem municípios"
            )
            continue
        # Conferência cruzada com a hierarquia declarada pela própria
        # fonte, quando presente: divergência é erro nomeado, não ajuste
        # silencioso. Ausência do campo não derruba o registro principal.
        declared_uf = _declared_uf_code(raw)
        if declared_uf is not None and declared_uf != uf_code:
            report.errors.append(
                f"município {code}: prefixo {uf_code} diverge da UF "
                f"declarada na hierarquia da fonte ({declared_uf})"
            )
            continue
        units.append(
            TerritorialUnit(
                id=_entity_id(f"municipality:{code}"),
                type_code="municipality",
                official_name=name,
                short_name=None,
                ibge_code=code,
                parent_id=parent.id,
            )
        )

    for type_code in ("union", "state", "federal_district", "municipality"):
        report.loaded_counts[type_code] = sum(1 for u in units if u.type_code == type_code)

    # Composição esperada do cadastro, independente da própria resposta
    # da fonte: sem isto, fonte vazia, truncada ou sem o Distrito
    # Federal passaria como carga íntegra.
    if report.loaded_counts["state"] != expected_state_count:
        report.errors.append(
            "composição esperada não atendida: esperados "
            f"{expected_state_count} estados (state), carregados "
            f"{report.loaded_counts['state']}"
        )
    if report.loaded_counts["federal_district"] != expected_federal_district_count:
        report.errors.append(
            "composição esperada não atendida: esperado "
            f"{expected_federal_district_count} Distrito Federal "
            f"(federal_district), carregados "
            f"{report.loaded_counts['federal_district']}"
        )
    if report.loaded_counts["municipality"] < min_municipality_count:
        report.errors.append(
            "composição esperada não atendida: municípios carregados "
            f"({report.loaded_counts['municipality']}) abaixo do piso de "
            f"sanidade registrado ({min_municipality_count}), fonte "
            "vazia, truncada ou degradada"
        )

    expected_municipalities = (
        report.source_counts["municipios_endpoint"] - len(report.excluded)
    )
    if report.loaded_counts["municipality"] != expected_municipalities and not report.errors:
        report.errors.append(
            "contagem de municípios carregados diverge da fonte sem erro "
            f"nomeado: carregados {report.loaded_counts['municipality']}, "
            f"esperados {expected_municipalities}"
        )
    loaded_ufs = report.loaded_counts["state"] + report.loaded_counts["federal_district"]
    if loaded_ufs != report.source_counts["estados_endpoint"] and not report.errors:
        report.errors.append(
            "contagem de UFs carregadas diverge da fonte sem erro nomeado: "
            f"carregadas {loaded_ufs}, fonte {report.source_counts['estados_endpoint']}"
        )

    provenance = {
        "source_name": SOURCE_NAME,
        "source_urls": [STATES_URL, MUNICIPALITIES_URL],
        "collected_at": collected_at.astimezone(UTC).isoformat(),
        "content_sha256": {
            STATES_URL: states_sha256,
            MUNICIPALITIES_URL: municipalities_sha256,
        },
        "coverage_note": (
            "base vigente na data da coleta, sem vigência histórica; "
            "cobertura histórica não é afirmada"
        ),
    }
    return LoadResult(units=units, report=report, provenance=provenance)


def _declared_uf_code(raw_municipality: dict[str, Any]) -> str | None:
    """Extrai a UF declarada na hierarquia da fonte, se ela vier."""
    try:
        uf = raw_municipality["microrregiao"]["mesorregiao"]["UF"]
        code = str(uf["id"])
    except (KeyError, TypeError):
        return None
    return code if _UF_CODE_RE.match(code) else None


def fetch_json(url: str, *, timeout: float = 60.0) -> tuple[Any, str]:
    """Busca um endpoint oficial e devolve (JSON, sha256 do corpo bruto)."""
    request = urllib.request.Request(
        url, headers={"User-Agent": "VeritasBrasil/0.1 (transparencia publica)"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read()
    return json.loads(body.decode("utf-8")), hashlib.sha256(body).hexdigest()


def load_from_source(*, collected_at: datetime | None = None) -> LoadResult:
    states, states_hash = fetch_json(STATES_URL)
    municipalities, municipalities_hash = fetch_json(MUNICIPALITIES_URL)
    return transform(
        states,
        municipalities,
        collected_at=collected_at or datetime.now(UTC),
        states_sha256=states_hash,
        municipalities_sha256=municipalities_hash,
    )


def to_dataset(result: LoadResult) -> dict[str, Any]:
    """Serializa o resultado normalizado com proveniência e validação."""
    return {
        "provenance": result.provenance,
        "validation": {
            "ok": result.report.ok,
            "source_counts": result.report.source_counts,
            "loaded_counts": result.report.loaded_counts,
            "excluded": result.report.excluded,
            "errors": result.report.errors,
        },
        "territorial_units": [asdict(unit) for unit in result.units],
    }


def _sql_text(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'"


def to_sql(result: LoadResult) -> str:
    """Gera o SQL de carga inicial, idempotente, para a migration 0001.

    Versões entram como ``draft``: nada aqui se declara aprovado nem
    publicável, a aprovação editorial é etapa própria do modelo.

    Recusa resultado com erro de validação: gerar SQL com
    ``status='loaded'`` a partir de relatório inválido gravaria
    proveniência falsa, então a função levanta ``ValueError`` nomeando
    os erros em vez de depender de quem chama conferir antes.
    """
    if not result.report.ok:
        raise ValueError(
            "carga com erro de integridade não gera SQL 'loaded': "
            + "; ".join(result.report.errors)
        )
    run_id = str(
        uuid.uuid5(
            _ID_NAMESPACE,
            "veritasbr:ingestion_run:"
            + result.provenance["content_sha256"][STATES_URL]
            + ":"
            + result.provenance["content_sha256"][MUNICIPALITIES_URL],
        )
    )
    lines = [
        "-- Carga inicial de entes federativos, gerada por",
        "-- apps/api/app/ingestion/ibge_localidades.py a partir da fonte",
        "-- oficial registrada em docs/03-dados/cadastro-entes-federativos.md.",
        "-- Idempotente: rodar de novo com a mesma fonte não duplica linhas.",
        "BEGIN;",
        "INSERT INTO bruto.ingestion_runs",
        "    (id, source_name, source_urls, collected_at, content_sha256,",
        "     source_counts, loaded_counts, status)",
        "VALUES (",
        f"    {_sql_text(run_id)}, {_sql_text(SOURCE_NAME)},",
        f"    ARRAY[{_sql_text(STATES_URL)}, {_sql_text(MUNICIPALITIES_URL)}],",
        f"    {_sql_text(result.provenance['collected_at'])}::timestamptz,",
        f"    {_sql_text(json.dumps(result.provenance['content_sha256']))}::jsonb,",
        f"    {_sql_text(json.dumps(result.report.source_counts))}::jsonb,",
        f"    {_sql_text(json.dumps(result.report.loaded_counts))}::jsonb,",
        "    'loaded'",
        ") ON CONFLICT (id) DO NOTHING;",
    ]
    for unit in result.units:
        lines += [
            "INSERT INTO normalizado.entities (id, entity_type, recorded_at)",
            f"VALUES ({_sql_text(unit.id)}, 'territorial_unit', now())",
            "ON CONFLICT (id) DO NOTHING;",
            "INSERT INTO normalizado.territorial_units (id, recorded_at)",
            f"VALUES ({_sql_text(unit.id)}, now()) ON CONFLICT (id) DO NOTHING;",
            "INSERT INTO normalizado.territorial_unit_versions",
            "    (id, territorial_unit_id, type_code, official_name, short_name,",
            "     status_code, valid_from, valid_to, valid_precision, absence_reason,",
            "     origin_kind, ingestion_run_id, review_status, recorded_at)",
            "VALUES (",
            f"    {_sql_text(str(uuid.uuid5(_ID_NAMESPACE, 'version:' + unit.id)))},",
            f"    {_sql_text(unit.id)}, {_sql_text(unit.type_code)},",
            f"    {_sql_text(unit.official_name)}, {_sql_text(unit.short_name)},",
            "    'active', NULL, NULL, 'unknown', 'not_provided_by_source',",
            f"    'ingested_transformation', {_sql_text(run_id)}, 'draft', now()",
            ") ON CONFLICT (id) DO NOTHING;",
        ]
        if unit.ibge_code is not None:
            identifier_type = (
                "municipality_code" if unit.type_code == "municipality" else "state_code"
            )
            lines += [
                "INSERT INTO normalizado.external_identifiers",
                "    (id, entity_id, issuer_code, identifier_type, value,",
                "     origin_kind, ingestion_run_id, review_status, recorded_at)",
                "VALUES (",
                "    "
                + _sql_text(
                    str(uuid.uuid5(_ID_NAMESPACE, f"identifier:IBGE:{unit.ibge_code}"))
                )
                + ",",
                f"    {_sql_text(unit.id)}, 'IBGE', {_sql_text(identifier_type)},",
                f"    {_sql_text(unit.ibge_code)}, 'ingested_transformation',",
                f"    {_sql_text(run_id)}, 'draft', now()",
                ") ON CONFLICT (id) DO NOTHING;",
            ]
        if unit.parent_id is not None:
            lines += [
                "INSERT INTO normalizado.territorial_relations",
                "    (id, child_unit_id, parent_unit_id, relation_type,",
                "     origin_kind, ingestion_run_id, review_status, recorded_at)",
                "VALUES (",
                "    "
                + _sql_text(
                    str(
                        uuid.uuid5(
                            _ID_NAMESPACE, f"relation:{unit.id}:{unit.parent_id}"
                        )
                    )
                )
                + ",",
                f"    {_sql_text(unit.id)}, {_sql_text(unit.parent_id)}, 'part_of',",
                f"    'ingested_transformation', {_sql_text(run_id)}, 'draft', now()",
                ") ON CONFLICT (id) DO NOTHING;",
            ]
    lines.append("COMMIT;")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Carga inicial de entes federativos da API de Localidades do IBGE."
    )
    parser.add_argument("--output", type=Path, help="grava o JSON normalizado neste caminho")
    parser.add_argument("--sql-output", type=Path, help="grava o SQL de carga neste caminho")
    args = parser.parse_args(argv)

    result = load_from_source()
    report = result.report
    print(f"fonte: {SOURCE_NAME}")
    print(f"coletado_em: {result.provenance['collected_at']}")
    for url, digest in result.provenance["content_sha256"].items():
        print(f"sha256 {url} {digest}")
    print(f"contagens da fonte: {report.source_counts}")
    print(f"contagens carregadas: {report.loaded_counts}")
    for excluded in report.excluded:
        print(f"excluído nomeado: {excluded['ibge_code']} {excluded['name']}")
    if not report.ok:
        for error in report.errors:
            print(f"ERRO de integridade: {error}", file=sys.stderr)
        print("carga abortada, nenhuma saída gravada", file=sys.stderr)
        return 1
    if args.output:
        args.output.write_text(
            json.dumps(to_dataset(result), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"JSON normalizado gravado em {args.output}")
    if args.sql_output:
        args.sql_output.write_text(to_sql(result), encoding="utf-8")
        print(f"SQL de carga gravado em {args.sql_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
