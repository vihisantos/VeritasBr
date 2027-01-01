-- Migration 0002, catálogo de fontes e registro de proveniência, issue #12.
--
-- Recorte do modelo lógico de docs/03-dados (seções 4.1, 4.2, 5.4 e 5.6)
-- e de VB-DOC-011: identidade e versão de publicador, fonte e conjunto,
-- artefato capturado com hash, transformação versionada e registro de
-- proveniência ligável a bruto.ingestion_runs da migration 0001.
--
-- A 0001 não é quebrada: as colunas novas em bruto.ingestion_runs são
-- anuláveis e linhas existentes continuam válidas sem catálogo. Fonte
-- aprovada sem URL oficial não existe, cobertura parcial exige o que
-- falta nomeado e valor ausente nunca é estimado, nem no banco. O SQL é
-- barreira igual ao Python, não só registro: URL e doc_ref sem espaço,
-- quebra de linha ou controle. Na classe negada da regex de URL a barra
-- invertida vai dobrada, porque barra única antes do colchete escaparia
-- o fechamento da classe e o PostgreSQL recusaria a regex inteira.
-- Motivo de ausência só do vocabulário controlado, cobertura com as
-- mesmas regras dos dois lados e chaves
-- compostas impedindo versão, conjunto ou artefato de outra fonte.
--
-- Sem fornecedor, sem banco provisionado e sem segredo: aplicar apenas
-- no PostgreSQL local de desenvolvimento, ou em banco futuro aprovado
-- por Vitor conforme a ADR 0004. Chave de API nunca é coluna.

BEGIN;

CREATE SCHEMA IF NOT EXISTS bruto;
CREATE SCHEMA IF NOT EXISTS normalizado;

-- Catálogo de fontes, modelo lógico seção 5.4. Identidade estável com
-- slug legível; atributos da ficha vivem nas tabelas de versão.
CREATE TABLE normalizado.source_publishers (
    id uuid PRIMARY KEY,
    slug text NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    recorded_at timestamptz NOT NULL
);

CREATE TABLE normalizado.source_publisher_versions (
    id uuid PRIMARY KEY,
    publisher_id uuid NOT NULL
        REFERENCES normalizado.source_publishers (id),
    name text NOT NULL CHECK (btrim(name) <> ''),
    publisher_type text NOT NULL CHECK (btrim(publisher_type) <> ''),
    institutional_domain text,
    institutional_contact text,
    recorded_at timestamptz NOT NULL,
    superseded_at timestamptz
);

CREATE UNIQUE INDEX source_publisher_versions_current_idx
    ON normalizado.source_publisher_versions (publisher_id)
    WHERE superseded_at IS NULL;

CREATE TABLE normalizado.sources (
    id uuid PRIMARY KEY,
    slug text NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    publisher_id uuid NOT NULL
        REFERENCES normalizado.source_publishers (id),
    recorded_at timestamptz NOT NULL,
    CONSTRAINT sources_id_publisher_unique UNIQUE (id, publisher_id)
);

-- Status reflete o documento de inventário, sem promoção por inferência:
-- aprovada para ingestão inicial, inventariada não aprovada ou pendente
-- de avaliação. Ausência de URL, licença ou periodicidade é nomeada com
-- motivo do vocabulário controlado, e a cobertura declarada da ficha
-- mora aqui, com denominador, para a parcialidade não sumir no banco.
CREATE TABLE normalizado.source_versions (
    id uuid PRIMARY KEY,
    source_id uuid NOT NULL REFERENCES normalizado.sources (id),
    name text NOT NULL CHECK (btrim(name) <> ''),
    source_kind text NOT NULL CHECK (
        source_kind IN ('api', 'portal', 'bulk_download', 'document')
    ),
    status text NOT NULL CHECK (
        status IN (
            'approved_initial_ingestion',
            'inventoried_not_approved',
            'pending_evaluation'
        )
    ),
    official_url text CHECK (
        official_url IS NULL
        OR official_url ~ ('^https://([a-z0-9-]+\.)*(ibge\.gov\.br|tse\.jus\.br)'
            || '(/[^[:space:][:cntrl:]\\]*)?$')
    ),
    url_absence_reason text,
    scope_description text NOT NULL CHECK (btrim(scope_description) <> ''),
    license_summary text CHECK (
        license_summary IS NULL OR btrim(license_summary) <> ''
    ),
    license_absence_reason text,
    update_frequency text CHECK (
        update_frequency IS NULL OR btrim(update_frequency) <> ''
    ),
    update_frequency_absence_reason text,
    known_limitations text CHECK (
        known_limitations IS NULL OR btrim(known_limitations) <> ''
    ),
    doc_ref text NOT NULL CHECK (
        doc_ref ~ '^docs/[A-Za-z0-9_./-]+\.md$' AND doc_ref NOT LIKE '%..%'
    ),
    coverage_status text NOT NULL CHECK (
        coverage_status IN ('complete', 'partial', 'unknown')
    ),
    coverage_scope_description text NOT NULL
        CHECK (btrim(coverage_scope_description) <> ''),
    coverage_missing_description text,
    coverage_expected_records bigint CHECK (
        coverage_expected_records IS NULL OR coverage_expected_records >= 0
    ),
    coverage_observed_records bigint CHECK (
        coverage_observed_records IS NULL OR coverage_observed_records >= 0
    ),
    coverage_expected_total_reference text CHECK (
        coverage_expected_total_reference IS NULL
        OR (
            coverage_expected_total_reference ~ '^docs/[A-Za-z0-9_./-]+\.md$'
            AND coverage_expected_total_reference NOT LIKE '%..%'
        )
    ),
    last_assessed_at timestamptz,
    assessed_by text,
    recorded_at timestamptz NOT NULL,
    superseded_at timestamptz,
    CONSTRAINT source_versions_id_source_unique UNIQUE (id, source_id),
    CHECK ((official_url IS NULL) = (url_absence_reason IS NOT NULL)),
    CHECK (
        status <> 'approved_initial_ingestion' OR official_url IS NOT NULL
    ),
    CHECK ((license_summary IS NULL) = (license_absence_reason IS NOT NULL)),
    CHECK (
        (update_frequency IS NULL)
        = (update_frequency_absence_reason IS NOT NULL)
    ),
    CHECK (
        url_absence_reason IS NULL OR url_absence_reason IN (
            'unknown', 'not_provided_by_source', 'not_applicable',
                'withheld_for_privacy', 'not_yet_collected',
                'not_confirmed_in_inventory', 'not_declared_in_catalog'
        )
    ),
    CHECK (
        license_absence_reason IS NULL OR license_absence_reason IN (
            'unknown', 'not_provided_by_source', 'not_applicable',
                'withheld_for_privacy', 'not_yet_collected',
                'not_confirmed_in_inventory', 'not_declared_in_catalog'
        )
    ),
    CHECK (
        update_frequency_absence_reason IS NULL OR update_frequency_absence_reason IN (
            'unknown', 'not_provided_by_source', 'not_applicable',
                'withheld_for_privacy', 'not_yet_collected',
                'not_confirmed_in_inventory', 'not_declared_in_catalog'
        )
    ),
    CHECK (
        coverage_status <> 'partial'
        OR (
            coverage_missing_description IS NOT NULL
            AND btrim(coverage_missing_description) <> ''
            AND (
                coverage_expected_records IS NULL
                OR coverage_expected_records > 0
            )
            AND (
                coverage_expected_records IS NULL
                OR coverage_observed_records IS NULL
                OR coverage_observed_records < coverage_expected_records
            )
        )
    ),
    CHECK (
        coverage_status <> 'complete'
        OR (
            coverage_missing_description IS NULL
            AND coverage_expected_records IS NOT NULL
            AND coverage_expected_records > 0
            AND coverage_observed_records = coverage_expected_records
            AND coverage_expected_total_reference IS NOT NULL
        )
    ),
    CHECK (
        coverage_status <> 'unknown'
        OR (
            coverage_expected_records IS NULL
            AND coverage_observed_records IS NULL
            AND coverage_missing_description IS NULL
            AND coverage_expected_total_reference IS NULL
        )
    )
);

CREATE UNIQUE INDEX source_versions_current_idx
    ON normalizado.source_versions (source_id)
    WHERE superseded_at IS NULL;

CREATE TABLE normalizado.source_datasets (
    id uuid PRIMARY KEY,
    slug text NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    source_id uuid NOT NULL REFERENCES normalizado.sources (id),
    recorded_at timestamptz NOT NULL,
    CONSTRAINT source_datasets_id_source_unique UNIQUE (id, source_id)
);

-- Licença e periodicidade variam por conjunto, caso TSE: nunca presumidas
-- a partir da fonte-mãe. Cobertura do conjunto segue as mesmas regras.
CREATE TABLE normalizado.source_dataset_versions (
    id uuid PRIMARY KEY,
    source_dataset_id uuid NOT NULL
        REFERENCES normalizado.source_datasets (id),
    name text NOT NULL CHECK (btrim(name) <> ''),
    status text NOT NULL CHECK (
        status IN (
            'approved_initial_ingestion',
            'inventoried_not_approved',
            'pending_evaluation'
        )
    ),
    official_url text CHECK (
        official_url IS NULL
        OR official_url ~ ('^https://([a-z0-9-]+\.)*(ibge\.gov\.br|tse\.jus\.br)'
            || '(/[^[:space:][:cntrl:]\\]*)?$')
    ),
    url_absence_reason text,
    scope_description text NOT NULL CHECK (btrim(scope_description) <> ''),
    format text CHECK (format IS NULL OR btrim(format) <> ''),
    license_summary text CHECK (
        license_summary IS NULL OR btrim(license_summary) <> ''
    ),
    license_absence_reason text,
    update_frequency text CHECK (
        update_frequency IS NULL OR btrim(update_frequency) <> ''
    ),
    update_frequency_absence_reason text,
    known_limitations text CHECK (
        known_limitations IS NULL OR btrim(known_limitations) <> ''
    ),
    doc_ref text NOT NULL CHECK (
        doc_ref ~ '^docs/[A-Za-z0-9_./-]+\.md$' AND doc_ref NOT LIKE '%..%'
    ),
    coverage_status text NOT NULL CHECK (
        coverage_status IN ('complete', 'partial', 'unknown')
    ),
    coverage_scope_description text NOT NULL
        CHECK (btrim(coverage_scope_description) <> ''),
    coverage_missing_description text,
    coverage_expected_records bigint CHECK (
        coverage_expected_records IS NULL OR coverage_expected_records >= 0
    ),
    coverage_observed_records bigint CHECK (
        coverage_observed_records IS NULL OR coverage_observed_records >= 0
    ),
    coverage_expected_total_reference text CHECK (
        coverage_expected_total_reference IS NULL
        OR (
            coverage_expected_total_reference ~ '^docs/[A-Za-z0-9_./-]+\.md$'
            AND coverage_expected_total_reference NOT LIKE '%..%'
        )
    ),
    recorded_at timestamptz NOT NULL,
    superseded_at timestamptz,
    CONSTRAINT source_dataset_versions_id_dataset_unique
        UNIQUE (id, source_dataset_id),
    CHECK ((official_url IS NULL) = (url_absence_reason IS NOT NULL)),
    CHECK (
        status <> 'approved_initial_ingestion' OR official_url IS NOT NULL
    ),
    CHECK ((license_summary IS NULL) = (license_absence_reason IS NOT NULL)),
    CHECK (
        (update_frequency IS NULL)
        = (update_frequency_absence_reason IS NOT NULL)
    ),
    CHECK (
        url_absence_reason IS NULL OR url_absence_reason IN (
            'unknown', 'not_provided_by_source', 'not_applicable',
                'withheld_for_privacy', 'not_yet_collected',
                'not_confirmed_in_inventory', 'not_declared_in_catalog'
        )
    ),
    CHECK (
        license_absence_reason IS NULL OR license_absence_reason IN (
            'unknown', 'not_provided_by_source', 'not_applicable',
                'withheld_for_privacy', 'not_yet_collected',
                'not_confirmed_in_inventory', 'not_declared_in_catalog'
        )
    ),
    CHECK (
        update_frequency_absence_reason IS NULL OR update_frequency_absence_reason IN (
            'unknown', 'not_provided_by_source', 'not_applicable',
                'withheld_for_privacy', 'not_yet_collected',
                'not_confirmed_in_inventory', 'not_declared_in_catalog'
        )
    ),
    CHECK (
        coverage_status <> 'partial'
        OR (
            coverage_missing_description IS NOT NULL
            AND btrim(coverage_missing_description) <> ''
            AND (
                coverage_expected_records IS NULL
                OR coverage_expected_records > 0
            )
            AND (
                coverage_expected_records IS NULL
                OR coverage_observed_records IS NULL
                OR coverage_observed_records < coverage_expected_records
            )
        )
    ),
    CHECK (
        coverage_status <> 'complete'
        OR (
            coverage_missing_description IS NULL
            AND coverage_expected_records IS NOT NULL
            AND coverage_expected_records > 0
            AND coverage_observed_records = coverage_expected_records
            AND coverage_expected_total_reference IS NOT NULL
        )
    ),
    CHECK (
        coverage_status <> 'unknown'
        OR (
            coverage_expected_records IS NULL
            AND coverage_observed_records IS NULL
            AND coverage_missing_description IS NULL
            AND coverage_expected_total_reference IS NULL
        )
    )
);

CREATE UNIQUE INDEX source_dataset_versions_current_idx
    ON normalizado.source_dataset_versions (source_dataset_id)
    WHERE superseded_at IS NULL;

-- Vínculo da coleta da 0001 com o catálogo. Colunas anuláveis: coleta
-- antiga sem ficha continua válida para auditoria, mas não sustenta
-- publicação até o vínculo ser registrado. Pares e chaves compostas
-- impedem versão sem fonte, conjunto sem fonte-mãe e versão de outra
-- fonte ou de outro conjunto.
ALTER TABLE bruto.ingestion_runs
    ADD COLUMN source_id uuid REFERENCES normalizado.sources (id),
    ADD COLUMN source_version_id uuid,
    ADD COLUMN source_dataset_id uuid,
    ADD COLUMN source_dataset_version_id uuid,
    ADD CONSTRAINT ingestion_runs_source_pair_check CHECK (
        (source_id IS NULL) = (source_version_id IS NULL)
    ),
    ADD CONSTRAINT ingestion_runs_dataset_pair_check CHECK (
        (source_dataset_id IS NULL)
        = (source_dataset_version_id IS NULL)
    ),
    ADD CONSTRAINT ingestion_runs_dataset_requires_source_check CHECK (
        source_dataset_id IS NULL OR source_id IS NOT NULL
    ),
    ADD CONSTRAINT ingestion_runs_source_version_fk
        FOREIGN KEY (source_version_id, source_id)
        REFERENCES normalizado.source_versions (id, source_id),
    ADD CONSTRAINT ingestion_runs_dataset_fk
        FOREIGN KEY (source_dataset_id, source_id)
        REFERENCES normalizado.source_datasets (id, source_id),
    ADD CONSTRAINT ingestion_runs_dataset_version_fk
        FOREIGN KEY (source_dataset_version_id, source_dataset_id)
        REFERENCES normalizado.source_dataset_versions
            (id, source_dataset_id);

-- Alvo das chaves compostas de artefato e proveniência: coleta ligada a
-- outra fonte não casa com o registro que a cita.
CREATE UNIQUE INDEX ingestion_runs_id_source_idx
    ON bruto.ingestion_runs (id, source_id);

-- Artefato capturado, modelo lógico seção 4.2: unidade de integridade,
-- com hash SHA-256, data de coleta e caminho de localização recuperável
-- ou motivo de indisponibilidade registrado.
CREATE TABLE bruto.source_artifacts (
    id uuid PRIMARY KEY,
    source_id uuid NOT NULL REFERENCES normalizado.sources (id),
    source_version_id uuid NOT NULL,
    source_dataset_id uuid,
    source_dataset_version_id uuid,
    ingestion_run_id uuid,
    origin_url text CHECK (
        origin_url IS NULL OR origin_url ~
            ('^https://([a-z0-9-]+\.)*(ibge\.gov\.br|tse\.jus\.br)'
            || '(/[^[:space:][:cntrl:]\\]*)?$')
    ),
    origin_identifier text CHECK (
        origin_identifier IS NULL OR btrim(origin_identifier) <> ''
    ),
    locator_unavailability_reason text CHECK (
        locator_unavailability_reason IS NULL
        OR btrim(locator_unavailability_reason) <> ''
    ),
    storage_reference text CHECK (
        storage_reference IS NULL OR btrim(storage_reference) <> ''
    ),
    title text CHECK (title IS NULL OR btrim(title) <> ''),
    media_type text NOT NULL CHECK (btrim(media_type) <> ''),
    byte_size bigint CHECK (byte_size IS NULL OR byte_size >= 0),
    content_hash text NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$'),
    hash_algorithm text NOT NULL DEFAULT 'sha256'
        CHECK (hash_algorithm = 'sha256'),
    source_published_at timestamptz,
    retrieved_at timestamptz NOT NULL,
    license_at_capture text CHECK (
        license_at_capture IS NULL OR btrim(license_at_capture) <> ''
    ),
    capture_method text NOT NULL CHECK (btrim(capture_method) <> ''),
    personal_data_class text NOT NULL CHECK (
        personal_data_class IN ('none', 'personal', 'sensitive')
    ),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT source_artifacts_id_source_unique UNIQUE (id, source_id),
    CONSTRAINT source_artifacts_source_version_fk
        FOREIGN KEY (source_version_id, source_id)
        REFERENCES normalizado.source_versions (id, source_id),
    CONSTRAINT source_artifacts_dataset_fk
        FOREIGN KEY (source_dataset_id, source_id)
        REFERENCES normalizado.source_datasets (id, source_id),
    CONSTRAINT source_artifacts_dataset_version_fk
        FOREIGN KEY (source_dataset_version_id, source_dataset_id)
        REFERENCES normalizado.source_dataset_versions
            (id, source_dataset_id),
    CONSTRAINT source_artifacts_ingestion_run_fk
        FOREIGN KEY (ingestion_run_id, source_id)
        REFERENCES bruto.ingestion_runs (id, source_id),
    CHECK (
        (source_dataset_id IS NULL)
        = (source_dataset_version_id IS NULL)
    ),
    CHECK (
        origin_url IS NOT NULL
        OR origin_identifier IS NOT NULL
        OR storage_reference IS NOT NULL
        OR locator_unavailability_reason IS NOT NULL
    ),
    CHECK (
        source_published_at IS NULL OR source_published_at <= retrieved_at
    )
);

CREATE INDEX source_artifacts_hash_idx
    ON bruto.source_artifacts (content_hash);
CREATE INDEX source_artifacts_source_idx
    ON bruto.source_artifacts (source_id, retrieved_at);

-- Transformação versionada e execução, modelo lógico seção 5.6.
CREATE TABLE normalizado.transformations (
    id uuid PRIMARY KEY,
    name text NOT NULL CHECK (btrim(name) <> ''),
    version text NOT NULL CHECK (btrim(version) <> ''),
    purpose text NOT NULL CHECK (btrim(purpose) <> ''),
    code_reference text NOT NULL CHECK (btrim(code_reference) <> ''),
    parameters_schema jsonb,
    known_limitations text CHECK (
        known_limitations IS NULL OR btrim(known_limitations) <> ''
    ),
    recorded_at timestamptz NOT NULL,
    superseded_at timestamptz,
    UNIQUE (name, version)
);

CREATE TABLE normalizado.transformation_runs (
    id uuid PRIMARY KEY,
    transformation_id uuid NOT NULL
        REFERENCES normalizado.transformations (id),
    parameters jsonb,
    parameters_absence_reason text,
    reference_period_from date,
    reference_period_to date,
    started_at timestamptz NOT NULL,
    finished_at timestamptz,
    status text NOT NULL CHECK (
        status IN ('running', 'succeeded', 'partial_success', 'failed')
    ),
    environment_summary text,
    responsible text NOT NULL CHECK (btrim(responsible) <> ''),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    CHECK ((parameters IS NULL) = (parameters_absence_reason IS NOT NULL)),
    CHECK (
        parameters_absence_reason IS NULL OR parameters_absence_reason IN (
            'unknown', 'not_provided_by_source', 'not_applicable',
                'withheld_for_privacy', 'not_yet_collected',
                'not_confirmed_in_inventory', 'not_declared_in_catalog'
        )
    ),
    CHECK (finished_at IS NULL OR finished_at >= started_at),
    CHECK (
        status = 'running' OR finished_at IS NOT NULL
    ),
    CHECK (
        reference_period_to IS NULL
        OR reference_period_from IS NULL
        OR reference_period_to >= reference_period_from
    )
);

CREATE TABLE normalizado.transformation_inputs (
    transformation_run_id uuid NOT NULL
        REFERENCES normalizado.transformation_runs (id),
    input_kind text NOT NULL CHECK (
        input_kind IN (
            'source_artifact', 'raw_record', 'dataset_release',
            'evidence', 'assertion'
        )
    ),
    input_id uuid NOT NULL,
    role text,
    PRIMARY KEY (transformation_run_id, input_kind, input_id)
);

CREATE TABLE normalizado.transformation_outputs (
    transformation_run_id uuid NOT NULL
        REFERENCES normalizado.transformation_runs (id),
    output_kind text NOT NULL CHECK (
        output_kind IN (
            'entity_version', 'dataset_release', 'assertion', 'raw_record'
        )
    ),
    output_id uuid NOT NULL,
    role text,
    PRIMARY KEY (transformation_run_id, output_kind, output_id)
);

-- Registro de proveniência de um dado ingerido: origem no catálogo,
-- artefato com hash, coleta em bruto.ingestion_runs e transformação
-- aplicada são obrigatórios, e as chaves compostas exigem que artefato,
-- coleta, versão e conjunto sejam todos da mesma fonte. Cobertura
-- parcial nomeia o que falta, completa exige denominador e referência
-- do total esperado, valor ausente exige motivo e nunca é estimado.
CREATE TABLE normalizado.provenance_records (
    id uuid PRIMARY KEY,
    source_id uuid NOT NULL REFERENCES normalizado.sources (id),
    source_version_id uuid NOT NULL,
    source_dataset_id uuid,
    source_dataset_version_id uuid,
    source_artifact_id uuid NOT NULL,
    ingestion_run_id uuid NOT NULL,
    transformation_run_id uuid NOT NULL
        REFERENCES normalizado.transformation_runs (id),
    record_locator text CHECK (
        record_locator IS NULL OR btrim(record_locator) <> ''
    ),
    coverage_status text NOT NULL CHECK (
        coverage_status IN ('complete', 'partial', 'unknown')
    ),
    coverage_scope_description text NOT NULL
        CHECK (btrim(coverage_scope_description) <> ''),
    coverage_missing_description text,
    expected_records bigint CHECK (
        expected_records IS NULL OR expected_records >= 0
    ),
    observed_records bigint CHECK (
        observed_records IS NULL OR observed_records >= 0
    ),
    expected_total_reference text CHECK (
        expected_total_reference IS NULL
        OR (
            expected_total_reference ~ '^docs/[A-Za-z0-9_./-]+\.md$'
            AND expected_total_reference NOT LIKE '%..%'
        )
    ),
    value_present boolean NOT NULL DEFAULT true,
    value_absence_reason text,
    absent_value_estimated boolean NOT NULL DEFAULT false
        CHECK (absent_value_estimated = false),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    superseded_at timestamptz,
    CONSTRAINT provenance_records_source_version_fk
        FOREIGN KEY (source_version_id, source_id)
        REFERENCES normalizado.source_versions (id, source_id),
    CONSTRAINT provenance_records_dataset_fk
        FOREIGN KEY (source_dataset_id, source_id)
        REFERENCES normalizado.source_datasets (id, source_id),
    CONSTRAINT provenance_records_dataset_version_fk
        FOREIGN KEY (source_dataset_version_id, source_dataset_id)
        REFERENCES normalizado.source_dataset_versions
            (id, source_dataset_id),
    CONSTRAINT provenance_records_artifact_fk
        FOREIGN KEY (source_artifact_id, source_id)
        REFERENCES bruto.source_artifacts (id, source_id),
    CONSTRAINT provenance_records_ingestion_run_fk
        FOREIGN KEY (ingestion_run_id, source_id)
        REFERENCES bruto.ingestion_runs (id, source_id),
    CHECK (
        (source_dataset_id IS NULL)
        = (source_dataset_version_id IS NULL)
    ),
    CHECK (
        coverage_status <> 'partial'
        OR (
            coverage_missing_description IS NOT NULL
            AND btrim(coverage_missing_description) <> ''
            AND (expected_records IS NULL OR expected_records > 0)
            AND (
                expected_records IS NULL
                OR observed_records IS NULL
                OR observed_records < expected_records
            )
        )
    ),
    CHECK (
        coverage_status <> 'complete'
        OR (
            coverage_missing_description IS NULL
            AND expected_records IS NOT NULL
            AND expected_records > 0
            AND observed_records = expected_records
            AND expected_total_reference IS NOT NULL
        )
    ),
    CHECK (
        coverage_status <> 'unknown'
        OR (
            expected_records IS NULL
            AND observed_records IS NULL
            AND coverage_missing_description IS NULL
            AND expected_total_reference IS NULL
        )
    ),
    CHECK ((value_present = false) = (value_absence_reason IS NOT NULL)),
    CHECK (
        value_absence_reason IS NULL OR value_absence_reason IN (
            'unknown', 'not_provided_by_source', 'not_applicable',
                'withheld_for_privacy', 'not_yet_collected',
                'not_confirmed_in_inventory', 'not_declared_in_catalog'
        )
    )
);

CREATE INDEX provenance_records_source_idx
    ON normalizado.provenance_records (source_id, recorded_at);
CREATE INDEX provenance_records_run_idx
    ON normalizado.provenance_records (ingestion_run_id);

-- Carga inicial do catálogo, espelho exato de
-- apps/api/app/catalog/catalog.py, conferida campo a campo em teste
-- (apps/api/tests/test_catalog_provenance.py). Nenhum literal quebra no
-- meio do valor: texto longo concatena com || entre palavras e campo
-- de identidade, URL e doc_ref, vai em literal único.
--
-- IDs UUIDv5 reproduzíveis: namespace 4dfe51f9-772f-5dc4-a948-a44f620b2010,
-- que é o UUIDv5 no namespace URL padrão de
-- "urn:veritasbr:catalogo-fontes", e nome "<tipo>:<slug>", com tipo em
-- publisher, publisher_version, source, source_version, dataset e
-- dataset_version. A fórmula vive em catalog_uuid() nos modelos.
--
-- A fonte-mãe tse-dados-abertos-2026, portal de dados abertos do TSE,
-- existe nos dois lados: aqui como linha de sources e no Python como
-- entrada kind portal, mãe declarada dos dez conjuntos eleitorais.

INSERT INTO normalizado.source_publishers (
    id, slug, recorded_at) VALUES
    ('16de18de-2fb8-552f-9934-fc2b74d9a30f', 'ibge', now()),
    ('7b8438c8-da67-549c-9ded-3dd9be46cf4a', 'tse', now());

INSERT INTO normalizado.source_publisher_versions (
    id, publisher_id, name, publisher_type, recorded_at) VALUES
    ('53f52c6a-8468-5c2a-9659-20eea0db32ef', '16de18de-2fb8-552f-9934-fc2b74d9a30f',
     'Instituto Brasileiro de Geografia e Estatística (IBGE)', 'federal_agency', now()),
    ('cae9226f-4d0e-5800-92d9-b885b94015c6', '7b8438c8-da67-549c-9ded-3dd9be46cf4a',
     'Tribunal Superior Eleitoral (TSE)', 'electoral_court', now());

INSERT INTO normalizado.sources (
    id, slug, publisher_id, recorded_at) VALUES
    ('fb67e998-fca4-5ea7-8939-ca6aab8a75db', 'ibge-localidades',
     '16de18de-2fb8-552f-9934-fc2b74d9a30f', now()),
    ('f8330e44-4d7a-5138-a54f-104ddb26f5cb', 'ibge-malhas',
     '16de18de-2fb8-552f-9934-fc2b74d9a30f', now()),
    ('fe97fb7a-b15c-522b-bb59-c819b764fe91', 'ibge-series-estatisticas',
     '16de18de-2fb8-552f-9934-fc2b74d9a30f', now()),
    ('b51bdaa5-874b-5a14-b888-79a9568d7cd9', 'tse-dados-abertos-2026',
     '7b8438c8-da67-549c-9ded-3dd9be46cf4a', now());

INSERT INTO normalizado.source_versions (
    id, source_id, name, source_kind, status, official_url, url_absence_reason,
    scope_description, license_summary, license_absence_reason, update_frequency,
    update_frequency_absence_reason, known_limitations, doc_ref, coverage_status,
    coverage_scope_description, coverage_missing_description, coverage_expected_records,
    coverage_observed_records, coverage_expected_total_reference, recorded_at) VALUES
    ('7724175a-b561-57a5-82ae-87c268b5c376', 'fb67e998-fca4-5ea7-8939-ca6aab8a75db',
     'IBGE, API de Localidades', 'api', 'approved_initial_ingestion',
     'https://servicodados.ibge.gov.br/api/docs/localidades', NULL,
     'Divisão territorial oficial, UFs, municípios com código de ' ||
     '7 dígitos, distritos e hierarquia territorial',
     'Sem licença nomeada declarada na API; dados abertos ' ||
     'federais sob LAI e Decreto nº 8.777/2016, citando o IBGE; ' ||
     'o inventário registra reutilização livre inclusive ' ||
     'comercial, com ressalva a confirmar na avaliação da ficha',
     NULL, 'Sem calendário fixo, reflete a base vigente', NULL,
     'API não informa ETag nem Last-Modified de forma confiável; ' ||
     'coletar com hash do conteúdo',
     'docs/06-fontes/inventario-fontes-oficiais.md', 'partial',
     'União, 27 UFs e municípios da base vigente',
     '5.570 de 5.571 municípios divulgados na carga da #11, ' ||
     'Brasília como exclusão nomeada e União sem código ' ||
     'inventado',
     5571, 5570, 'docs/03-dados/cadastro-entes-federativos.md', now()),
    ('ce350e14-4bc9-5514-a254-960dedda334e', 'f8330e44-4d7a-5138-a54f-104ddb26f5cb',
     'IBGE, malhas territoriais', 'api', 'pending_evaluation', NULL,
     'not_confirmed_in_inventory',
     'Malhas territoriais em GeoJSON por API própria, citadas no ' ||
     'inventário sem ficha própria',
     NULL, 'not_confirmed_in_inventory', NULL, 'not_confirmed_in_inventory',
     'Avaliar separadamente antes de qualquer coleta, conforme ' ||
     'fontes-oficiais-brasil-v1.md',
     'docs/06-fontes/inventario-fontes-oficiais.md', 'unknown', 'Não avaliada neste corte', NULL,
     NULL, NULL, NULL, now()),
    ('ad88cdc1-3768-565a-93c2-c8bf42a4a465', 'fe97fb7a-b15c-522b-bb59-c819b764fe91',
     'IBGE, séries estatísticas', 'api', 'pending_evaluation', NULL,
     'not_confirmed_in_inventory',
     'Séries estatísticas do IBGE, citadas no levantamento v1 só ' ||
     'como avaliação separada pendente',
     NULL, 'not_confirmed_in_inventory', NULL, 'not_confirmed_in_inventory',
     'Nome segue o inventário, que fala só em séries ' ||
     'estatísticas como avaliação separada; microdados ' ||
     'estatísticos têm sigilo e termos próprios e não fazem ' ||
     'parte da fonte de Localidades',
     'docs/06-fontes/fontes-oficiais-brasil-v1.md', 'unknown', 'Não avaliada neste corte', NULL,
     NULL, NULL, NULL, now()),
    ('a4f1718c-9d19-53d5-8f05-ce88a7be0f49', 'b51bdaa5-874b-5a14-b888-79a9568d7cd9',
     'TSE, Portal de Dados Abertos', 'portal', 'inventoried_not_approved',
     'https://dadosabertos.tse.jus.br/', NULL,
     'Conjuntos eleitorais oficiais em arquivos abertos', NULL, 'not_declared_in_catalog', NULL,
     'not_declared_in_catalog', 'Fonte-mãe dos conjuntos eleitorais deste catálogo; licença ' ||
     'e periodicidade variam por conjunto e nunca são presumidas ' ||
     'a partir do portal',
     'docs/06-fontes/fontes-eleitorais-2026.md', 'unknown',
     'Não avaliada neste corte; completude se prova por ' ||
     'conjunto, na ingestão arquivo a arquivo',
     NULL, NULL, NULL, NULL, now());

INSERT INTO normalizado.source_datasets (
    id, slug, source_id, recorded_at) VALUES
    ('21900db3-7f62-5a94-a2e5-36974c2281b5', 'tse-candidatos-2026',
     'b51bdaa5-874b-5a14-b888-79a9568d7cd9', now()),
    ('9d66842d-a969-5ec6-af16-1be48b677081', 'tse-resultados-2026',
     'b51bdaa5-874b-5a14-b888-79a9568d7cd9', now()),
    ('cbe2e350-471d-56d1-90c8-ad5777f32565', 'tse-prestacao-contas-eleitorais-2026',
     'b51bdaa5-874b-5a14-b888-79a9568d7cd9', now()),
    ('65249d4e-f813-566c-ad71-c68fc211074c', 'tse-prestacao-contas-partidarias-2026',
     'b51bdaa5-874b-5a14-b888-79a9568d7cd9', now()),
    ('4c32d371-722e-5555-b484-2b08a9b1d06c', 'tse-partido-2026',
     'b51bdaa5-874b-5a14-b888-79a9568d7cd9', now()),
    ('7508cef2-4632-5214-b47b-a1b193fc23f7', 'tse-eleitorado-2026',
     'b51bdaa5-874b-5a14-b888-79a9568d7cd9', now()),
    ('640c1cf7-b272-5567-8cc6-9b987172af4a', 'tse-comparecimento-abstencao-2026',
     'b51bdaa5-874b-5a14-b888-79a9568d7cd9', now()),
    ('a360d407-1e9b-5511-8c0e-4de90db81441', 'tse-pesquisas-eleitorais-2026',
     'b51bdaa5-874b-5a14-b888-79a9568d7cd9', now()),
    ('7bbf6c00-b2e4-5e5f-8530-6896862fdf8c', 'tse-codigos-uf-municipios',
     'b51bdaa5-874b-5a14-b888-79a9568d7cd9', now()),
    ('fabcad5a-fad8-553e-bbc7-c5380189bfee', 'tse-boletim-urna-2026',
     'b51bdaa5-874b-5a14-b888-79a9568d7cd9', now());

INSERT INTO normalizado.source_dataset_versions (
    id, source_dataset_id, name, status, official_url, url_absence_reason, scope_description,
    license_summary, license_absence_reason, update_frequency, update_frequency_absence_reason,
    known_limitations, doc_ref, coverage_status, coverage_scope_description,
    coverage_missing_description, coverage_expected_records, coverage_observed_records,
    coverage_expected_total_reference, recorded_at) VALUES
    ('71e6e038-da6e-568c-8f58-da433f9ce715', '21900db3-7f62-5a94-a2e5-36974c2281b5',
     'TSE, Candidatos 2026', 'inventoried_not_approved',
     'https://dadosabertos.tse.jus.br/dataset/candidatos-2026', NULL,
     'Candidaturas, bens declarados, coligações, vagas e certidões',
     'Creative Commons Atribuição, declarada no catálogo do TSE', NULL,
     '4 vezes ao dia durante o ciclo, declarado no catálogo', NULL,
     'Bens são declaração do candidato; certidões e fotos exigem ' ||
     'revisão de privacidade antes de republicar',
     'docs/06-fontes/fontes-eleitorais-2026.md', 'unknown',
     'Brasil, Eleições Gerais de 2026, conforme o inventário; ' ||
     'completude só se prova na ingestão arquivo a arquivo',
     NULL, NULL, NULL, NULL, now()),
    ('d6cc3822-d32f-5804-b53e-311ecb058208', '9d66842d-a969-5ec6-af16-1be48b677081',
     'TSE, Resultados 2026', 'inventoried_not_approved',
     'https://dadosabertos.tse.jus.br/dataset/resultados-2026', NULL,
     'Votação por cargo, município, zona e seção, 1º e 2º turnos',
     'Creative Commons Atribuição, declarada no catálogo do TSE', NULL,
     'Diária, declarada no catálogo', NULL,
     'Retotalização e decisão judicial posterior podem mudar ' ||
     'votos válidos e eleitos; marcar o instante da captura',
     'docs/06-fontes/fontes-eleitorais-2026.md', 'unknown',
     'Brasil, Eleições Gerais de 2026, conforme o inventário; ' ||
     'completude só se prova na ingestão arquivo a arquivo',
     NULL, NULL, NULL, NULL, now()),
    ('cfebf397-37bf-5db0-9ed0-e2de39ed7c85', 'cbe2e350-471d-56d1-90c8-ad5777f32565',
     'TSE, Prestação de contas eleitorais 2026', 'inventoried_not_approved',
     'https://dadosabertos.tse.jus.br/dataset/prestacao-de-contas-eleitorais-2026', NULL,
     'Contas de candidatos e órgãos partidários, extratos e ' ||
     'documentos',
     'Creative Commons Atribuição, declarada no catálogo do TSE', NULL, NULL,
     'not_declared_in_catalog', 'Metadado anterior ao pleito; completude das contas finais ' ||
     'não provada pelo catálogo',
     'docs/06-fontes/fontes-eleitorais-2026.md', 'unknown',
     'Brasil, Eleições Gerais de 2026, conforme o inventário; ' ||
     'completude só se prova na ingestão arquivo a arquivo',
     NULL, NULL, NULL, NULL, now()),
    ('23c3898c-07a1-5793-a23c-6173c75d343c', '65249d4e-f813-566c-ad71-c68fc211074c',
     'TSE, Prestação de contas partidárias 2026', 'inventoried_not_approved',
     'https://dadosabertos.tse.jus.br/dataset/prestacao-de-contas-partidarias-2026', NULL,
     'Contas anuais partidárias e notas fiscais',
     'Creative Commons Atribuição, declarada no catálogo do TSE', NULL,
     'Semanal, declarada no catálogo', NULL, 'Conta anual partidária não é conta de campanha',
     'docs/06-fontes/fontes-eleitorais-2026.md', 'unknown',
     'Brasil, Eleições Gerais de 2026, conforme o inventário; ' ||
     'completude só se prova na ingestão arquivo a arquivo',
     NULL, NULL, NULL, NULL, now()),
    ('1a0324f3-4ba7-59a0-949b-795617b8154a', '4c32d371-722e-5555-b484-2b08a9b1d06c',
     'TSE, Partido 2026', 'inventoried_not_approved',
     'https://dadosabertos.tse.jus.br/dataset/partido-2026', NULL,
     'Perfil de filiação partidária da eleição de 2026',
     'Creative Commons Atribuição, declarada no catálogo do TSE', NULL,
     'Sob demanda, declarada no catálogo', NULL,
     'Filiação individual é dado pessoal e político sensível; só ' ||
     'agregado com finalidade',
     'docs/06-fontes/fontes-eleitorais-2026.md', 'unknown',
     'Brasil, Eleições Gerais de 2026, conforme o inventário; ' ||
     'completude só se prova na ingestão arquivo a arquivo',
     NULL, NULL, NULL, NULL, now()),
    ('d33245d2-a373-55f9-8df9-21e06114c368', '7508cef2-4632-5214-b47b-a1b193fc23f7',
     'TSE, Eleitorado 2026', 'inventoried_not_approved',
     'https://dadosabertos.tse.jus.br/dataset/eleitorado-2026', NULL,
     'Eleitorado agregado, locais de votação e perfil por seção',
     'Creative Commons Atribuição, declarada no catálogo do TSE', NULL,
     'Sob demanda, declarada no catálogo', NULL,
     'Só agregado entra; célula pequena pode reidentificar, ' ||
     'aplicar limiar mínimo e supressão',
     'docs/06-fontes/fontes-eleitorais-2026.md', 'unknown',
     'Brasil, Eleições Gerais de 2026, conforme o inventário; ' ||
     'completude só se prova na ingestão arquivo a arquivo',
     NULL, NULL, NULL, NULL, now()),
    ('d5359bb8-9a09-54a3-a9ec-7519ad4d94e0', '640c1cf7-b272-5567-8cc6-9b987172af4a',
     'TSE, Comparecimento e abstenção 2026', 'inventoried_not_approved',
     'https://dadosabertos.tse.jus.br/dataset/comparecimento-e-abstencao-2026', NULL,
     'Comparecimento e abstenção agregados por local e seção', NULL, 'not_declared_in_catalog',
     'A cada eleição, declarada no catálogo', NULL,
     'Licença não declarada no catálogo conferido; conferir ' ||
     'antes de reutilizar',
     'docs/06-fontes/fontes-eleitorais-2026.md', 'unknown',
     'Brasil, Eleições Gerais de 2026, conforme o inventário; ' ||
     'completude só se prova na ingestão arquivo a arquivo',
     NULL, NULL, NULL, NULL, now()),
    ('ddd2584d-53fd-5605-ac7f-6fe06f13b5f9', 'a360d407-1e9b-5511-8c0e-4de90db81441',
     'TSE, Pesquisas eleitorais registradas 2026', 'inventoried_not_approved',
     'https://dadosabertos.tse.jus.br/dataset/pesquisas-eleitorais-2026', NULL,
     'Pesquisas registradas, contratantes, pagantes e questionários',
     'Creative Commons Atribuição, declarada no catálogo do TSE', NULL,
     'Diária, declarada no catálogo', NULL,
     'Registro não valida qualidade nem resultado; estimativa ' ||
     'com margem, nunca fato de votação',
     'docs/06-fontes/fontes-eleitorais-2026.md', 'unknown',
     'Brasil, Eleições Gerais de 2026, conforme o inventário; ' ||
     'completude só se prova na ingestão arquivo a arquivo',
     NULL, NULL, NULL, NULL, now()),
    ('74941eb6-976a-5ae3-87ba-2a88ee4119fc', '7bbf6c00-b2e4-5e5f-8530-6896862fdf8c',
     'TSE e IBGE, códigos oficiais de UF e municípios', 'inventoried_not_approved',
     'https://dadosabertos.tse.jus.br/dataset/' ||
     'codigos-oficiais-de-uf-e-municipios-segundo-o-tse-e-o-ibge',
     NULL, 'Correspondência oficial entre código TSE e código IBGE',
     'Creative Commons Atribuição, declarada no catálogo do TSE', NULL,
     'Sob demanda, declarada no catálogo', NULL,
     'Única ponte autorizada entre município eleitoral e ' ||
     'município IBGE; não correspondido fica nomeado, nunca ' ||
     'aproximado',
     'docs/06-fontes/fontes-eleitorais-2026.md', 'unknown',
     'Brasil, Eleições Gerais de 2026, conforme o inventário; ' ||
     'completude só se prova na ingestão arquivo a arquivo',
     NULL, NULL, NULL, NULL, now()),
    ('956ea347-a0f7-5bab-85a0-60fbaf3cffc1', 'fabcad5a-fad8-553e-bbc7-c5380189bfee',
     'TSE, Boletim de urna 2026', 'inventoried_not_approved',
     'https://dadosabertos.tse.jus.br/dataset/resultados-2026-boletim-de-urna', NULL,
     'Boletins de urna por UF e turno, com hash SHA2 da fonte',
     'Creative Commons Atribuição, declarada no catálogo do TSE', NULL, NULL,
     'not_declared_in_catalog', 'Conjunto de apoio e auditoria, fora do primeiro recorte de ' ||
     'publicação do inventário',
     'docs/06-fontes/fontes-eleitorais-2026.md', 'unknown',
     'Brasil, Eleições Gerais de 2026, conforme o inventário; ' ||
     'completude só se prova na ingestão arquivo a arquivo',
     NULL, NULL, NULL, NULL, now());

COMMIT;
