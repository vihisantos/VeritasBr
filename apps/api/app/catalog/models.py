"""Modelos e validação do catálogo de fontes e da proveniência (issue #12).

Somente biblioteca padrão. As regras espelham VB-DOC-011 e o modelo lógico
de docs/03-dados: fonte sem URL oficial não é aprovada, hash é SHA-256,
transformação é obrigatória, cobertura parcial é nomeada e valor ausente
nunca é estimado nem preenchido. A carga SQL da migration 0002 é espelho
deste catálogo, conferida campo a campo em teste, e os IDs são UUIDv5
reproduzíveis a partir do namespace e da fórmula documentados abaixo.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlparse
from uuid import UUID, uuid5

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
DOC_REF_RE = re.compile(r"^docs/[A-Za-z0-9_./-]+\.md$")

# Namespace UUIDv5 do catálogo. É o UUIDv5, no namespace URL padrão, de
# "urn:veritasbr:catalogo-fontes", fixado aqui como literal para nunca
# mudar: regenerar a carga com outro namespace trocaria todos os IDs.
# Fórmula de cada ID: uuid5(CATALOG_ID_NAMESPACE, "<tipo>:<slug>"), com
# tipo em publisher, publisher_version, source, source_version, dataset
# ou dataset_version. Ver catalog_uuid().
CATALOG_ID_NAMESPACE = UUID("4dfe51f9-772f-5dc4-a948-a44f620b2010")
CATALOG_ID_KINDS = frozenset(
    {
        "publisher",
        "publisher_version",
        "source",
        "source_version",
        "dataset",
        "dataset_version",
    }
)


def catalog_uuid(kind: str, slug: str) -> UUID:
    """ID determinístico e reproduzível de uma linha da carga inicial."""
    if kind not in CATALOG_ID_KINDS:
        raise ValueError(f"tipo de ID do catálogo inválido: {kind!r}")
    if not SLUG_RE.match(slug):
        raise ValueError(f"slug inválido para ID do catálogo: {slug!r}")
    return uuid5(CATALOG_ID_NAMESPACE, f"{kind}:{slug}")

# Domínios oficiais das fontes deste corte. Ampliar exige inventário novo,
# não é extensão livre: URL fora daqui reprova na validação.
OFFICIAL_HOST_SUFFIXES = ("ibge.gov.br", "tse.jus.br")

ENTRY_KINDS = frozenset({"api", "portal", "bulk_download", "document", "dataset"})
ENTRY_STATUSES = frozenset(
    {"approved_initial_ingestion", "inventoried_not_approved", "pending_evaluation"}
)
COVERAGE_STATUSES = frozenset({"complete", "partial", "unknown"})
ABSENCE_REASONS = frozenset(
    {
        "unknown",
        "not_provided_by_source",
        "not_applicable",
        "withheld_for_privacy",
        "not_yet_collected",
        "not_confirmed_in_inventory",
        "not_declared_in_catalog",
    }
)


def _reject_control_chars(value: str, field: str) -> None:
    """Quebra de linha e controle corrompem identidade e texto da ficha.

    Literal SQL quebrado no meio do valor grava newline e indentação no
    banco; a barreira existe nos dois lados, aqui e em CHECK da 0002.
    """
    for char in value:
        if unicodedata.category(char) == "Cc":
            raise ValueError(
                f"{field} não pode conter quebra de linha nem controle"
            )


def _require_text(value: str | None, field: str) -> str:
    if value is None or not value.strip():
        raise ValueError(f"{field} é obrigatório e não pode ser vazio")
    _reject_control_chars(value, field)
    return value.strip()


def _check_optional_text(value: str | None, field: str) -> None:
    if value is not None:
        _require_text(value, field)


def _check_absence_reason(reason: str | None, field: str) -> None:
    if reason is None or reason not in ABSENCE_REASONS:
        raise ValueError(f"{field} exige motivo de ausência do vocabulário controlado")


def validate_doc_ref(doc_ref: str, field: str = "doc_ref") -> str:
    """Referência a documento do repo: caminho limpo, sem newline."""
    value = _require_text(doc_ref, field)
    if value != doc_ref or not DOC_REF_RE.match(value) or ".." in value:
        raise ValueError(f"{field} deve ser caminho docs/.../*.md sem espaços")
    return value


def validate_official_url(url: str, field: str = "official_url") -> str:
    """URL oficial é https, domínio oficial conhecido, sem sujeira.

    Espaço, quebra de linha, controle, credencial e porta explícita
    reprovam: URL de identidade não carrega nada disso, e literal SQL
    quebrado já corrompeu uma URL oficial neste corte.
    """
    _reject_control_chars(url, field)
    if url != url.strip() or any(char.isspace() for char in url):
        raise ValueError(f"{field} não pode conter espaço: {url!r}")
    if "\\" in url:
        raise ValueError(f"{field} não pode conter barra invertida: {url!r}")
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError(f"{field} deve ser URL https válida: {url!r}")
    host = parsed.hostname.lower()
    if not any(host == s or host.endswith("." + s) for s in OFFICIAL_HOST_SUFFIXES):
        raise ValueError(f"{field} fora de domínio oficial conhecido: {host}")
    if parsed.username or parsed.password:
        raise ValueError(f"{field} não pode carregar credencial")
    try:
        port = parsed.port
    except ValueError:
        raise ValueError(f"{field} com porta inválida: {url!r}") from None
    if port is not None:
        raise ValueError(f"{field} não pode carregar porta explícita: {url!r}")
    return url


@dataclass(frozen=True)
class Publisher:
    """Publicador oficial, espelho de normalizado.source_publishers."""

    slug: str
    name: str
    publisher_type: str

    def validate(self) -> None:
        if not SLUG_RE.match(self.slug):
            raise ValueError(f"publisher.slug inválido: {self.slug!r}")
        _require_text(self.name, "publisher.name")
        _require_text(self.publisher_type, "publisher.publisher_type")


@dataclass(frozen=True)
class Coverage:
    """Cobertura medida ou declarada, nunca presumida completa."""

    status: str
    scope_description: str
    missing_description: str | None = None
    expected_records: int | None = None
    observed_records: int | None = None
    expected_total_reference: str | None = None

    def validate(self) -> None:
        if self.status not in COVERAGE_STATUSES:
            raise ValueError(f"coverage.status inválido: {self.status!r}")
        _require_text(self.scope_description, "coverage.scope_description")
        _check_optional_text(
            self.missing_description, "coverage.missing_description"
        )
        if self.expected_total_reference is not None:
            validate_doc_ref(
                self.expected_total_reference,
                "coverage.expected_total_reference",
            )
        for name in ("expected_records", "observed_records"):
            value = getattr(self, name)
            if value is not None and value < 0:
                raise ValueError(f"coverage.{name} não pode ser negativo")
        if self.status == "partial":
            _require_text(self.missing_description, "coverage.missing_description")
            if self.expected_records is not None and self.expected_records == 0:
                raise ValueError("cobertura parcial exige expected > 0")
            if (
                self.expected_records is not None
                and self.observed_records is not None
                and self.observed_records >= self.expected_records
            ):
                raise ValueError("cobertura parcial exige observed < expected")
        if self.status == "complete":
            if self.missing_description is not None:
                raise ValueError("cobertura completa não nomeia falta")
            if self.expected_records is None or self.observed_records is None:
                raise ValueError("cobertura completa exige expected e observed")
            if self.expected_records == 0:
                raise ValueError("cobertura completa exige expected > 0")
            if self.observed_records != self.expected_records:
                raise ValueError(
                    "cobertura completa exige observed == expected, "
                    "sobrecobertura é inconsistência nomeada, não completa"
                )
            _require_text(
                self.expected_total_reference, "coverage.expected_total_reference"
            )
        if self.status == "unknown":
            if self.expected_records is not None or self.observed_records is not None:
                raise ValueError(
                    "cobertura desconhecida não carrega contagem nem percentual"
                )
            if self.missing_description is not None:
                raise ValueError("cobertura desconhecida não nomeia falta")
            if self.expected_total_reference is not None:
                raise ValueError(
                    "cobertura desconhecida não carrega referência de total"
                )


@dataclass(frozen=True)
class CatalogEntry:
    """Ficha de fonte ou conjunto, rastreável ao documento de inventário.

    Conjunto (kind dataset) pertence a uma fonte-mãe declarada em
    ``parent_slug``; fonte e portal não têm mãe. É o mesmo desenho das
    tabelas sources/source_datasets da migration 0002, sem entrada
    escondida só no banco.
    """

    slug: str
    publisher: str
    publisher_slug: str
    name: str
    kind: str
    status: str
    scope_description: str
    coverage: Coverage
    doc_ref: str
    official_url: str | None = None
    url_absence_reason: str | None = None
    license_summary: str | None = None
    license_absence_reason: str | None = None
    update_frequency: str | None = None
    update_frequency_absence_reason: str | None = None
    known_limitations: str | None = None
    parent_slug: str | None = None

    @property
    def is_dataset(self) -> bool:
        return self.kind == "dataset"

    def validate(self) -> None:
        if not SLUG_RE.match(self.slug):
            raise ValueError(f"slug inválido: {self.slug!r}")
        _require_text(self.publisher, "publisher")
        if not SLUG_RE.match(self.publisher_slug):
            raise ValueError(f"publisher_slug inválido: {self.publisher_slug!r}")
        _require_text(self.name, "name")
        _require_text(self.scope_description, "scope_description")
        _check_optional_text(self.license_summary, "license_summary")
        _check_optional_text(self.update_frequency, "update_frequency")
        _check_optional_text(self.known_limitations, "known_limitations")
        if self.kind not in ENTRY_KINDS:
            raise ValueError(f"kind inválido: {self.kind!r}")
        if self.status not in ENTRY_STATUSES:
            raise ValueError(f"status inválido: {self.status!r}")
        if self.is_dataset:
            if self.parent_slug is None or not SLUG_RE.match(self.parent_slug):
                raise ValueError("conjunto exige parent_slug da fonte-mãe")
            if self.parent_slug == self.slug:
                raise ValueError("conjunto não é mãe de si mesmo")
        elif self.parent_slug is not None:
            raise ValueError("fonte ou portal não declara parent_slug")
        validate_doc_ref(self.doc_ref)
        if self.official_url is None:
            _check_absence_reason(self.url_absence_reason, "official_url")
            if self.status == "approved_initial_ingestion":
                raise ValueError("fonte aprovada sem URL oficial não existe")
        else:
            validate_official_url(self.official_url)
            if self.url_absence_reason is not None:
                raise ValueError("URL presente não carrega motivo de ausência")
        if self.license_summary is None:
            _check_absence_reason(self.license_absence_reason, "license_summary")
        elif self.license_absence_reason is not None:
            raise ValueError("licença presente não carrega motivo de ausência")
        if self.update_frequency is None:
            _check_absence_reason(
                self.update_frequency_absence_reason, "update_frequency"
            )
        elif self.update_frequency_absence_reason is not None:
            raise ValueError("periodicidade presente não carrega motivo de ausência")
        self.coverage.validate()


def validate_entry(entry: CatalogEntry) -> CatalogEntry:
    entry.validate()
    return entry


@dataclass(frozen=True)
class TransformationRef:
    """Transformação aplicada, identificada e versionada."""

    name: str
    version: str
    description: str
    code_reference: str

    def validate(self) -> None:
        _require_text(self.name, "transformation.name")
        _require_text(self.version, "transformation.version")
        _require_text(self.description, "transformation.description")
        _require_text(self.code_reference, "transformation.code_reference")


@dataclass(frozen=True)
class ProvenanceRecord:
    """Proveniência de um dado ingerido, ligável a bruto.ingestion_runs.

    ``ingestion_run_id`` é o id da linha em ``bruto.ingestion_runs`` da
    migration 0001 quando a coleta já foi registrada no banco; sem ele o
    registro vale para validação prévia, não sustenta publicação, e o
    rótulo público recusa gerá-lo.
    """

    catalog_slug: str
    artifact_url: str
    collected_at: datetime
    content_sha256: str
    transformation: TransformationRef | None
    coverage: Coverage
    ingestion_run_id: UUID | None = None
    source_published_at: datetime | None = None
    record_locator: str | None = None
    value_present: bool = True
    value_absence_reason: str | None = None
    absent_value_estimated: bool = False

    def validate(self, now: datetime | None = None) -> None:
        if not SLUG_RE.match(self.catalog_slug):
            raise ValueError(f"catalog_slug inválido: {self.catalog_slug!r}")
        validate_official_url(self.artifact_url, "artifact_url")
        _check_optional_text(self.record_locator, "record_locator")
        if not SHA256_RE.match(self.content_sha256 or ""):
            raise ValueError("content_sha256 deve ser SHA-256 hex minúsculo")
        if self.transformation is None:
            raise ValueError("transformação aplicada é obrigatória")
        self.transformation.validate()
        for field in ("collected_at", "source_published_at"):
            value = getattr(self, field)
            if value is not None and value.tzinfo is None:
                raise ValueError(f"{field} exige fuso horário (UTC)")
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("now exige fuso horário (UTC)")
        if self.collected_at > current:
            raise ValueError("collected_at no futuro não é coleta realizada")
        if (
            self.source_published_at is not None
            and self.source_published_at > self.collected_at
        ):
            raise ValueError("source_published_at posterior à coleta")
        if self.absent_value_estimated:
            raise ValueError("valor ausente nunca é estimado nem preenchido")
        if self.value_present and self.value_absence_reason is not None:
            raise ValueError("valor presente não carrega motivo de ausência")
        if not self.value_present:
            _check_absence_reason(self.value_absence_reason, "value")
        self.coverage.validate()


def validate_provenance(
    record: ProvenanceRecord, now: datetime | None = None
) -> ProvenanceRecord:
    record.validate(now=now)
    return record


def public_source_label(entry: CatalogEntry, record: ProvenanceRecord) -> dict:
    """Rótulo de fonte para a interface pública exibir junto do dado.

    Não é a interface: é o contrato mínimo de exibição (fonte, status,
    URL, coleta, hash, transformação e cobertura nomeada) que a
    interface consome. Só fonte aprovada para ingestão inicial, com URL
    oficial e coleta registrada em bruto.ingestion_runs, ganha rótulo:
    fonte inventariada ou pendente de avaliação não é exibida como se
    sustentasse publicação, e proveniência sem coleta registrada também
    não. O status e o doc_ref vão no rótulo para a interface nunca
    precisar adivinhar a situação da fonte.
    """
    entry.validate()
    record.validate()
    if record.catalog_slug != entry.slug:
        raise ValueError("proveniência não pertence a esta entrada do catálogo")
    if entry.status != "approved_initial_ingestion":
        raise ValueError(
            f"fonte {entry.slug} com status {entry.status} não sustenta "
            "rótulo público, só fonte aprovada para ingestão inicial"
        )
    if entry.official_url is None:
        raise ValueError("rótulo público exige URL oficial da fonte")
    if record.ingestion_run_id is None:
        raise ValueError(
            "rótulo público exige coleta registrada, ingestion_run_id "
            "presente; sem vínculo com bruto.ingestion_runs o registro "
            "não sustenta publicação"
        )
    coverage = record.coverage
    if coverage.status == "partial":
        coverage_text = f"Cobertura parcial: {coverage.missing_description}"
    elif coverage.status == "complete":
        coverage_text = (
            f"Cobertura completa: {coverage.observed_records} de "
            f"{coverage.expected_records} registros"
        )
    else:
        coverage_text = "Cobertura desconhecida, não avaliada"
    return {
        "catalog_slug": entry.slug,
        "source_name": entry.name,
        "publisher": entry.publisher,
        "status": entry.status,
        "doc_ref": entry.doc_ref,
        "source_url": entry.official_url,
        "artifact_url": record.artifact_url,
        "ingestion_run_id": str(record.ingestion_run_id),
        "collected_at": record.collected_at.astimezone(timezone.utc).isoformat(),
        "content_sha256": record.content_sha256,
        "transformation": (
            f"{record.transformation.name} {record.transformation.version}"
        ),
        "coverage_status": coverage.status,
        "coverage_text": coverage_text,
        "value_present": record.value_present,
        "value_absence_reason": record.value_absence_reason,
    }
