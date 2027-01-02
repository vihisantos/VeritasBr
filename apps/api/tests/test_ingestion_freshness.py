"""Testes da vigia de frescor da ingestão federal, issue #13.

Sem rede e sem banco: a evidência é o resumo real produzido pelo
pipeline sobre payload sintético pequeno na forma da fonte oficial,
como nos testes do pipeline, e o instante da conferência é injetado.
Fronteira exata da cadência, evidência ausente ou malformada, relógio
futuro e fonte não aprovada são casos nomeados: nada disso vira
frescor presumido.
"""

import copy
import json
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.ingestion import ibge_localidades as loader
from app.ingestion.freshness import evaluate_freshness, load_evidence, main
from app.ingestion.pipeline import run_pipeline, write_outputs

COLLECTED_AT = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)
CADENCE = timedelta(days=7)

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
COMPOSITION = {
    "expected_state_count": 2,
    "expected_federal_district_count": 1,
    "min_municipality_count": 1,
}


def summary_ok() -> dict:
    bodies = {
        loader.STATES_URL: json.dumps(STATES).encode("utf-8"),
        loader.MUNICIPALITIES_URL: json.dumps(MUNICIPALITIES).encode("utf-8"),
    }
    result = run_pipeline(
        fetcher=lambda url: bodies[url],
        collected_at=COLLECTED_AT,
        capture_method="synthetic_fixture",
        composition=COMPOSITION,
    )
    assert result.ok, result.errors
    return result.summary()


def evaluate(evidence, *, now=None, cadence=CADENCE, source="ibge-localidades"):
    return evaluate_freshness(
        evidence,
        source_slug=source,
        expected_cadence=cadence,
        now=now if now is not None else COLLECTED_AT + timedelta(days=1),
    )


class TestFrescoEAtrasado(unittest.TestCase):
    def test_dentro_da_cadencia_e_fresco_sem_alerta(self) -> None:
        assessment = evaluate(summary_ok())
        self.assertEqual(assessment.state, "fresh")
        self.assertEqual(assessment.reason, "within_expected_cadence")
        self.assertIsNone(assessment.alert)
        self.assertEqual(assessment.age_seconds, 86400.0)
        self.assertEqual(assessment.coverage_status, "partial")
        payload = assessment.to_dict()
        self.assertFalse(payload["publishable"])
        self.assertEqual(
            payload["cadence_origin"],
            "configured_by_caller_not_official_source_calendar",
        )
        self.assertEqual(
            payload["last_successful_collection_at"],
            COLLECTED_AT.isoformat(),
        )

    def test_fronteira_exata_da_cadencia_e_fresca(self) -> None:
        assessment = evaluate(summary_ok(), now=COLLECTED_AT + CADENCE)
        self.assertEqual(assessment.state, "fresh")
        self.assertEqual(assessment.age_seconds, CADENCE.total_seconds())

    def test_um_segundo_alem_da_cadencia_e_atrasado_com_alerta(self) -> None:
        assessment = evaluate(
            summary_ok(), now=COLLECTED_AT + CADENCE + timedelta(seconds=1)
        )
        self.assertEqual(assessment.state, "stale")
        self.assertEqual(assessment.reason, "cadence_exceeded")
        self.assertEqual(assessment.overdue_by_seconds, 1.0)
        alert = assessment.alert
        self.assertIsNotNone(alert)
        self.assertEqual(alert["severity"], "warning")
        self.assertEqual(alert["source_slug"], "ibge-localidades")
        self.assertEqual(
            alert["last_successful_collection_at"], COLLECTED_AT.isoformat()
        )
        self.assertEqual(alert["age_seconds"], CADENCE.total_seconds() + 1)
        self.assertEqual(alert["reason"], "cadence_exceeded")
        self.assertFalse(alert["publishable"])


class TestUnknownSemEvidenciaSuficiente(unittest.TestCase):
    def assert_unknown(self, assessment, reason: str) -> None:
        self.assertEqual(assessment.state, "unknown")
        self.assertEqual(assessment.reason, reason)
        self.assertIsNotNone(assessment.alert)
        self.assertEqual(assessment.alert["severity"], "error")
        self.assertFalse(assessment.to_dict()["publishable"])

    def test_sem_evidencia_e_unknown(self) -> None:
        self.assert_unknown(evaluate(None), "no_evidence")

    def test_sem_cadencia_configurada_e_unknown_sem_padrao(self) -> None:
        assessment = evaluate(summary_ok(), cadence=None)
        self.assert_unknown(assessment, "cadence_not_configured")
        self.assertIsNone(assessment.expected_cadence_seconds)

    def test_cadencia_invalida_e_unknown(self) -> None:
        for cadence in (timedelta(0), timedelta(days=-1)):
            with self.subTest(cadence=cadence):
                self.assert_unknown(
                    evaluate(summary_ok(), cadence=cadence), "cadence_invalid"
                )

    def test_relogio_futuro_e_unknown(self) -> None:
        assessment = evaluate(
            summary_ok(), now=COLLECTED_AT - timedelta(seconds=1)
        )
        self.assert_unknown(assessment, "collected_at_in_future")
        self.assertEqual(assessment.age_seconds, -1.0)
        self.assertEqual(
            assessment.last_successful_collection_at, COLLECTED_AT
        )

    def test_conferencia_sem_fuso_e_unknown(self) -> None:
        assessment = evaluate_freshness(
            summary_ok(),
            expected_cadence=CADENCE,
            now=datetime(2027, 1, 2, 12, 0),
        )
        self.assert_unknown(assessment, "invalid_check_time")
        self.assertIsNone(assessment.checked_at)

    def test_ultimo_registro_com_falha_e_unknown(self) -> None:
        result = run_pipeline(
            "ibge-localidades",
            fetcher=lambda url: (_ for _ in ()).throw(OSError("rede fora")),
            collected_at=COLLECTED_AT,
        )
        self.assertEqual(result.status, "failed")
        self.assert_unknown(
            evaluate(result.summary()), "last_recorded_run_failed"
        )

    def test_fonte_nao_aprovada_nunca_tem_frescor(self) -> None:
        evidence = summary_ok()
        evidence["source_slug"] = "tse-candidatos-2026"
        self.assert_unknown(
            evaluate(evidence, source="tse-candidatos-2026"),
            "source_not_approved",
        )

    def test_fonte_fora_do_catalogo_e_unknown(self) -> None:
        self.assert_unknown(
            evaluate(summary_ok(), source="fonte-inventada"),
            "source_not_in_catalog",
        )


class TestEvidenciaMalformada(unittest.TestCase):
    def assert_malformed(self, evidence) -> None:
        assessment = evaluate(evidence)
        self.assertEqual(assessment.state, "unknown")
        self.assertEqual(assessment.reason, "evidence_malformed")
        self.assertIsNotNone(assessment.alert)

    def test_nao_objeto_e_malformado(self) -> None:
        self.assert_malformed(["execucao"])
        self.assert_malformed("succeeded")

    def test_campos_essenciais_divergentes(self) -> None:
        mutations = [
            ("schema_version", 99),
            ("source_slug", "ibge-malhas"),
            ("run_id", ""),
            ("collected_at", "2027-01-01T12:00:00"),  # sem fuso
            ("collected_at", "não é data"),
            ("status", "running"),
            ("stage", "collection"),
            ("loadable", False),
            ("publishable", True),
            ("errors", ["erro escondido"]),
            ("alert", {"severity": "error"}),
            ("artifacts", []),
            ("quality_report", {}),
        ]
        for field, value in mutations:
            with self.subTest(field=field, value=value):
                evidence = summary_ok()
                evidence[field] = value
                self.assert_malformed(evidence)

    def test_artefato_sem_hash_ou_url_estranha(self) -> None:
        evidence = summary_ok()
        evidence["artifacts"][0]["sha256"] = "xyz"
        self.assert_malformed(evidence)

        evidence = summary_ok()
        evidence["artifacts"][0]["url"] = "https://exemplo.invalid/estados"
        self.assert_malformed(evidence)

        evidence = summary_ok()
        evidence["artifacts"] = evidence["artifacts"][:1]
        self.assert_malformed(evidence)

    def test_relatorio_de_outra_coleta_ou_reprovado(self) -> None:
        evidence = summary_ok()
        evidence["quality_report"]["collected_at"] = (
            COLLECTED_AT + timedelta(days=1)
        ).isoformat()
        self.assert_malformed(evidence)

        evidence = summary_ok()
        evidence["quality_report"]["ok"] = False
        self.assert_malformed(evidence)

        evidence = summary_ok()
        evidence["quality_report"]["artifacts"][0]["sha256"] = "0" * 64
        self.assert_malformed(evidence)

    def test_cobertura_complete_inventada_nao_conta(self) -> None:
        evidence = copy.deepcopy(summary_ok())
        evidence["quality_report"]["coverage"]["status"] = "complete"
        self.assert_malformed(evidence)


class TestCliELeituraDaEvidencia(unittest.TestCase):
    def test_load_evidence_de_diretorio_da_coleta(self) -> None:
        bodies = {
            loader.STATES_URL: json.dumps(STATES).encode("utf-8"),
            loader.MUNICIPALITIES_URL: json.dumps(MUNICIPALITIES).encode(
                "utf-8"
            ),
        }
        result = run_pipeline(
            fetcher=lambda url: bodies[url],
            collected_at=COLLECTED_AT,
            capture_method="synthetic_fixture",
            composition=COMPOSITION,
        )
        with tempfile.TemporaryDirectory() as tmp:
            write_outputs(result, Path(tmp) / "coleta")
            evidence, error = load_evidence(Path(tmp) / "coleta")
            self.assertIsNone(error)
            self.assertEqual(evidence["status"], "succeeded")
            code = main(
                [
                    "--evidence", str(Path(tmp) / "coleta"),
                    "--cadence-hours", "168",
                    "--now", (COLLECTED_AT + timedelta(days=1)).isoformat(),
                ]
            )
            self.assertEqual(code, 0)

    def test_cli_sem_evidencia_sai_um_com_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "nao-existe.json"
            code = main(
                ["--evidence", str(missing), "--cadence-hours", "168"]
            )
            self.assertEqual(code, 1)
            evidence, error = load_evidence(missing)
            self.assertIsNone(evidence)
            self.assertIn("ilegível", error)

    def test_cli_json_malformado_sai_um(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "execucao.json"
            path.write_text("{quebrado", encoding="utf-8")
            code = main(["--evidence", str(path), "--cadence-hours", "168"])
            self.assertEqual(code, 1)

    def test_cli_atrasado_sai_um_e_sem_cadencia_tambem(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "execucao.json"
            path.write_text(json.dumps(summary_ok()), encoding="utf-8")
            stale_now = (COLLECTED_AT + CADENCE + timedelta(hours=1)).isoformat()
            self.assertEqual(
                main(
                    [
                        "--evidence", str(path),
                        "--cadence-hours", "168",
                        "--now", stale_now,
                    ]
                ),
                1,
            )
            self.assertEqual(main(["--evidence", str(path)]), 1)


if __name__ == "__main__":
    unittest.main()
