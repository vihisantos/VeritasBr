"""Interface pública somente leitura do catálogo de fontes, issue #12.

Serve o catálogo real de ``app.catalog`` sem duplicar dado à mão, sem
banco, sem segredo e sem rota de escrita. O status de cada entrada vai
como está no catálogo, cobertura parcial e ausências nomeadas idem, e
valor ausente nunca é estimado nem preenchido.

Só fonte aprovada para ingestão inicial ganha atribuição pública de
catálogo. Fonte inventariada ou pendente de avaliação retorna o status
explícito e a recusa do rótulo, sem fingir aprovação. A atribuição de
catálogo não é o rótulo de um dado publicado: esse exige o registro de
proveniência com coleta registrada, conforme ``public_source_label`` em
``app.catalog.models``, e o catálogo sozinho não o sustenta. Por isso
toda resposta declara ``published_data_label_available`` como falso
neste corte, com o motivo, em vez de fabricar coleta, hash ou
transformação que esta interface não tem.
"""

from __future__ import annotations

from dataclasses import asdict

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.catalog import CATALOG, CatalogEntry, get_entry, validate_catalog

APPROVED_STATUS = "approved_initial_ingestion"


def _coverage_text(entry: CatalogEntry) -> str:
    coverage = entry.coverage
    if coverage.status == "partial":
        return f"Cobertura parcial: {coverage.missing_description}"
    if coverage.status == "complete":
        return (
            f"Cobertura completa: {coverage.observed_records} de "
            f"{coverage.expected_records} registros"
        )
    return "Cobertura desconhecida, não avaliada"


def _public_label(entry: CatalogEntry) -> dict:
    """Atribuição pública da entrada, ou recusa nomeada sem rótulo."""
    if entry.status != APPROVED_STATUS:
        return {
            "available": False,
            "label": None,
            "status": entry.status,
            "reason": "source_not_approved_for_publication",
            "message": (
                f"Fonte {entry.slug} com status {entry.status} não "
                "sustenta rótulo público de dado publicado, só fonte "
                "aprovada para ingestão inicial"
            ),
            "published_data_label_available": False,
            "published_data_label_reason": (
                "source_not_approved_for_publication"
            ),
        }
    if entry.official_url is None:
        return {
            "available": False,
            "label": None,
            "status": entry.status,
            "reason": "approved_source_without_official_url",
            "message": (
                f"Fonte {entry.slug} aprovada sem URL oficial não "
                "sustenta rótulo público"
            ),
            "published_data_label_available": False,
            "published_data_label_reason": (
                "approved_source_without_official_url"
            ),
        }
    return {
        "available": True,
        "label": {
            "catalog_slug": entry.slug,
            "source_name": entry.name,
            "publisher": entry.publisher,
            "status": entry.status,
            "doc_ref": entry.doc_ref,
            "source_url": entry.official_url,
            "coverage_status": entry.coverage.status,
            "coverage_text": _coverage_text(entry),
        },
        "status": entry.status,
        "reason": None,
        "message": (
            "Atribuição de catálogo da fonte aprovada; o rótulo de um "
            "dado publicado exige ainda o registro de proveniência "
            "com coleta registrada"
        ),
        "published_data_label_available": False,
        "published_data_label_reason": (
            "requires_provenance_record_with_registered_collection"
        ),
    }


def _summary(entry: CatalogEntry) -> dict:
    return {
        "slug": entry.slug,
        "name": entry.name,
        "publisher": entry.publisher,
        "publisher_slug": entry.publisher_slug,
        "kind": entry.kind,
        "status": entry.status,
        "parent_slug": entry.parent_slug,
        "official_url": entry.official_url,
        "url_absence_reason": entry.url_absence_reason,
        "coverage": asdict(entry.coverage),
        "doc_ref": entry.doc_ref,
        "public_label_available": _public_label(entry)["available"],
    }


def _detail(entry: CatalogEntry) -> dict:
    payload = asdict(entry)
    payload["public_label"] = _public_label(entry)
    return payload


def _not_found(slug: str) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={
            "error": {
                "code": "source_not_found",
                "message": f"Fonte fora do catálogo: {slug}",
                "slug": slug,
            }
        },
    )


def register_fontes_routes(app: FastAPI) -> None:
    """Registra as rotas públicas, validadas contra o catálogo real."""
    validate_catalog()

    @app.get("/fontes")
    def list_fontes() -> dict:
        sources = [_summary(entry) for entry in CATALOG]
        return {"total": len(sources), "sources": sources}

    @app.get("/fontes/{slug}")
    def detail_fonte(slug: str):
        try:
            entry = get_entry(slug)
        except KeyError:
            return _not_found(slug)
        return _detail(entry)

    @app.get("/fontes/{slug}/rotulo")
    def rotulo_fonte(slug: str):
        try:
            entry = get_entry(slug)
        except KeyError:
            return _not_found(slug)
        public_label = _public_label(entry)
        if not public_label["available"]:
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "public_label_refused",
                        "message": public_label["message"],
                        "slug": entry.slug,
                        "status": entry.status,
                        "reason": public_label["reason"],
                    },
                    "public_label": public_label,
                },
            )
        return {"slug": entry.slug, "public_label": public_label}

