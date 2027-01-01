-- Migration 0001, cadastro de entes federativos, issue #11.
--
-- Recorte físico mínimo do modelo lógico de docs/03-dados para a
-- primeira ingestão, a API de Localidades do IBGE. Cria só o que esta
-- carga usa: a execução de coleta na camada bruta e, na normalizada, o
-- registro central de identidade, unidades territoriais versionadas,
-- identificadores externos com emissor e relações de hierarquia.
-- Evidências, transformações, catálogo de fontes e camada pública
-- entram nas issues seguintes; até lá a proveniência desta carga é a
-- linha em bruto.ingestion_runs, com fonte, URLs, instante da coleta,
-- hash do conteúdo e contagens, e nenhuma versão nasce aprovada.
--
-- Sem fornecedor, sem banco provisionado e sem segredo: aplicar apenas
-- no PostgreSQL local de desenvolvimento do compose.yaml, ou em banco
-- futuro aprovado por Vitor conforme a ADR 0004.

BEGIN;

CREATE SCHEMA IF NOT EXISTS bruto;
CREATE SCHEMA IF NOT EXISTS normalizado;

-- Execução de coleta: proveniência da carga inteira.
CREATE TABLE bruto.ingestion_runs (
    id uuid PRIMARY KEY,
    source_name text NOT NULL CHECK (btrim(source_name) <> ''),
    source_urls text[] NOT NULL CHECK (cardinality(source_urls) > 0),
    collected_at timestamptz NOT NULL,
    content_sha256 jsonb NOT NULL,
    source_counts jsonb NOT NULL,
    loaded_counts jsonb NOT NULL,
    status text NOT NULL CHECK (status IN ('loaded', 'failed', 'quarantined')),
    recorded_at timestamptz NOT NULL DEFAULT now()
);

-- Registro central de identidade, modelo lógico seção 5.1.
CREATE TABLE normalizado.entities (
    id uuid PRIMARY KEY,
    entity_type text NOT NULL CHECK (btrim(entity_type) <> ''),
    recorded_at timestamptz NOT NULL,
    merged_into_id uuid REFERENCES normalizado.entities (id),
    CHECK (merged_into_id IS NULL OR merged_into_id <> id)
);

CREATE TABLE normalizado.territorial_units (
    id uuid PRIMARY KEY REFERENCES normalizado.entities (id),
    recorded_at timestamptz NOT NULL
);

-- Atributos versionados da unidade, modelo lógico seção 5.2.
-- Vigência desconhecida é NULL com precisão 'unknown' e motivo
-- registrado; data nunca é estimada nem preenchida por aproximação.
CREATE TABLE normalizado.territorial_unit_versions (
    id uuid PRIMARY KEY,
    territorial_unit_id uuid NOT NULL
        REFERENCES normalizado.territorial_units (id),
    type_code text NOT NULL CHECK (
        type_code IN ('union', 'state', 'federal_district', 'municipality')
    ),
    official_name text NOT NULL CHECK (btrim(official_name) <> ''),
    short_name text CHECK (short_name IS NULL OR btrim(short_name) <> ''),
    status_code text NOT NULL CHECK (
        status_code IN ('active', 'extinct', 'merged', 'split')
    ),
    valid_from date,
    valid_to date,
    valid_precision text NOT NULL CHECK (
        valid_precision IN ('day', 'month', 'year', 'unknown')
    ),
    absence_reason text CHECK (
        absence_reason IS NULL OR absence_reason IN (
            'unknown', 'not_provided_by_source', 'not_applicable',
            'withheld_for_privacy', 'not_yet_collected'
        )
    ),
    origin_kind text NOT NULL CHECK (
        origin_kind IN ('ingested_transformation', 'manual_curation')
    ),
    ingestion_run_id uuid REFERENCES bruto.ingestion_runs (id),
    curated_by text,
    review_status text NOT NULL CHECK (
        review_status IN ('draft', 'in_review', 'approved', 'rejected', 'withdrawn')
    ),
    recorded_at timestamptz NOT NULL,
    superseded_at timestamptz,
    CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to > valid_from),
    CHECK (
        valid_precision <> 'unknown'
        OR (valid_from IS NULL AND valid_to IS NULL)
    ),
    CHECK (
        origin_kind <> 'ingested_transformation'
        OR ingestion_run_id IS NOT NULL
    ),
    CHECK (origin_kind <> 'manual_curation' OR curated_by IS NOT NULL)
);

-- Uma única versão corrente por unidade.
CREATE UNIQUE INDEX territorial_unit_versions_current_idx
    ON normalizado.territorial_unit_versions (territorial_unit_id)
    WHERE superseded_at IS NULL;

-- Códigos oficiais vivem aqui, com emissor, nunca como chave primária.
-- A União simplesmente não tem linha nesta tabela: código não se inventa.
CREATE TABLE normalizado.external_identifiers (
    id uuid PRIMARY KEY,
    entity_id uuid NOT NULL REFERENCES normalizado.entities (id),
    issuer_code text NOT NULL CHECK (btrim(issuer_code) <> ''),
    identifier_type text NOT NULL CHECK (btrim(identifier_type) <> ''),
    value text NOT NULL CHECK (btrim(value) <> ''),
    valid_from date,
    valid_to date,
    origin_kind text NOT NULL CHECK (
        origin_kind IN ('ingested_transformation', 'manual_curation')
    ),
    ingestion_run_id uuid REFERENCES bruto.ingestion_runs (id),
    curated_by text,
    review_status text NOT NULL CHECK (
        review_status IN ('draft', 'in_review', 'approved', 'rejected', 'withdrawn')
    ),
    recorded_at timestamptz NOT NULL,
    superseded_at timestamptz,
    CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to > valid_from),
    CHECK (
        origin_kind <> 'ingested_transformation'
        OR ingestion_run_id IS NOT NULL
    ),
    CHECK (origin_kind <> 'manual_curation' OR curated_by IS NOT NULL)
);

-- O mesmo código corrente não aponta para duas entidades.
CREATE UNIQUE INDEX external_identifiers_current_idx
    ON normalizado.external_identifiers (issuer_code, identifier_type, value)
    WHERE superseded_at IS NULL;

-- Hierarquia com vigência: município pertence a uma UF em um período,
-- UF e Distrito Federal pertencem à União. Fusão e desmembramento
-- futuros são relações novas, não reescrita da hierarquia atual.
CREATE TABLE normalizado.territorial_relations (
    id uuid PRIMARY KEY,
    child_unit_id uuid NOT NULL
        REFERENCES normalizado.territorial_units (id),
    parent_unit_id uuid NOT NULL
        REFERENCES normalizado.territorial_units (id),
    relation_type text NOT NULL CHECK (
        relation_type IN ('part_of', 'succeeded_by', 'split_from', 'merged_into')
    ),
    valid_from date,
    valid_to date,
    origin_kind text NOT NULL CHECK (
        origin_kind IN ('ingested_transformation', 'manual_curation')
    ),
    ingestion_run_id uuid REFERENCES bruto.ingestion_runs (id),
    curated_by text,
    review_status text NOT NULL CHECK (
        review_status IN ('draft', 'in_review', 'approved', 'rejected', 'withdrawn')
    ),
    recorded_at timestamptz NOT NULL,
    superseded_at timestamptz,
    CHECK (child_unit_id <> parent_unit_id),
    CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to > valid_from),
    CHECK (
        origin_kind <> 'ingested_transformation'
        OR ingestion_run_id IS NOT NULL
    ),
    CHECK (origin_kind <> 'manual_curation' OR curated_by IS NOT NULL)
);

CREATE INDEX territorial_relations_child_idx
    ON normalizado.territorial_relations (child_unit_id)
    WHERE superseded_at IS NULL;
CREATE INDEX territorial_relations_parent_idx
    ON normalizado.territorial_relations (parent_unit_id)
    WHERE superseded_at IS NULL;

COMMIT;
