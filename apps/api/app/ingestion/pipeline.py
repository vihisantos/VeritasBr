"""Pipeline de ingestão federal, primeiro corte da issue #13.

Orquestra, sem reescrever o loader da #11
(``app.ingestion.ibge_localidades``), as etapas de uma coleta de fonte
federal aprovada no catálogo da #12 (``app.catalog``):

1. gate do catálogo: só fonte com status ``approved_initial_ingestion``
   e URL oficial entra; fonte inventariada, pendente ou fora do
   catálogo é recusada antes de qualquer coleta;
2. coleta injetável dos artefatos brutos (rede só quando o coletor
   padrão é chamado), com hash SHA-256 do corpo bruto e metadados de
   proveniência ligáveis ao catálogo pelo slug;
3. validação de composição reaproveitando ``transform`` do loader,
   sem afrouxar a composição esperada na coleta real;
4. relatório de qualidade estruturado: contagens por tipo, cobertura
   parcial nomeada, ausências e duplicidades;
5. artefato de carga determinístico (SQL) só quando a validação
   passa, com vínculo da coleta ao catálogo e linhas de artefato da
   migration 0002. Sem banco provisionado, nada aqui conecta em banco
   nem inventa credencial ou fornecedor: o SQL é artefato para
   aplicação manual no PostgreSQL de desenvolvimento, depois das
   migrations 0001 e 0002, e as versões nascem ``draft``, nunca
   publicáveis sem revisão editorial própria.

Falha em qualquer etapa gera estado de execução ``failed``, registro
de alerta estruturado e nenhuma carga: parcial inválido nunca vira
carga publicável nem é marcado como íntegro. Cobertura completa nunca
é afirmada a partir do próprio endpoint: com exclusão nomeada ela é
``partial`` nomeando a falta; sem exclusão ela é ``unknown``, porque
completude contra o mundo real não se prova com a própria resposta.

Somente biblioteca padrão, sem segredo e sem escrita por padrão: a CLI
é dry-run até receber ``--output-dir`` sem ``--dry-run``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.catalog import catalog_uuid, get_entry, validate_catalog
from app.catalog.models import CatalogEntry
from app.ingestion import ibge_localidades as loader

SCHEMA_VERSION = 1
APPROVED_STATUS = "approved_initial_ingestion"
TRANSFORMATION_NAME = "ibge-localidades-ingestao-federal"
TRANSFORMATION_VERSION = "1"
TRANSFORMATION_CODE_REF = "apps/api/app/ingestion/pipeline.py"

# Fontes aprovadas com coletor implementado neste corte. Fonte aprovada
# sem coletor é recusada com erro nomeado, nunca coletada por analogia.
SUPPORTED_SOURCES = frozenset({"ibge-localidades"})

# Namespace dos IDs próprios do pipeline (artefatos e execuções com
# falha), derivado de forma reproduzível e fixo por construção.
_PIPELINE_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "urn:veritasbr:ingestao-federal")

# Coletor injetável: recebe a URL oficial e devolve o corpo bruto.
Fetcher = Callable[[str], bytes]


@dataclass(frozen=True)
class RawArtifact:
    """Artefato bruto coletado, unidade de integridade da coleta."""

    url: str
    body: bytes
    sha256: str
    byte_size: int
    media_type: str = "application/json"

    @classmethod
    def from_body(cls, url: str, body: bytes) -> RawArtifact:
        return cls(
            url=url,
            body=body,
            sha256=hashlib.sha256(body).hexdigest(),
            byte_size=len(body),
        )

    def metadata(self) -> dict[str, Any]:
        """Metadados de proveniência, sem o corpo bruto."""
        return {
            "url": self.url,
            "sha256": self.sha256,
            "hash_algorithm": "sha256",
            "byte_size": self.byte_size,
            "media_type": self.media_type,
        }


@dataclass
class PipelineResult:
    """Estado da execução: sucesso com carga ou falha com alerta."""

    status: str  # succeeded ou failed
    stage: str  # catalog_gate, collection, validation ou load_plan
    source_slug: str
    run_id: str
    collected_at: datetime
    artifacts: list[RawArtifact] = field(default_factory=list)
    quality_report: dict[str, Any] = field(default_factory=dict)
    load_sql: str | None = None
    normalized_dataset: dict[str, Any] | None = None
    alert: dict[str, Any] | None = None
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.status == "succeeded"

    @property
    def loadable(self) -> bool:
        """Há artefato de carga íntegro para aplicação manual."""
        return self.ok and self.load_sql is not None

    @property
    def publishable(self) -> bool:
        """Nunca neste corte: versões nascem draft, revisão é etapa própria."""
        return False

    def summary(self) -> dict[str, Any]:
        """Resumo estruturado da execução, sem corpo bruto nem SQL."""
        return {
            "schema_version": SCHEMA_VERSION,
            "status": self.status,
            "stage": self.stage,
            "source_slug": self.source_slug,
            "run_id": self.run_id,
            "collected_at": self.collected_at.astimezone(UTC).isoformat(),
            "loadable": self.loadable,
            "publishable": self.publishable,
            "artifacts": [artifact.metadata() for artifact in self.artifacts],
            "quality_report": self.quality_report,
            "alert": self.alert,
            "errors": self.errors,
        }


def fetch_bytes(url: str, *, timeout: float = 60.0) -> bytes:
    """Coletor padrão: GET https na URL oficial, corpo bruto intacto."""
    request = urllib.request.Request(
        url, headers={"User-Agent": "VeritasBrasil/0.1 (transparencia publica)"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def _failure(
    *,
    stage: str,
    source_slug: str,
    collected_at: datetime,
    errors: list[str],
    artifacts: list[RawArtifact] | None = None,
    quality_report: dict[str, Any] | None = None,
) -> PipelineResult:
    """Execução falha: alerta estruturado e nenhuma carga, sempre."""
    run_id = str(
        uuid.uuid5(
            _PIPELINE_NAMESPACE,
            f"failed-run:{source_slug}:{stage}:"
            f"{collected_at.astimezone(UTC).isoformat()}",
        )
    )
    alert = {
        "severity": "error",
        "stage": stage,
        "source_slug": source_slug,
        "run_id": run_id,
        "occurred_at": collected_at.astimezone(UTC).isoformat(),
        "message": (
            "coleta federal falhou e nenhuma carga foi produzida; "
            "parcial inválido não é publicável"
        ),
        "errors": errors,
        "loadable": False,
        "publishable": False,
        "action_required": (
            "conferir a fonte oficial e rodar de novo; alerta externo "
            "ainda não tem canal provisionado neste corte"
        ),
    }
    return PipelineResult(
        status="failed",
        stage=stage,
        source_slug=source_slug,
        run_id=run_id,
        collected_at=collected_at,
        artifacts=artifacts or [],
        quality_report=quality_report or {},
        alert=alert,
        errors=errors,
    )


def _duplicates(values: list[str]) -> list[str]:
    seen: set[str] = set()
    duplicated: list[str] = []
    for value in values:
        if value in seen and value not in duplicated:
            duplicated.append(value)
        seen.add(value)
    return sorted(duplicated)


def _codes(payload: Any) -> list[str]:
    if not isinstance(payload, list):
        return []
    return [str(item.get("id", "")) for item in payload if isinstance(item, dict)]


def _quality_report(
    *,
    entry: CatalogEntry,
    collected_at: datetime,
    artifacts: list[RawArtifact],
    result: loader.LoadResult,
    states_payload: Any,
    municipalities_payload: Any,
) -> dict[str, Any]:
    """Relatório de qualidade da coleta, parcial sempre nomeado."""
    report = result.report
    excluded = report.excluded
    if excluded:
        names = ", ".join(
            f"{item['name']} ({item['ibge_code']})" for item in excluded
        )
        coverage = {
            "status": "partial",
            "scope_description": "municípios da base vigente do endpoint",
            "missing_description": (
                f"{report.loaded_counts['municipality']} de "
                f"{report.source_counts['municipios_endpoint']} registros "
                f"do endpoint carregados como município; exclusão "
                f"nomeada: {names}"
            ),
            "expected_records": report.source_counts["municipios_endpoint"],
            "observed_records": report.loaded_counts["municipality"],
        }
    else:
        # Sem exclusão nomeada, completude contra o mundo real segue
        # não provada pela própria resposta: unknown, nunca complete.
        coverage = {
            "status": "unknown",
            "scope_description": (
                "sem exclusão nomeada nesta coleta; completude contra "
                "o cadastro real não é provada pelo próprio endpoint"
            ),
            "missing_description": None,
            "expected_records": None,
            "observed_records": None,
        }
    units = result.units
    absences = [
        {
            "field": "ibge_code",
            "count": sum(1 for unit in units if unit.ibge_code is None),
            "reason": "not_applicable",
            "note": "União não tem código IBGE e nenhum é inventado",
        },
        {
            "field": "valid_from/valid_to",
            "count": sum(1 for unit in units if unit.valid_from is None),
            "reason": "not_provided_by_source",
            "note": "API reflete a base vigente, sem vigência histórica",
        },
        {
            "field": "source_published_at",
            "count": len(artifacts),
            "reason": "not_provided_by_source",
            "note": "fonte não declara instante de publicação confiável",
        },
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "source_slug": entry.slug,
        "source_name": entry.name,
        "source_status": entry.status,
        "catalog_doc_ref": entry.doc_ref,
        "collected_at": collected_at.astimezone(UTC).isoformat(),
        "artifacts": [artifact.metadata() for artifact in artifacts],
        "source_counts": report.source_counts,
        "loaded_counts_by_type": report.loaded_counts,
        "coverage": coverage,
        "catalog_coverage_status": entry.coverage.status,
        "excluded_named": excluded,
        "absences": absences,
        "duplicates": {
            "uf_codes": _duplicates(_codes(states_payload)),
            "municipality_codes": _duplicates(_codes(municipalities_payload)),
        },
        "errors": report.errors,
        "ok": report.ok,
        "transformation": {
            "name": TRANSFORMATION_NAME,
            "version": TRANSFORMATION_VERSION,
            "code_reference": TRANSFORMATION_CODE_REF,
        },
    }


def _sql_text(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'"


def _loader_run_id(states_sha256: str, municipalities_sha256: str) -> str:
    """ID da coleta que o SQL do loader gera, para ligar os artefatos.

    Espelha a fórmula de ``loader.to_sql``; ``_load_sql`` confere que o
    ID aparece no SQL gerado e falha a execução se um dia divergir, em
    vez de ligar artefato a coleta inexistente.
    """
    return str(
        uuid.uuid5(
            loader._ID_NAMESPACE,
            f"veritasbr:ingestion_run:{states_sha256}:{municipalities_sha256}",
        )
    )


def _load_sql(
    *,
    entry: CatalogEntry,
    collected_at: datetime,
    artifacts: list[RawArtifact],
    result: loader.LoadResult,
    capture_method: str,
) -> tuple[str, str]:
    """SQL de carga do loader mais vínculo ao catálogo e artefatos.

    Tudo na mesma transação do loader: ou a coleta entra ligada à
    ficha do catálogo com os artefatos brutos registrados, ou nada
    entra. Recusa resultado inválido herdando a recusa do loader.
    """
    base_sql = loader.to_sql(result)
    run_id = _loader_run_id(artifacts[0].sha256, artifacts[1].sha256)
    if run_id not in base_sql or not base_sql.rstrip().endswith("COMMIT;"):
        raise ValueError(
            "SQL do loader sem o run_id esperado ou sem COMMIT final; "
            "vínculo com o catálogo não foi gerado"
        )
    source_id = str(catalog_uuid("source", entry.slug))
    source_version_id = str(catalog_uuid("source_version", entry.slug))
    collected_iso = collected_at.astimezone(UTC).isoformat()
    lines = [
        "-- Vínculo da coleta com o catálogo da #12 e artefatos brutos,",
        "-- gerado por apps/api/app/ingestion/pipeline.py na mesma",
        "-- transação da carga do loader.",
        "UPDATE bruto.ingestion_runs",
        f"SET source_id = {_sql_text(source_id)},",
        f"    source_version_id = {_sql_text(source_version_id)}",
        f"WHERE id = {_sql_text(run_id)};",
    ]
    for artifact in artifacts:
        artifact_id = str(
            uuid.uuid5(
                _PIPELINE_NAMESPACE, f"artifact:{run_id}:{artifact.url}"
            )
        )
        lines += [
            "INSERT INTO bruto.source_artifacts",
            "    (id, source_id, source_version_id, ingestion_run_id,",
            "     origin_url, media_type, byte_size, content_hash,",
            "     hash_algorithm, retrieved_at, license_at_capture,",
            "     capture_method, personal_data_class)",
            "VALUES (",
            f"    {_sql_text(artifact_id)}, {_sql_text(source_id)},",
            f"    {_sql_text(source_version_id)}, {_sql_text(run_id)},",
            f"    {_sql_text(artifact.url)}, {_sql_text(artifact.media_type)},",
            f"    {artifact.byte_size}, {_sql_text(artifact.sha256)},",
            f"    'sha256', {_sql_text(collected_iso)}::timestamptz,",
            f"    {_sql_text(entry.license_summary)},",
            f"    {_sql_text(capture_method)}, 'none'",
            ") ON CONFLICT (id) DO NOTHING;",
        ]
    linkage = "\n".join(lines) + "\n"
    sql = base_sql.rstrip().removesuffix("COMMIT;") + linkage + "COMMIT;\n"
    return run_id, sql


def run_pipeline(
    source_slug: str = "ibge-localidades",
    *,
    fetcher: Fetcher | None = None,
    collected_at: datetime | None = None,
    capture_method: str = "https_get_stdlib_urllib",
    composition: dict[str, int] | None = None,
) -> PipelineResult:
    """Executa gate, coleta, validação, qualidade e plano de carga.

    ``fetcher`` é injetável para teste e replay de bruto já coletado;
    sem ele, a coleta padrão vai à rede nas URLs oficiais do loader.
    ``composition`` só existe para fixture sintética em escala
    reduzida declarar a própria escala, como no loader; a CLI nunca o
    passa e a coleta real exige a composição completa.
    """
    collected = collected_at or datetime.now(UTC)
    if collected.tzinfo is None:
        raise ValueError("collected_at exige fuso horário (UTC)")

    # 1. Gate do catálogo, antes de qualquer coleta.
    try:
        validate_catalog()
        entry = get_entry(source_slug)
    except (KeyError, ValueError) as exc:
        return _failure(
            stage="catalog_gate",
            source_slug=source_slug,
            collected_at=collected,
            errors=[str(exc)],
        )
    if entry.status != APPROVED_STATUS or entry.official_url is None:
        return _failure(
            stage="catalog_gate",
            source_slug=source_slug,
            collected_at=collected,
            errors=[
                f"fonte {source_slug} com status {entry.status} não é "
                "aprovada para ingestão; coleta recusada sem tocar a rede"
            ],
        )
    if source_slug not in SUPPORTED_SOURCES:
        return _failure(
            stage="catalog_gate",
            source_slug=source_slug,
            collected_at=collected,
            errors=[
                f"fonte {source_slug} aprovada mas sem coletor "
                "implementado neste corte; coleta recusada"
            ],
        )

    # 2. Coleta dos artefatos brutos, com hash do corpo intacto.
    collect = fetcher or fetch_bytes
    artifacts: list[RawArtifact] = []
    payloads: list[Any] = []
    for url in (loader.STATES_URL, loader.MUNICIPALITIES_URL):
        try:
            body = collect(url)
        except Exception as exc:  # rede, arquivo de replay, timeout
            return _failure(
                stage="collection",
                source_slug=source_slug,
                collected_at=collected,
                errors=[f"coleta falhou em {url}: {type(exc).__name__}: {exc}"],
                artifacts=artifacts,
            )
        if not isinstance(body, bytes) or not body:
            return _failure(
                stage="collection",
                source_slug=source_slug,
                collected_at=collected,
                errors=[f"coleta vazia ou não binária em {url}"],
                artifacts=artifacts,
            )
        artifacts.append(RawArtifact.from_body(url, body))
        try:
            payloads.append(json.loads(body.decode("utf-8")))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            return _failure(
                stage="validation",
                source_slug=source_slug,
                collected_at=collected,
                errors=[f"JSON inválido de {url}: {exc}"],
                artifacts=artifacts,
            )

    # 3. Validação e transformação reaproveitando o loader da #11.
    result = loader.transform(
        payloads[0],
        payloads[1],
        collected_at=collected,
        states_sha256=artifacts[0].sha256,
        municipalities_sha256=artifacts[1].sha256,
        **(composition or {}),
    )
    quality = _quality_report(
        entry=entry,
        collected_at=collected,
        artifacts=artifacts,
        result=result,
        states_payload=payloads[0],
        municipalities_payload=payloads[1],
    )
    if not result.report.ok:
        return _failure(
            stage="validation",
            source_slug=source_slug,
            collected_at=collected,
            errors=list(result.report.errors),
            artifacts=artifacts,
            quality_report=quality,
        )

    # 4. Plano de carga determinístico, só com validação íntegra.
    try:
        run_id, load_sql = _load_sql(
            entry=entry,
            collected_at=collected,
            artifacts=artifacts,
            result=result,
            capture_method=capture_method,
        )
    except ValueError as exc:
        return _failure(
            stage="load_plan",
            source_slug=source_slug,
            collected_at=collected,
            errors=[str(exc)],
            artifacts=artifacts,
            quality_report=quality,
        )
    dataset = loader.to_dataset(result)
    dataset["catalog"] = {
        "slug": entry.slug,
        "status": entry.status,
        "doc_ref": entry.doc_ref,
        "official_url": entry.official_url,
    }
    dataset["quality_report"] = quality
    return PipelineResult(
        status="succeeded",
        stage="load_plan",
        source_slug=source_slug,
        run_id=run_id,
        collected_at=collected,
        artifacts=artifacts,
        quality_report=quality,
        load_sql=load_sql,
        normalized_dataset=dataset,
    )


# Saídas de nome fixo de uma execução. A presença de qualquer uma
# marca o diretório como já usado por uma coleta anterior.
_KNOWN_OUTPUTS = (
    "execucao.json",
    "carga.sql",
    "normalizado.json",
    "alerta.json",
    "raw/estados.json",
    "raw/municipios.json",
    "raw/artefato.json",
)


def write_outputs(result: PipelineResult, output_dir: Path) -> list[Path]:
    """Grava bruto, relatório e, só no sucesso, a carga. Falha grava alerta.

    Nomes fixos por execução dentro de ``output_dir``, um diretório
    por coleta: diretório que já contém saída de execução anterior é
    recusado com ``FileExistsError`` antes de qualquer escrita, sem
    sobrescrever nem remover nada. Recusar, em vez de limpar, preserva
    o bruto e o alerta da coleta anterior e impede os estados
    incoerentes do reuso: ``carga.sql`` velha ao lado de alerta novo,
    ``alerta.json`` velho após sucesso e par de brutos de coletas
    diferentes. SQL de carga nunca é gravado em execução falha, para
    parcial inválido não circular como carga.
    """
    existing = [
        name
        for name in _KNOWN_OUTPUTS
        if (output_dir / name).exists() or (output_dir / name).is_symlink()
    ]
    if existing:
        raise FileExistsError(
            "diretório de saída já contém saída de execução anterior "
            f"({', '.join(existing)}); nada foi gravado, sobrescrito ou "
            "removido, escolha um diretório novo por coleta"
        )
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    raw_dir = output_dir / "raw"
    names = {loader.STATES_URL: "estados.json",
             loader.MUNICIPALITIES_URL: "municipios.json"}
    for artifact in result.artifacts:
        raw_dir.mkdir(exist_ok=True)
        path = raw_dir / names.get(artifact.url, "artefato.json")
        path.write_bytes(artifact.body)
        written.append(path)
    summary_path = output_dir / "execucao.json"
    summary_path.write_text(
        json.dumps(result.summary(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    written.append(summary_path)
    if result.ok and result.load_sql is not None:
        sql_path = output_dir / "carga.sql"
        sql_path.write_text(result.load_sql, encoding="utf-8")
        written.append(sql_path)
        dataset_path = output_dir / "normalizado.json"
        dataset_path.write_text(
            json.dumps(result.normalized_dataset, ensure_ascii=False, indent=2)
            + "\n",
            encoding="utf-8",
        )
        written.append(dataset_path)
    if result.alert is not None:
        alert_path = output_dir / "alerta.json"
        alert_path.write_text(
            json.dumps(result.alert, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        written.append(alert_path)
    return written


def _raw_dir_fetcher(raw_dir: Path) -> Fetcher:
    """Replay offline de bruto já coletado, sem rede."""
    names = {loader.STATES_URL: "estados.json",
             loader.MUNICIPALITIES_URL: "municipios.json"}

    def fetch(url: str) -> bytes:
        return (raw_dir / names[url]).read_bytes()

    return fetch


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Pipeline de ingestão federal sobre fonte aprovada do "
            "catálogo. Dry-run por padrão: sem --output-dir, ou com "
            "--dry-run, nada é gravado e nenhum banco é acessado."
        )
    )
    parser.add_argument("--source", default="ibge-localidades",
                        help="slug da fonte no catálogo")
    parser.add_argument("--output-dir", type=Path,
                        help="grava bruto, relatório e carga neste diretório")
    parser.add_argument("--dry-run", action="store_true",
                        help="não grava nada, mesmo com --output-dir")
    parser.add_argument("--raw-input-dir", type=Path,
                        help="replay offline de estados.json/municipios.json")
    args = parser.parse_args(argv)

    fetcher = _raw_dir_fetcher(args.raw_input_dir) if args.raw_input_dir else None
    capture = "replay_bruto_local" if args.raw_input_dir else "https_get_stdlib_urllib"
    result = run_pipeline(args.source, fetcher=fetcher, capture_method=capture)
    print(json.dumps(result.summary(), ensure_ascii=False, indent=2))
    if args.output_dir and not args.dry_run:
        try:
            written = write_outputs(result, args.output_dir)
        except FileExistsError as exc:
            print(f"erro: {exc}", file=sys.stderr)
            return 1
        for path in written:
            print(f"gravado: {path}", file=sys.stderr)
    elif args.output_dir:
        print("dry-run: nenhuma saída gravada", file=sys.stderr)
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
