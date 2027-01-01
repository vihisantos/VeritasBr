"""Testes da carga de entes federativos, com fixtures da fonte oficial.

Rodam com pytest, no padrão da apps/api, e também com o unittest da
biblioteca padrão, sem rede e sem banco.
"""

import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

from app.ingestion import ibge_localidades
from app.ingestion.ibge_localidades import (
    MIN_MUNICIPALITY_COUNT,
    main,
    to_dataset,
    to_sql,
    transform,
)

COLLECTED_AT = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)

STATES = [
    {"id": 35, "sigla": "SP", "nome": "São Paulo"},
    {"id": 53, "sigla": "DF", "nome": "Distrito Federal"},
    {"id": 11, "sigla": "RO", "nome": "Rondônia"},
]

MUNICIPALITIES = [
    {
        "id": 3550308,
        "nome": "São Paulo",
        "microrregiao": {"mesorregiao": {"UF": {"id": 35, "sigla": "SP"}}},
    },
    {
        "id": 1100015,
        "nome": "Alta Floresta D'Oeste",
        "microrregiao": {"mesorregiao": {"UF": {"id": 11, "sigla": "RO"}}},
    },
    {
        "id": 5300108,
        "nome": "Brasília",
        "microrregiao": {"mesorregiao": {"UF": {"id": 53, "sigla": "DF"}}},
    },
]


def run(states=STATES, municipalities=MUNICIPALITIES):
    # Fixture em escala reduzida declara a própria composição esperada;
    # a exigência real (26 estados, 1 DF, piso de municípios) é testada
    # sem afrouxamento em TestComposicaoEsperada, via run_default.
    return transform(
        states,
        municipalities,
        collected_at=COLLECTED_AT,
        states_sha256="a" * 64,
        municipalities_sha256="b" * 64,
        expected_state_count=2,
        expected_federal_district_count=1,
        min_municipality_count=1,
    )


def run_default(states, municipalities):
    """Transform com a composição esperada real, sem afrouxamento."""
    return transform(
        states,
        municipalities,
        collected_at=COLLECTED_AT,
        states_sha256="a" * 64,
        municipalities_sha256="b" * 64,
    )


def full_states(include_df=True):
    """26 estados sintéticos (códigos 11 a 36) e, a pedido, o DF."""
    states = [
        {"id": 11 + i, "sigla": f"A{chr(65 + i)}", "nome": f"Estado {11 + i}"}
        for i in range(26)
    ]
    if include_df:
        states.append({"id": 53, "sigla": "DF", "nome": "Distrito Federal"})
    return states


def full_municipalities(count=MIN_MUNICIPALITY_COUNT):
    return [
        {"id": int(f"{11 + i % 26}{i:05d}"), "nome": f"Município {i}"}
        for i in range(count)
    ]


BRASILIA = {"id": 5300108, "nome": "Brasília"}


class TestTransformacao(unittest.TestCase):
    def test_uniao_sem_codigo_inventado_e_sem_pai(self) -> None:
        result = run()
        union = next(u for u in result.units if u.type_code == "union")
        self.assertEqual(union.official_name, "União")
        self.assertIsNone(union.ibge_code)
        self.assertIsNone(union.parent_id)

    def test_df_e_ente_distrital_unico_e_brasilia_nao_e_municipio(self) -> None:
        result = run()
        distrital = [u for u in result.units if u.type_code == "federal_district"]
        self.assertEqual(len(distrital), 1)
        self.assertEqual(distrital[0].ibge_code, "53")
        self.assertNotIn("5300108", [u.ibge_code for u in result.units])
        self.assertEqual(
            [e["ibge_code"] for e in result.report.excluded], ["5300108"]
        )
        self.assertTrue(result.report.ok)

    def test_contagens_conferem_com_a_fonte_menos_exclusao_nomeada(self) -> None:
        result = run()
        self.assertEqual(
            result.report.source_counts,
            {"estados_endpoint": 3, "municipios_endpoint": 3},
        )
        self.assertEqual(
            result.report.loaded_counts,
            {"union": 1, "state": 2, "federal_district": 1, "municipality": 2},
        )

    def test_municipio_aponta_para_a_uf_do_prefixo(self) -> None:
        result = run()
        by_code = {u.ibge_code: u for u in result.units if u.ibge_code}
        self.assertEqual(by_code["3550308"].parent_id, by_code["35"].id)
        self.assertEqual(by_code["35"].parent_id, result.units[0].id)

    def test_vigencia_desconhecida_nunca_estimada(self) -> None:
        for unit in run().units:
            self.assertIsNone(unit.valid_from)
            self.assertIsNone(unit.valid_to)
            self.assertEqual(unit.valid_precision, "unknown")
            self.assertEqual(unit.absence_reason, "not_provided_by_source")

    def test_ids_deterministicos_entre_execucoes(self) -> None:
        self.assertEqual(
            [u.id for u in run().units], [u.id for u in run().units]
        )


class TestValidacaoDeIntegridade(unittest.TestCase):
    def test_codigo_duplicado_e_erro_nomeado(self) -> None:
        duplicated = MUNICIPALITIES + [dict(MUNICIPALITIES[0])]
        result = run(municipalities=duplicated)
        self.assertFalse(result.report.ok)
        self.assertTrue(any("duplicado" in e for e in result.report.errors))

    def test_nome_em_branco_e_erro_nomeado(self) -> None:
        blank = [dict(MUNICIPALITIES[0], nome="  ")]
        result = run(municipalities=blank)
        self.assertFalse(result.report.ok)
        self.assertTrue(any("nome em branco" in e for e in result.report.errors))

    def test_prefixo_de_uf_inexistente_e_erro_nomeado(self) -> None:
        orphan = [{"id": 9900001, "nome": "Lugar Nenhum"}]
        result = run(municipalities=orphan)
        self.assertFalse(result.report.ok)
        self.assertTrue(any("prefixo de UF" in e for e in result.report.errors))

    def test_prefixo_divergente_da_hierarquia_declarada_e_erro(self) -> None:
        divergent = [
            {
                "id": 3550308,
                "nome": "São Paulo",
                "microrregiao": {"mesorregiao": {"UF": {"id": 11, "sigla": "RO"}}},
            }
        ]
        result = run(municipalities=divergent)
        self.assertFalse(result.report.ok)
        self.assertTrue(any("diverge" in e for e in result.report.errors))

    def test_municipio_sob_o_df_e_erro(self) -> None:
        under_df = [{"id": 5300207, "nome": "Inventado"}]
        result = run(municipalities=under_df)
        self.assertFalse(result.report.ok)
        self.assertTrue(any("Distrito Federal" in e for e in result.report.errors))

    def test_falha_de_campo_complementar_nao_derruba_o_principal(self) -> None:
        # Sem microrregiao na resposta, o município segue carregado pelo
        # prefixo do código; a hierarquia declarada é só conferência.
        minimal = [{"id": 3550308, "nome": "São Paulo"}]
        result = run(municipalities=minimal)
        self.assertTrue(result.report.ok)
        self.assertEqual(result.report.loaded_counts["municipality"], 1)

    def test_resposta_que_nao_e_lista_e_erro(self) -> None:
        result = run(states={"erro": "inesperado"})
        self.assertFalse(result.report.ok)


class TestComposicaoEsperada(unittest.TestCase):
    """B1 da auditoria: fonte vazia, truncada ou sem DF não passa."""

    def test_fonte_vazia_e_erro_nomeado(self) -> None:
        result = run_default([], [])
        self.assertFalse(result.report.ok)
        self.assertEqual(
            result.report.loaded_counts,
            {"union": 1, "state": 0, "federal_district": 0, "municipality": 0},
        )
        self.assertTrue(any("estados (state)" in e for e in result.report.errors))
        self.assertTrue(
            any("Distrito Federal (federal_district)" in e for e in result.report.errors)
        )
        self.assertTrue(any("piso de sanidade" in e for e in result.report.errors))

    def test_sem_df_com_brasilia_presente_e_erro_nomeado(self) -> None:
        result = run_default(
            full_states(include_df=False), full_municipalities() + [BRASILIA]
        )
        self.assertFalse(result.report.ok)
        self.assertEqual(result.report.loaded_counts["federal_district"], 0)
        self.assertEqual(
            [e["ibge_code"] for e in result.report.excluded], ["5300108"]
        )
        self.assertTrue(
            any("Distrito Federal (federal_district)" in e for e in result.report.errors)
        )

    def test_municipios_zero_e_erro_nomeado(self) -> None:
        result = run_default(full_states(), [])
        self.assertFalse(result.report.ok)
        self.assertEqual(result.report.loaded_counts["municipality"], 0)
        self.assertTrue(any("piso de sanidade" in e for e in result.report.errors))

    def test_municipios_abaixo_do_piso_e_erro_nomeado(self) -> None:
        result = run_default(
            full_states(), full_municipalities(MIN_MUNICIPALITY_COUNT - 1)
        )
        self.assertFalse(result.report.ok)
        self.assertTrue(any("piso de sanidade" in e for e in result.report.errors))

    def test_estado_a_mais_quebra_a_composicao_exata(self) -> None:
        states = full_states() + [{"id": 37, "sigla": "ZZ", "nome": "Inventado"}]
        result = run_default(states, full_municipalities())
        self.assertFalse(result.report.ok)
        self.assertTrue(any("estados (state)" in e for e in result.report.errors))

    def test_composicao_completa_no_piso_passa_sem_fixar_contagem(self) -> None:
        # Exatamente o piso, não a contagem vigente: o piso é sanidade
        # contra truncamento, não constante de cobertura completa.
        result = run_default(full_states(), full_municipalities())
        self.assertTrue(result.report.ok, result.report.errors)
        self.assertEqual(
            result.report.loaded_counts,
            {
                "union": 1,
                "state": 26,
                "federal_district": 1,
                "municipality": MIN_MUNICIPALITY_COUNT,
            },
        )

    def test_cli_aborta_sem_gravar_carga_quando_fonte_vazia(self) -> None:
        empty = run_default([], [])
        with tempfile.TemporaryDirectory() as tmp:
            sql_path = Path(tmp) / "entes.sql"
            with mock.patch.object(
                ibge_localidades, "load_from_source", return_value=empty
            ):
                exit_code = main(["--sql-output", str(sql_path)])
            self.assertEqual(exit_code, 1)
            self.assertFalse(sql_path.exists())


class TestMenoresDaAuditoria(unittest.TestCase):
    def test_brasilia_duplicada_na_fonte_e_erro(self) -> None:
        result = run(municipalities=MUNICIPALITIES + [dict(BRASILIA)])
        self.assertFalse(result.report.ok)
        self.assertTrue(any("duplicado" in e for e in result.report.errors))
        self.assertEqual(len(result.report.excluded), 1)

    def test_brasilia_com_nome_em_branco_e_erro(self) -> None:
        blank = [dict(m) for m in MUNICIPALITIES]
        blank[-1]["nome"] = "  "
        result = run(municipalities=blank)
        self.assertFalse(result.report.ok)
        self.assertTrue(any("nome em branco" in e for e in result.report.errors))

    def test_sigla_duplicada_entre_ufs_e_erro(self) -> None:
        states = [dict(s) for s in STATES]
        states[2]["sigla"] = "SP"
        result = run(states=states)
        self.assertFalse(result.report.ok)
        self.assertTrue(
            any("sigla de UF duplicada" in e for e in result.report.errors)
        )

    def test_to_sql_recusa_relatorio_com_erro(self) -> None:
        result = run(municipalities=MUNICIPALITIES + [dict(MUNICIPALITIES[0])])
        self.assertFalse(result.report.ok)
        with self.assertRaises(ValueError) as raised:
            to_sql(result)
        self.assertIn("não gera SQL 'loaded'", str(raised.exception))


class TestSaidas(unittest.TestCase):
    def test_dataset_carrega_proveniencia_e_validacao(self) -> None:
        dataset = to_dataset(run())
        self.assertEqual(dataset["provenance"]["source_name"], "IBGE, API de Localidades")
        self.assertEqual(len(dataset["provenance"]["source_urls"]), 2)
        self.assertTrue(dataset["validation"]["ok"])
        self.assertEqual(len(dataset["territorial_units"]), 6)

    def test_sql_idempotente_draft_e_com_escape_de_apostrofo(self) -> None:
        sql = to_sql(run())
        self.assertIn("Alta Floresta D''Oeste", sql)
        self.assertIn("ON CONFLICT (id) DO NOTHING", sql)
        self.assertIn("'draft'", sql)
        self.assertNotIn("'approved'", sql)
        # União não ganha identificador externo inventado.
        self.assertEqual(sql.count("external_identifiers"), 5)


if __name__ == "__main__":
    unittest.main()
