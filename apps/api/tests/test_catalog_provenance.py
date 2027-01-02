"""Testes do catálogo de fontes e da proveniência, issue #12."""

import re
import unittest
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import NAMESPACE_URL, uuid4, uuid5

from app.catalog import (
    CATALOG,
    CATALOG_ID_NAMESPACE,
    PUBLISHERS,
    Coverage,
    ProvenanceRecord,
    TransformationRef,
    catalog_uuid,
    get_entry,
    public_source_label,
    validate_catalog,
    validate_doc_ref,
    validate_entry,
    validate_official_url,
    validate_provenance,
)

NOW = datetime(2027, 1, 1, 18, 0, tzinfo=UTC)
HASH = "a" * 64


def valid_record(**overrides):
    data = dict(
        catalog_slug="ibge-localidades",
        artifact_url=(
            "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"
        ),
        collected_at=NOW - timedelta(hours=1),
        content_sha256=HASH,
        transformation=TransformationRef(
            name="ibge_localidades",
            version="1",
            description="Normaliza entes federativos da API de Localidades",
            code_reference="apps/api/app/ingestion/ibge_localidades.py",
        ),
        coverage=get_entry("ibge-localidades").coverage,
        ingestion_run_id=uuid4(),
    )
    data.update(overrides)
    return ProvenanceRecord(**data)


class CatalogRealTest(unittest.TestCase):
    def test_catalogo_real_valida_e_slugs_unicos(self):
        validate_catalog()
        self.assertEqual(len(CATALOG), 14)

    def test_so_ibge_localidades_aprovada(self):
        approved = [
            e.slug for e in CATALOG if e.status == "approved_initial_ingestion"
        ]
        self.assertEqual(approved, ["ibge-localidades"])

    def test_tse_inventariado_nao_aprovado(self):
        tse = [e for e in CATALOG if e.slug.startswith("tse-")]
        # Dez conjuntos mais a fonte-mãe, o portal de dados abertos.
        self.assertEqual(len(tse), 11)
        datasets = [e for e in tse if e.is_dataset]
        self.assertEqual(len(datasets), 10)
        for entry in tse:
            self.assertEqual(entry.status, "inventoried_not_approved")
            self.assertTrue(entry.official_url.startswith("https://"))
            self.assertIn("tse.jus.br", entry.official_url)
        portal = get_entry("tse-dados-abertos-2026")
        self.assertEqual(portal.kind, "portal")
        for entry in datasets:
            self.assertEqual(entry.parent_slug, portal.slug)

    def test_malhas_e_series_sem_url_inventada(self):
        for slug in ("ibge-malhas", "ibge-series-estatisticas"):
            entry = get_entry(slug)
            self.assertIsNone(entry.official_url)
            self.assertEqual(entry.url_absence_reason, "not_confirmed_in_inventory")
            self.assertEqual(entry.status, "pending_evaluation")

    def test_toda_entrada_rastreavel_ao_doc(self):
        for entry in CATALOG:
            self.assertTrue(entry.doc_ref.startswith("docs/06-fontes/"))

    def test_licenca_ausente_nomeada_no_comparecimento(self):
        entry = get_entry("tse-comparecimento-abstencao-2026")
        self.assertIsNone(entry.license_summary)
        self.assertEqual(entry.license_absence_reason, "not_declared_in_catalog")

    def test_cobertura_ibge_parcial_nomeada(self):
        coverage = get_entry("ibge-localidades").coverage
        self.assertEqual(coverage.status, "partial")
        self.assertEqual((coverage.observed_records, coverage.expected_records),
                         (5570, 5571))
        self.assertIn("Brasília", coverage.missing_description)


class EntryValidationTest(unittest.TestCase):
    def test_aprovada_sem_url_reprova(self):
        entry = replace(
            get_entry("ibge-malhas"), status="approved_initial_ingestion"
        )
        with self.assertRaises(ValueError):
            validate_entry(entry)

    def test_url_fora_de_dominio_oficial_reprova(self):
        entry = replace(
            get_entry("ibge-localidades"),
            official_url="https://exemplo.com/localidades",
        )
        with self.assertRaises(ValueError):
            validate_entry(entry)

    def test_url_http_reprova(self):
        entry = replace(
            get_entry("ibge-localidades"),
            official_url="http://servicodados.ibge.gov.br/api/docs/localidades",
        )
        with self.assertRaises(ValueError):
            validate_entry(entry)

    def test_ausencia_sem_motivo_reprova(self):
        entry = replace(get_entry("ibge-malhas"), url_absence_reason=None)
        with self.assertRaises(ValueError):
            validate_entry(entry)

    def test_status_inventado_reprova(self):
        entry = replace(get_entry("tse-candidatos-2026"), status="approved")
        with self.assertRaises(ValueError):
            validate_entry(entry)


class CoverageValidationTest(unittest.TestCase):
    def test_parcial_sem_descricao_reprova(self):
        with self.assertRaises(ValueError):
            Coverage(status="partial", scope_description="Brasil").validate()

    def test_completa_sem_denominador_reprova(self):
        with self.assertRaises(ValueError):
            Coverage(status="complete", scope_description="Brasil").validate()

    def test_desconhecida_com_contagem_reprova(self):
        with self.assertRaises(ValueError):
            Coverage(
                status="unknown",
                scope_description="Brasil",
                expected_records=10,
            ).validate()


class ProvenanceValidationTest(unittest.TestCase):
    def test_registro_valido(self):
        validate_provenance(valid_record(), now=NOW)

    def test_hash_invalido_reprova(self):
        for bad in ("abc", "A" * 64, "g" * 64, ""):
            with self.assertRaises(ValueError):
                validate_provenance(valid_record(content_sha256=bad), now=NOW)

    def test_sem_transformacao_reprova(self):
        with self.assertRaises(ValueError):
            validate_provenance(valid_record(transformation=None), now=NOW)

    def test_coleta_no_futuro_reprova(self):
        with self.assertRaises(ValueError):
            validate_provenance(
                valid_record(collected_at=NOW + timedelta(hours=1)), now=NOW
            )

    def test_coleta_sem_fuso_reprova(self):
        with self.assertRaises(ValueError):
            validate_provenance(
                valid_record(collected_at=datetime(2027, 1, 1, 12, 0)), now=NOW
            )

    def test_publicacao_posterior_a_coleta_reprova(self):
        with self.assertRaises(ValueError):
            validate_provenance(
                valid_record(source_published_at=NOW), now=NOW
            )

    def test_valor_ausente_estimado_reprova(self):
        with self.assertRaises(ValueError):
            validate_provenance(
                valid_record(
                    value_present=False,
                    value_absence_reason="not_provided_by_source",
                    absent_value_estimated=True,
                ),
                now=NOW,
            )

    def test_valor_ausente_sem_motivo_reprova(self):
        with self.assertRaises(ValueError):
            validate_provenance(valid_record(value_present=False), now=NOW)

    def test_valor_ausente_nomeado_valida(self):
        validate_provenance(
            valid_record(
                value_present=False,
                value_absence_reason="not_provided_by_source",
            ),
            now=NOW,
        )


class PublicLabelTest(unittest.TestCase):
    def test_rotulo_mostra_fonte_hash_e_cobertura_parcial(self):
        label = public_source_label(
            get_entry("ibge-localidades"), valid_record()
        )
        self.assertEqual(label["publisher"], get_entry("ibge-localidades").publisher)
        self.assertEqual(label["content_sha256"], HASH)
        self.assertEqual(label["coverage_status"], "partial")
        self.assertIn("Cobertura parcial", label["coverage_text"])
        self.assertIn("ibge_localidades 1", label["transformation"])
        self.assertEqual(label["status"], "approved_initial_ingestion")
        self.assertEqual(label["catalog_slug"], "ibge-localidades")
        self.assertEqual(
            label["doc_ref"], "docs/06-fontes/inventario-fontes-oficiais.md"
        )
        self.assertTrue(label["ingestion_run_id"])

    def test_rotulo_de_outra_fonte_reprova(self):
        with self.assertRaises(ValueError):
            public_source_label(
                get_entry("tse-candidatos-2026"), valid_record()
            )


class IdentityHygieneTest(unittest.TestCase):
    """B1: newline e controle nunca entram em URL, doc_ref ou texto."""

    def test_url_com_newline_espaco_ou_porta_reprova(self):
        base = "https://dadosabertos.tse.jus.br/dataset/candidatos-2026"
        for bad in (
            base.replace("candidatos", "candidatos-\n 2026"),
            base.replace("candidatos", "candidatos 2026"),
            " https://dadosabertos.tse.jus.br/dataset/candidatos-2026",
            "https://dadosabertos.tse.jus.br:8443/dataset/candidatos-2026",
            "https://dadosabertos.tse.jus.br\\dataset\\candidatos-2026",
        ):
            with self.assertRaises(ValueError, msg=bad):
                validate_official_url(bad)

    def test_doc_ref_com_newline_ou_espaco_reprova(self):
        for bad in (
            "docs/06-fontes/fontes-\n eleitorais-2026.md",
            "docs/06-fontes/fontes eleitorais.md",
            "docs/../segredo.md",
            "docs/06-fontes/fontes-eleitorais-2026.txt",
        ):
            with self.assertRaises(ValueError, msg=bad):
                validate_doc_ref(bad)

    def test_texto_da_ficha_com_newline_reprova(self):
        entry = replace(
            get_entry("ibge-localidades"),
            scope_description="Divisão territorial\n oficial",
        )
        with self.assertRaises(ValueError):
            validate_entry(entry)

    def test_conjunto_sem_fonte_mae_reprova(self):
        entry = replace(get_entry("tse-candidatos-2026"), parent_slug=None)
        with self.assertRaises(ValueError):
            validate_entry(entry)


class CoverageHardeningTest(unittest.TestCase):
    def test_completa_com_sobrecobertura_reprova(self):
        with self.assertRaises(ValueError):
            Coverage(
                status="complete",
                scope_description="Brasil",
                expected_records=10,
                observed_records=11,
                expected_total_reference="docs/03-dados/x.md",
            ).validate()

    def test_completa_com_zero_reprova(self):
        with self.assertRaises(ValueError):
            Coverage(
                status="complete",
                scope_description="Brasil",
                expected_records=0,
                observed_records=0,
                expected_total_reference="docs/03-dados/x.md",
            ).validate()

    def test_parcial_com_falta_vazia_reprova(self):
        with self.assertRaises(ValueError):
            Coverage(
                status="partial",
                scope_description="Brasil",
                missing_description="   ",
            ).validate()


class PublicLabelGateTest(unittest.TestCase):
    """B3: rótulo público só para fonte aprovada com coleta registrada."""

    def test_pendente_de_avaliacao_sem_url_reprova(self):
        record = valid_record(catalog_slug="ibge-malhas")
        with self.assertRaises(ValueError):
            public_source_label(get_entry("ibge-malhas"), record)

    def test_inventariada_nao_aprovada_reprova(self):
        record = valid_record(catalog_slug="tse-candidatos-2026")
        with self.assertRaises(ValueError):
            public_source_label(get_entry("tse-candidatos-2026"), record)

    def test_sem_coleta_registrada_reprova(self):
        with self.assertRaises(ValueError):
            public_source_label(
                get_entry("ibge-localidades"),
                valid_record(ingestion_run_id=None),
            )


def _sql_literals(sql):
    """Todos os literais de string do SQL, crus, para caçar newline."""
    literals, i = [], 0
    while i < len(sql):
        if sql[i] == "'" and (i == 0 or sql[i - 1] != "'"):
            j, chars = i + 1, []
            while j < len(sql):
                if sql[j] == "'":
                    if j + 1 < len(sql) and sql[j + 1] == "'":
                        chars.append("''")
                        j += 2
                        continue
                    break
                chars.append(sql[j])
                j += 1
            literals.append("".join(chars))
            i = j + 1
        else:
            i += 1
    return literals


def _parse_inserts(sql):
    """Lê INSERT INTO tabela (colunas) VALUES (...), (...) da carga."""
    inserts = {}
    pattern = re.compile(
        r"INSERT INTO ([\w.]+) \((.*?)\) VALUES\n(.*?);\n",
        re.DOTALL,
    )
    for table, cols, body in pattern.findall(sql):
        columns = [c.strip() for c in cols.replace("\n", " ").split(",")]
        rows, depth, current, in_str = [], 0, "", False
        i = 0
        while i < len(body):
            char = body[i]
            if in_str:
                current += char
                if char == "'":
                    if i + 1 < len(body) and body[i + 1] == "'":
                        current += body[i + 1]
                        i += 1
                    else:
                        in_str = False
            elif char == "'":
                in_str = True
                current += char
            elif char == "(":
                depth += 1
                if depth > 1:
                    current += char
            elif char == ")":
                depth -= 1
                if depth == 0:
                    rows.append(current)
                    current = ""
                else:
                    current += char
            elif depth >= 1:
                current += char
            i += 1
        parsed_rows = []
        for row in rows:
            values, current, in_str, i = [], "", False, 0
            while i < len(row):
                char = row[i]
                if in_str:
                    current += char
                    if char == "'":
                        if i + 1 < len(row) and row[i + 1] == "'":
                            current += row[i + 1]
                            i += 1
                        else:
                            in_str = False
                elif char == "'":
                    in_str = True
                    current += char
                elif char == ",":
                    values.append(current.strip())
                    current = ""
                else:
                    current += char
                i += 1
            values.append(current.strip())
            parsed = {}
            for column, raw in zip(columns, values, strict=False):
                if raw == "NULL":
                    parsed[column] = None
                elif raw == "now()":
                    parsed[column] = "now()"
                elif raw.isdigit():
                    parsed[column] = int(raw)
                else:
                    parts = re.findall(r"'((?:[^']|'')*)'", raw)
                    parsed[column] = "".join(
                        part.replace("''", "'") for part in parts
                    )
            parsed_rows.append(parsed)
        inserts[table] = parsed_rows
    return inserts


class SqlMirrorTest(unittest.TestCase):
    """B1/B2: a carga da 0002 é espelho exato do catálogo Python."""

    @classmethod
    def setUpClass(cls):
        migration = (
            Path(__file__).resolve().parents[3]
            / "db/migrations/0002_catalogo_fontes_proveniencia.sql"
        )
        cls.sql = migration.read_text(encoding="utf-8")
        cls.inserts = _parse_inserts(cls.sql)

    def test_regex_url_sql_barra_invertida_dobrada(self):
        # Barra única antes do colchete escapa o fechamento da classe
        # negada e o PostgreSQL recusa a regex (brackets not balanced):
        # a barreira contra barra invertida exige a barra dobrada.
        self.assertEqual(self.sql.count(r"[:cntrl:]\\]"), 3)
        self.assertNotIn(r"[:cntrl:]\]", self.sql.replace(r"[:cntrl:]\\]", ""))

    def test_nenhum_literal_sql_com_newline(self):
        for literal in _sql_literals(self.sql):
            self.assertNotIn("\n", literal)
            self.assertNotIn("\r", literal)

    def test_namespace_uuid_documentado_e_reproduzivel(self):
        self.assertEqual(
            CATALOG_ID_NAMESPACE,
            uuid5(NAMESPACE_URL, "urn:veritasbr:catalogo-fontes"),
        )
        self.assertIn(str(CATALOG_ID_NAMESPACE), self.sql)

    def test_publicadores_espelhados(self):
        rows = self.inserts["normalizado.source_publishers"]
        self.assertEqual(
            {row["slug"]: row["id"] for row in rows},
            {p.slug: str(catalog_uuid("publisher", p.slug))
             for p in PUBLISHERS},
        )
        versions = self.inserts["normalizado.source_publisher_versions"]
        by_id = {row["publisher_id"]: row for row in versions}
        for publisher in PUBLISHERS:
            row = by_id[str(catalog_uuid("publisher", publisher.slug))]
            self.assertEqual(
                row["id"],
                str(catalog_uuid("publisher_version", publisher.slug)),
            )
            self.assertEqual(row["name"], publisher.name)
            self.assertEqual(row["publisher_type"], publisher.publisher_type)

    def _check_entry_row(self, entry, row):
        expected = {
            "name": entry.name,
            "status": entry.status,
            "official_url": entry.official_url,
            "url_absence_reason": entry.url_absence_reason,
            "scope_description": entry.scope_description,
            "license_summary": entry.license_summary,
            "license_absence_reason": entry.license_absence_reason,
            "update_frequency": entry.update_frequency,
            "update_frequency_absence_reason":
                entry.update_frequency_absence_reason,
            "known_limitations": entry.known_limitations,
            "doc_ref": entry.doc_ref,
            "coverage_status": entry.coverage.status,
            "coverage_scope_description":
                entry.coverage.scope_description,
            "coverage_missing_description":
                entry.coverage.missing_description,
            "coverage_expected_records": entry.coverage.expected_records,
            "coverage_observed_records": entry.coverage.observed_records,
            "coverage_expected_total_reference":
                entry.coverage.expected_total_reference,
        }
        for column, value in expected.items():
            self.assertEqual(row[column], value, f"{entry.slug}.{column}")

    def test_fontes_e_conjuntos_espelhados_campo_a_campo(self):
        sources = [e for e in CATALOG if not e.is_dataset]
        datasets = [e for e in CATALOG if e.is_dataset]
        source_rows = self.inserts["normalizado.sources"]
        self.assertEqual(
            {row["slug"] for row in source_rows},
            {entry.slug for entry in sources},
        )
        for row in source_rows:
            entry = get_entry(row["slug"])
            self.assertEqual(row["id"], str(catalog_uuid("source", row["slug"])))
            self.assertEqual(
                row["publisher_id"],
                str(catalog_uuid("publisher", entry.publisher_slug)),
            )
        version_rows = {
            row["source_id"]: row
            for row in self.inserts["normalizado.source_versions"]
        }
        self.assertEqual(len(version_rows), len(sources))
        for entry in sources:
            row = version_rows[str(catalog_uuid("source", entry.slug))]
            self.assertEqual(
                row["id"], str(catalog_uuid("source_version", entry.slug))
            )
            self.assertEqual(row["source_kind"], entry.kind)
            self._check_entry_row(entry, row)

        dataset_rows = self.inserts["normalizado.source_datasets"]
        self.assertEqual(
            {row["slug"] for row in dataset_rows},
            {entry.slug for entry in datasets},
        )
        for row in dataset_rows:
            entry = get_entry(row["slug"])
            self.assertEqual(
                row["id"], str(catalog_uuid("dataset", row["slug"]))
            )
            self.assertEqual(
                row["source_id"],
                str(catalog_uuid("source", entry.parent_slug)),
            )
        dataset_version_rows = {
            row["source_dataset_id"]: row
            for row in self.inserts["normalizado.source_dataset_versions"]
        }
        self.assertEqual(len(dataset_version_rows), len(datasets))
        for entry in datasets:
            row = dataset_version_rows[
                str(catalog_uuid("dataset", entry.slug))
            ]
            self.assertEqual(
                row["id"], str(catalog_uuid("dataset_version", entry.slug))
            )
            self._check_entry_row(entry, row)

    def test_cobertura_parcial_ibge_no_banco(self):
        rows = {
            row["source_id"]: row
            for row in self.inserts["normalizado.source_versions"]
        }
        row = rows[str(catalog_uuid("source", "ibge-localidades"))]
        self.assertEqual(row["coverage_status"], "partial")
        self.assertEqual(row["coverage_expected_records"], 5571)
        self.assertEqual(row["coverage_observed_records"], 5570)
        self.assertIn("Brasília", row["coverage_missing_description"])

    def test_url_codigos_exata_na_carga(self):
        rows = {
            row["source_dataset_id"]: row
            for row in self.inserts["normalizado.source_dataset_versions"]
        }
        row = rows[str(catalog_uuid("dataset", "tse-codigos-uf-municipios"))]
        self.assertEqual(
            row["official_url"],
            "https://dadosabertos.tse.jus.br/dataset/"
            "codigos-oficiais-de-uf-e-municipios-segundo-o-tse-e-o-ibge",
        )


if __name__ == "__main__":
    unittest.main()
