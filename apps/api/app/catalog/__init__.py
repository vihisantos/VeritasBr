"""Catálogo de fontes aprovadas/inventariadas e registro de proveniência."""

from app.catalog.catalog import CATALOG, PUBLISHERS, get_entry, validate_catalog
from app.catalog.models import (
    CATALOG_ID_NAMESPACE,
    CatalogEntry,
    Coverage,
    ProvenanceRecord,
    Publisher,
    TransformationRef,
    catalog_uuid,
    public_source_label,
    validate_doc_ref,
    validate_entry,
    validate_official_url,
    validate_provenance,
)

__all__ = [
    "CATALOG",
    "CATALOG_ID_NAMESPACE",
    "PUBLISHERS",
    "CatalogEntry",
    "Coverage",
    "ProvenanceRecord",
    "Publisher",
    "TransformationRef",
    "catalog_uuid",
    "get_entry",
    "public_source_label",
    "validate_catalog",
    "validate_doc_ref",
    "validate_entry",
    "validate_official_url",
    "validate_provenance",
]
