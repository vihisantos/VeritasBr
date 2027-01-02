"""Testes da medição do numerador do piloto territorial, issue #15."""

import copy
from dataclasses import replace

import pytest

from app.catalog import CATALOG
from app.piloto.cobertura import RECORTE_PILOTO, StatusCobertura
from app.piloto.numerador import (
    medir_cadastro,
    medir_fontes,
    medir_ingestao,
    medir_piloto,
)

HASH = "a" * 64


def _artefato(codigos=None, **extra):
    codigos = (
        [m.codigo_ibge for m in RECORTE_PILOTO.municipios]
        if codigos is None
        else codigos
    )
    nome = {m.codigo_ibge: m.nome for m in RECORTE_PILOTO.municipios}
    unidades = [
        {
            "id": "uniao",
            "type_code": "union",
            "official_name": "União",
            "short_name": None,
            "ibge_code": None,
            "parent_id": None,
        },
        {
            "id": "uf-35",
            "type_code": "state",
            "official_name": "São Paulo",
            "short_name": "SP",
            "ibge_code": "35",
            "parent_id": "uniao",
        },
    ]
    for indice, codigo in enumerate(codigos):
        unidades.append(
            {
                "id": f"municipio-{codigo}-{indice}",
                "type_code": "municipality",
                "official_name": nome.get(codigo, "Fora do recorte"),
                "short_name": None,
                "ibge_code": codigo,
                "parent_id": "uf-35",
            }
        )
    artefato = {
        "provenance": {
            "source_name": "IBGE, API de Localidades",
            "source_urls": [
                "https://servicodados.ibge.gov.br/api/v1/localidades/estados",
                "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
            ],
            "collected_at": "2027-01-02T04:00:00+00:00",
            "content_sha256": {
                "https://servicodados.ibge.gov.br/api/v1/localidades/estados": HASH,
                "https://servicodados.ibge.gov.br/api/v1/localidades/municipios": HASH,
            },
            "coverage_note": "base vigente na data da coleta",
        },
        "validation": {
            "ok": True,
            "source_counts": {"estados_endpoint": 27, "municipios_endpoint": 5571},
            "loaded_counts": {"municipality": 5570},
            "excluded": [
                {"ibge_code": "5300108", "name": "Brasília", "reason": "DF"}
            ],
            "errors": [],
        },
        "territorial_units": unidades,
    }
    artefato.update(extra)
    return artefato


def _resumo_sucesso(**extra):
    resumo = {
        "status": "succeeded",
        "stage": "load_plan",
        "source_slug": "ibge-localidades",
        "collected_at": "2027-01-02T04:00:00+00:00",
        "loadable": True,
        "publishable": False,
        "artifacts": [
            {
                "url": "https://servicodados.ibge.gov.br/api/v1/localidades/estados",
                "sha256": HASH,
            },
            {
                "url": "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
                "sha256": HASH,
            },
        ],
        "quality_report": {"ok": True, "errors": []},
        "alert": None,
        "errors": [],
    }
    resumo.update(extra)
    return resumo


def test_cadastro_completo_mede_onze_de_onze_do_recorte():
    medicao = medir_cadastro(_artefato())
    assert medicao.indicador.status is StatusCobertura.COMPLETE
    assert medicao.indicador.esperado == 11
    assert medicao.indicador.observado_unico == 11
    assert medicao.indicador.razao == 1.0
    assert medicao.presentes == tuple(sorted(RECORTE_PILOTO.codigos_esperados))
    assert medicao.defeitos == ()
    assert medicao.desconhecido_motivo is None
    assert any("Brasília (5300108)" in e for e in medicao.evidencias)


def test_cadastro_sem_artefato_eh_unknown_sem_numero():
    medicao = medir_cadastro(None)
    assert medicao.indicador.status is StatusCobertura.UNKNOWN
    assert medicao.indicador.esperado == 11
    assert medicao.indicador.observado_unico is None
    assert medicao.indicador.razao is None
    assert medicao.indicador.percentual is None
    assert "não estimado" in medicao.desconhecido_motivo


def test_cadastro_parcial_nomeia_faltante_e_fora_do_recorte_nao_eh_defeito():
    codigos = [c for c in RECORTE_PILOTO.codigos_esperados if c != "3538709"]
    codigos.append("3550308")  # município nacional fora do recorte
    medicao = medir_cadastro(_artefato(codigos))
    assert medicao.indicador.status is StatusCobertura.PARTIAL
    assert medicao.indicador.observado_unico == 10
    assert medicao.indicador.faltantes == ("3538709",)
    assert medicao.indicador.inesperados == ()


def test_cadastro_duplicado_nao_mascara_eh_parcial_nomeado():
    codigos = list(RECORTE_PILOTO.codigos_esperados) + ["3538709"]
    medicao = medir_cadastro(_artefato(codigos))
    assert medicao.indicador.status is StatusCobertura.PARTIAL
    assert medicao.indicador.observado_unico == 11
    assert medicao.indicador.duplicados == ("3538709",)


def test_cadastro_nome_ou_pai_divergente_nao_conta_como_presente():
    artefato = _artefato()
    for unidade in artefato["territorial_units"]:
        if unidade["ibge_code"] == "3538709":
            unidade["official_name"] = "Nome divergente"
        if unidade["ibge_code"] == "3510401":
            unidade["parent_id"] = "uniao"
    medicao = medir_cadastro(artefato)
    assert medicao.indicador.status is StatusCobertura.PARTIAL
    assert medicao.indicador.observado_unico == 9
    assert medicao.indicador.faltantes == ("3510401", "3538709")
    assert len(medicao.defeitos) == 2
    assert any("3538709" in d for d in medicao.defeitos)
    assert any("3510401" in d for d in medicao.defeitos)


@pytest.mark.parametrize(
    "mutacao",
    [
        lambda a: a.pop("provenance"),
        lambda a: a["provenance"].update(source_name="Fonte inventada"),
        lambda a: a["provenance"].update(content_sha256={}),
        lambda a: a["validation"].update(ok=False),
        lambda a: a["validation"].update(errors=["falha nomeada"]),
        lambda a: a.update(territorial_units=[]),
        lambda a: a.update(catalog={"slug": "tse-resultados-2026"}),
    ],
)
def test_cadastro_artefato_invalido_eh_recusado_sem_numero(mutacao):
    artefato = _artefato()
    mutacao(artefato)
    with pytest.raises(ValueError, match="medição do numerador recusada"):
        medir_cadastro(artefato)


def test_cadastro_aceita_chaves_extras_do_pipeline():
    artefato = _artefato(
        catalog={"slug": "ibge-localidades", "status": "approved_initial_ingestion"},
        quality_report={"ok": True},
    )
    assert medir_cadastro(artefato).indicador.status is StatusCobertura.COMPLETE


def test_fontes_reais_uma_aprovada_de_treze_aplicaveis_parcial_nomeado():
    medicao = medir_fontes()
    assert medicao.indicador.status is StatusCobertura.PARTIAL
    assert medicao.indicador.esperado == 13
    assert medicao.indicador.observado_unico == 1
    assert medicao.aprovadas == ("ibge-localidades",)
    assert "tse-dados-abertos-2026" not in medicao.aplicaveis
    assert len(medicao.nao_aprovadas) == 12
    assert any(
        item.startswith("tse-resultados-2026 (inventoried_not_approved)")
        for item in medicao.nao_aprovadas
    )
    assert any(
        item.startswith("ibge-malhas (pending_evaluation)")
        for item in medicao.nao_aprovadas
    )
    assert not any(
        slug.startswith("tse-") for slug in medicao.aprovadas
    )


def test_fontes_catalogo_vazio_eh_unknown_sem_numero():
    medicao = medir_fontes(())
    assert medicao.indicador.status is StatusCobertura.UNKNOWN
    assert medicao.indicador.razao is None
    assert medicao.indicador.percentual is None
    assert medicao.desconhecido_motivo


def test_fontes_catalogo_invalido_eh_recusado():
    duplicado = CATALOG + (replace(CATALOG[0]),)
    with pytest.raises(ValueError, match="slug duplicado"):
        medir_fontes(duplicado)


def test_ingestao_sem_execucao_eh_unknown_nomeado():
    medicao = medir_ingestao(None)
    assert medicao.estado == "sem_execucao_registrada"
    assert medicao.indicador.status is StatusCobertura.UNKNOWN
    assert medicao.indicador.razao is None
    assert medicao.indicador.percentual is None
    assert "cadência" in medicao.desconhecido_motivo


def test_ingestao_coleta_integra_eh_evidencia_mas_indicador_segue_unknown():
    medicao = medir_ingestao(_resumo_sucesso())
    assert medicao.estado == "coleta_integra_registrada"
    assert medicao.indicador.status is StatusCobertura.UNKNOWN
    assert medicao.indicador.percentual is None
    assert any("sha256" in e for e in medicao.evidencias)
    assert any("draft" in e for e in medicao.evidencias)
    assert "Sem calendário fixo" in medicao.desconhecido_motivo


def test_ingestao_falha_registrada_nao_vira_zero():
    resumo = _resumo_sucesso(
        status="failed",
        stage="collection",
        loadable=False,
        artifacts=[],
        quality_report={},
        errors=["coleta falhou na URL oficial"],
    )
    medicao = medir_ingestao(resumo)
    assert medicao.estado == "execucao_com_falha_registrada"
    assert medicao.indicador.status is StatusCobertura.UNKNOWN
    assert medicao.indicador.observado_unico is None
    assert any("coleta falhou" in e for e in medicao.evidencias)


@pytest.mark.parametrize(
    "resumo",
    [
        _resumo_sucesso(source_slug="tse-resultados-2026"),
        _resumo_sucesso(artifacts=[]),
        _resumo_sucesso(
            artifacts=[{"url": "https://example.invalid", "sha256": "curto"}]
        ),
        _resumo_sucesso(quality_report={"ok": False}),
        _resumo_sucesso(loadable=False),
        _resumo_sucesso(errors=["erro escondido"]),
    ],
)
def test_ingestao_sucesso_sem_evidencia_ou_sem_aprovacao_eh_recusada(resumo):
    with pytest.raises(ValueError, match="medição do numerador recusada"):
        medir_ingestao(resumo)


def test_piloto_resumo_parcial_pelas_fontes_mesmo_com_cadastro_completo():
    medicao = medir_piloto(_artefato(), _resumo_sucesso())
    assert medicao.cadastro.indicador.status is StatusCobertura.COMPLETE
    assert medicao.fontes.indicador.status is StatusCobertura.PARTIAL
    assert medicao.ingestao.indicador.status is StatusCobertura.UNKNOWN
    assert medicao.resumo.status_principal is StatusCobertura.PARTIAL
    assert medicao.resumo.status_geral is StatusCobertura.PARTIAL


def test_piloto_sem_artefatos_nao_inventa_numero():
    medicao = medir_piloto()
    assert medicao.cadastro.indicador.status is StatusCobertura.UNKNOWN
    assert medicao.cadastro.indicador.percentual is None
    assert medicao.ingestao.indicador.status is StatusCobertura.UNKNOWN
    assert medicao.fontes.indicador.observado_unico == 1
    assert medicao.resumo.status_principal is StatusCobertura.PARTIAL


def test_medicao_nao_altera_artefato_recebido():
    artefato = _artefato()
    copia = copy.deepcopy(artefato)
    medir_cadastro(artefato)
    assert artefato == copia
