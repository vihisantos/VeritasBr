"""Testes do pipeline de ingestão federal da issue #13.

Rodam com pytest, no padrão da apps/api, e também com o unittest da
biblioteca padrão, sem rede e sem banco: a coleta é injetada com
payload sintético pequeno na forma da fonte oficial, e a composição
reduzida é declarada pela fixture, como nos testes do loader. A
composição real é exigida sem afrouxamento em teste próprio.
"""

import hashlib
import json
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from app.catalog import catalog_uuid
from app.ingestion import ibge_localidades as loader
from app.ingestion import pipeline
from app.ingestion.pipeline import main, run_pipeline, write_outputs

COLLECTED_AT = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)

STATES = [
    {"id": 35, "sigla": "SP", "nome": "São Paulo"},
    {"id": 53, "sigla": "DF", "nome": "Distrito Federal"},
    {"id": 11, "sigla": "RO", "nome": "Rondônia"},
]

MUNICIPALITIES = [
    {"id": 3550308, "nome": "São Paulo"},
    {"id": 1100015, "nome": "Alta Floresta D'Oeste"},
    {"id": 5300108, "nome": "Brasília"},
]

# Fixture em escala reduzida declara a própria composição; a exigência
# real (26 estados, 1 DF, piso de municípios) não é afrouxada na CLI.
COMPOSITION = {
    "expected_state_count": 2,
    "expected_federal_district_count": 1,
    "min_municipality_count": 1,
}


def body(payload) -> bytes:
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def fetcher_for(states=STATES, municipalities=MUNICIPALITIES):
    bodies = {
        loader.STATES_URL: body(states),
        loader.MUNICIPALITIES_URL: body(municipalities),
    }
    return lambda url: bodies[url]


def run_ok(**kwargs):
    return run_pipeline(
        fetcher=fetcher_for(),
        collected_at=COLLECTED_AT,
        capture_method="synthetic_fixture",
        composition=COMPOSITION,
        **kwargs,
    )


class TestGateDoCatalogo(unittest.TestCase):
    def test_fonte_inventariada_e_recusada_sem_coletar(self) -> None:
        calls = []

        def fetcher(url):
            calls.append(url)
            return body([])

        result = run_pipeline(
            "tse-candidatos-2026", fetcher=fetcher, collected_at=COLLECTED_AT
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.stage, "catalog_gate")
        self.assertEqual(calls, [])
        self.assertIsNone(result.load_sql)
        self.assertFalse(result.loadable)
        self.assertIsNotNone(result.alert)

    def test_fonte_pendente_e_recusada_sem_coletar(self) -> None:
        result = run_pipeline(
            "ibge-malhas",
            fetcher=lambda url: self.fail("não devia coletar"),
            collected_at=COLLECTED_AT,
        )
        self.assertFalse(result.ok)
        self.assertIn("pending_evaluation", result.errors[0])

    def test_fonte_fora_do_catalogo_e_recusada(self) -> None:
        result = run_pipeline(
            "fonte-inventada",
            fetcher=lambda url: self.fail("não devia coletar"),
            collected_at=COLLECTED_AT,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "catalog_gate")
        self.assertIsNotNone(result.alert)


class TestSucesso(unittest.TestCase):
    def test_sucesso_com_hash_qualidade_e_carga(self) -> None:
        result = run_ok()
        self.assertTrue(result.ok, result.errors)
        self.assertTrue(result.loadable)
        self.assertFalse(result.publishable)
        self.assertIsNone(result.alert)
        states_body = body(STATES)
        self.assertEqual(
            result.artifacts[0].sha256,
            hashlib.sha256(states_body).hexdigest(),
        )
        self.assertEqual(result.artifacts[0].byte_size, len(states_body))
        quality = result.quality_report
        self.assertEqual(quality["source_slug"], "ibge-localidades")
        self.assertEqual(quality["source_status"], "approved_initial_ingestion")
        self.assertEqual(
            quality["loaded_counts_by_type"],
            {"union": 1, "state": 2, "federal_district": 1, "municipality": 2},
        )
        self.assertEqual(quality["duplicates"]["municipality_codes"], [])

    def test_cobertura_parcial_nomeada_nunca_completa(self) -> None:
        coverage = run_ok().quality_report["coverage"]
        self.assertEqual(coverage["status"], "partial")
        self.assertEqual(coverage["expected_records"], 3)
        self.assertEqual(coverage["observed_records"], 2)
        self.assertIn("Brasília (5300108)", coverage["missing_description"])
        self.assertIn("exclusão nomeada", coverage["missing_description"])

    def test_sem_exclusao_cobertura_e_desconhecida_nao_completa(self) -> None:
        result = run_pipeline(
            fetcher=fetcher_for(municipalities=MUNICIPALITIES[:2]),
            collected_at=COLLECTED_AT,
            composition=COMPOSITION,
        )
        self.assertTrue(result.ok, result.errors)
        coverage = result.quality_report["coverage"]
        self.assertEqual(coverage["status"], "unknown")
        self.assertIsNone(coverage["expected_records"])

    def test_ausencias_nomeadas_sem_estimativa(self) -> None:
        absences = {item["field"]: item for item in run_ok().quality_report["absences"]}
        self.assertEqual(absences["ibge_code"]["count"], 1)
        self.assertEqual(absences["ibge_code"]["reason"], "not_applicable")
        self.assertEqual(
            absences["valid_from/valid_to"]["reason"], "not_provided_by_source"
        )

    def test_sql_liga_catalogo_e_artefatos_na_mesma_transacao(self) -> None:
        result = run_ok()
        sql = result.load_sql
        self.assertIsNotNone(sql)
        self.assertEqual(sql.count("BEGIN;"), 1)
        self.assertEqual(sql.count("COMMIT;"), 1)
        self.assertTrue(sql.rstrip().endswith("COMMIT;"))
        self.assertIn(str(catalog_uuid("source", "ibge-localidades")), sql)
        self.assertIn(
            str(catalog_uuid("source_version", "ibge-localidades")), sql
        )
        self.assertEqual(sql.count("INSERT INTO bruto.source_artifacts"), 2)
        self.assertIn(result.artifacts[0].sha256, sql)
        self.assertIn(result.artifacts[1].sha256, sql)
        self.assertIn(result.run_id, sql)
        self.assertIn("'draft'", sql)
        self.assertNotIn("'approved'", sql)

    def test_sql_escapa_apostrofo_e_e_deterministico(self) -> None:
        first, second = run_ok(), run_ok()
        self.assertEqual(first.load_sql, second.load_sql)
        self.assertEqual(first.run_id, second.run_id)
        self.assertIn("Alta Floresta D''Oeste", first.load_sql)
        self.assertEqual(pipeline._sql_text("a'b"), "'a''b'")
        self.assertEqual(pipeline._sql_text(None), "NULL")

    def test_dataset_normalizado_carrega_catalogo_e_qualidade(self) -> None:
        dataset = run_ok().normalized_dataset
        self.assertEqual(dataset["catalog"]["slug"], "ibge-localidades")
        self.assertTrue(dataset["quality_report"]["ok"])
        self.assertEqual(len(dataset["territorial_units"]), 6)


class TestFalhas(unittest.TestCase):
    def test_falha_de_rede_gera_alerta_e_nenhuma_carga(self) -> None:
        def fetcher(url):
            raise OSError("rede indisponível (sintético)")

        result = run_pipeline(fetcher=fetcher, collected_at=COLLECTED_AT)
        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "collection")
        self.assertIsNone(result.load_sql)
        self.assertFalse(result.loadable)
        self.assertEqual(result.alert["severity"], "error")
        self.assertFalse(result.alert["publishable"])
        self.assertIn("nenhuma carga", result.alert["message"])

    def test_falha_no_segundo_endpoint_preserva_bruto_coletado(self) -> None:
        def fetcher(url):
            if url == loader.STATES_URL:
                return body(STATES)
            raise TimeoutError("tempo esgotado (sintético)")

        result = run_pipeline(fetcher=fetcher, collected_at=COLLECTED_AT)
        self.assertFalse(result.ok)
        self.assertEqual(len(result.artifacts), 1)
        self.assertIsNone(result.load_sql)

    def test_json_invalido_e_falha_de_validacao_com_alerta(self) -> None:
        bodies = {loader.STATES_URL: b"{nao-e-json",
                  loader.MUNICIPALITIES_URL: body(MUNICIPALITIES)}
        result = run_pipeline(
            fetcher=lambda url: bodies[url], collected_at=COLLECTED_AT
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "validation")
        self.assertIsNone(result.load_sql)
        self.assertIsNotNone(result.alert)

    def test_payload_invalido_nao_produz_carga_e_nomeia_duplicidade(self) -> None:
        duplicated = MUNICIPALITIES + [dict(MUNICIPALITIES[0])]
        result = run_pipeline(
            fetcher=fetcher_for(municipalities=duplicated),
            collected_at=COLLECTED_AT,
            composition=COMPOSITION,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.stage, "validation")
        self.assertIsNone(result.load_sql)
        self.assertEqual(
            result.quality_report["duplicates"]["municipality_codes"],
            ["3550308"],
        )
        self.assertTrue(any("duplicado" in error for error in result.errors))

    def test_composicao_real_exigida_sem_afrouxamento(self) -> None:
        # Payload sintético pequeno sem declarar escala: a composição
        # real reprova, como na coleta de verdade via CLI.
        result = run_pipeline(
            fetcher=fetcher_for(), collected_at=COLLECTED_AT
        )
        self.assertFalse(result.ok)
        self.assertTrue(
            any("composição esperada" in error for error in result.errors)
        )
        self.assertIsNone(result.load_sql)


class TestSaidasECli(unittest.TestCase):
    def test_write_outputs_sucesso_grava_bruto_relatorio_e_carga(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            written = write_outputs(run_ok(), Path(tmp))
            names = {path.name for path in written}
            self.assertEqual(
                names,
                {"estados.json", "municipios.json", "execucao.json",
                 "carga.sql", "normalizado.json"},
            )
            summary = json.loads((Path(tmp) / "execucao.json").read_text())
            self.assertTrue(summary["loadable"])
            self.assertFalse(summary["publishable"])

    def test_write_outputs_falha_grava_alerta_e_nunca_carga(self) -> None:
        result = run_pipeline(
            "ibge-malhas",
            fetcher=lambda url: body([]),
            collected_at=COLLECTED_AT,
        )
        with tempfile.TemporaryDirectory() as tmp:
            write_outputs(result, Path(tmp))
            self.assertTrue((Path(tmp) / "alerta.json").exists())
            self.assertFalse((Path(tmp) / "carga.sql").exists())

    def test_diretorio_reutilizado_sucesso_depois_falha_e_recusado(self) -> None:
        # B1: falha gravada sobre sucesso anterior deixaria carga.sql
        # velha ao lado do alerta novo. Recusa sem tocar em nada.
        failure = run_pipeline(
            "ibge-malhas",
            fetcher=lambda url: body([]),
            collected_at=COLLECTED_AT,
        )
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            write_outputs(run_ok(), output)
            before = {
                path.relative_to(output): path.read_bytes()
                for path in output.rglob("*")
                if path.is_file()
            }
            with self.assertRaises(FileExistsError):
                write_outputs(failure, output)
            after = {
                path.relative_to(output): path.read_bytes()
                for path in output.rglob("*")
                if path.is_file()
            }
            self.assertEqual(after, before)
            self.assertFalse((output / "alerta.json").exists())

    def test_diretorio_reutilizado_falha_depois_sucesso_e_recusado(self) -> None:
        # B1 simétrico: sucesso sobre falha anterior deixaria
        # alerta.json velho ao lado da carga nova.
        failure = run_pipeline(
            "ibge-malhas",
            fetcher=lambda url: body([]),
            collected_at=COLLECTED_AT,
        )
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            write_outputs(failure, output)
            alert_before = (output / "alerta.json").read_bytes()
            summary_before = (output / "execucao.json").read_bytes()
            with self.assertRaises(FileExistsError):
                write_outputs(run_ok(), output)
            self.assertEqual((output / "alerta.json").read_bytes(), alert_before)
            self.assertEqual(
                (output / "execucao.json").read_bytes(), summary_before
            )
            self.assertFalse((output / "carga.sql").exists())
            self.assertFalse((output / "normalizado.json").exists())
            self.assertFalse((output / "raw").exists())

    def test_diretorio_reutilizado_raw_parcial_nao_pareia_coletas(self) -> None:
        # B1 no bruto: falha no segundo endpoint sobre sucesso anterior
        # parearia estados novo com municipios velho, par que nunca
        # coexistiu numa coleta.
        changed_states = [dict(STATES[0], nome="São Paulo (alterado)")] + STATES[1:]

        def fetcher(url):
            if url == loader.STATES_URL:
                return body(changed_states)
            raise TimeoutError("tempo esgotado (sintético)")

        partial = run_pipeline(fetcher=fetcher, collected_at=COLLECTED_AT)
        self.assertEqual(len(partial.artifacts), 1)
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            write_outputs(run_ok(), output)
            states_before = (output / "raw" / "estados.json").read_bytes()
            municipalities_before = (
                output / "raw" / "municipios.json"
            ).read_bytes()
            with self.assertRaises(FileExistsError):
                write_outputs(partial, output)
            self.assertEqual(
                (output / "raw" / "estados.json").read_bytes(), states_before
            )
            self.assertEqual(
                (output / "raw" / "municipios.json").read_bytes(),
                municipalities_before,
            )
            self.assertFalse((output / "alerta.json").exists())

    def test_cli_diretorio_reutilizado_recusa_sem_sobrescrever(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "saida"
            argv = ["--source", "ibge-malhas", "--output-dir", str(output)]
            self.assertEqual(main(argv), 1)
            alert_before = (output / "alerta.json").read_bytes()
            self.assertEqual(main(argv), 1)
            self.assertEqual((output / "alerta.json").read_bytes(), alert_before)

    def test_cli_dry_run_nao_grava_e_recusa_fonte_nao_aprovada(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "saida"
            exit_code = main(
                ["--source", "ibge-malhas", "--output-dir", str(output),
                 "--dry-run"]
            )
            self.assertEqual(exit_code, 1)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
