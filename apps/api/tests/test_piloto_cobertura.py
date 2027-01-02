"""Testes do indicador de cobertura do piloto territorial, issue #15."""

import pytest

from app.piloto.cobertura import (
    RECORTE_PILOTO,
    StatusCobertura,
    calcular_cobertura,
    resumir_piloto,
)

ESPERADO = RECORTE_PILOTO.codigos_esperados


def test_recorte_piloto_eh_a_regiao_imediata_de_piracicaba():
    assert RECORTE_PILOTO.regiao_imediata_codigo == "350040"
    assert RECORTE_PILOTO.regiao_imediata_nome == "Piracicaba"
    assert RECORTE_PILOTO.regiao_intermediaria_codigo == "3510"
    assert len(RECORTE_PILOTO.municipios) == 11
    codigos = [m.codigo_ibge for m in RECORTE_PILOTO.municipios]
    assert len(set(codigos)) == 11
    assert all(len(c) == 7 and c.isdigit() for c in codigos)
    assert codigos == sorted(codigos)
    piracicaba = [m for m in RECORTE_PILOTO.municipios if m.nome == "Piracicaba"]
    assert piracicaba[0].codigo_ibge == "3538709"
    assert RECORTE_PILOTO.fonte_url.startswith("https://servicodados.ibge.gov.br/")
    assert RECORTE_PILOTO.conferido_em == "2027-01-01"


def test_cobertura_completa_exige_correspondencia_exata():
    indicador = calcular_cobertura("cadastro de entes", ESPERADO, list(ESPERADO))
    assert indicador.status is StatusCobertura.COMPLETE
    assert indicador.esperado == 11
    assert indicador.observado_unico == 11
    assert indicador.razao == 1.0
    assert indicador.percentual == 100.0
    assert indicador.faltantes == ()
    assert indicador.duplicados == ()
    assert indicador.inesperados == ()
    assert "completa" in indicador.divulgacao


def test_cobertura_parcial_nomeia_os_faltantes():
    observado = [c for c in ESPERADO if c not in {"3538709", "3510401"}]
    indicador = calcular_cobertura("páginas públicas", ESPERADO, observado)
    assert indicador.status is StatusCobertura.PARTIAL
    assert indicador.observado_unico == 9
    assert indicador.razao == pytest.approx(9 / 11)
    assert indicador.faltantes == ("3510401", "3538709")
    assert "parcial" in indicador.divulgacao
    assert "3510401" in indicador.divulgacao
    assert "3538709" in indicador.divulgacao


def test_observado_vazio_eh_parcial_zero_com_todos_faltantes():
    indicador = calcular_cobertura("ingestão", ESPERADO, [])
    assert indicador.status is StatusCobertura.PARTIAL
    assert indicador.razao == 0.0
    assert indicador.faltantes == tuple(sorted(ESPERADO))


def test_sem_observacao_eh_desconhecida_nunca_zero():
    indicador = calcular_cobertura("fontes", ESPERADO, None)
    assert indicador.status is StatusCobertura.UNKNOWN
    assert indicador.razao is None
    assert indicador.percentual is None
    assert indicador.observado_unico is None
    assert "desconhecida" in indicador.divulgacao


def test_sem_denominador_eh_desconhecida_nunca_estimada():
    indicador = calcular_cobertura("fontes", None, list(ESPERADO))
    assert indicador.status is StatusCobertura.UNKNOWN
    assert indicador.esperado is None
    assert indicador.razao is None
    assert indicador.percentual is None


def test_duplicado_nao_mascara_ausencia():
    observado = [c for c in ESPERADO if c != "3538709"] + ["3510401"]
    indicador = calcular_cobertura("cadastro de entes", ESPERADO, observado)
    assert indicador.status is StatusCobertura.PARTIAL
    assert indicador.observado_unico == 10
    assert indicador.razao == pytest.approx(10 / 11)
    assert indicador.faltantes == ("3538709",)
    assert indicador.duplicados == ("3510401",)


def test_duplicado_sozinho_impede_declarar_completa():
    indicador = calcular_cobertura(
        "cadastro de entes", ESPERADO, [*ESPERADO, "3538709"]
    )
    assert indicador.status is StatusCobertura.PARTIAL
    assert indicador.razao == 1.0
    assert indicador.duplicados == ("3538709",)
    assert "duplicados nomeados: 3538709" in indicador.divulgacao


def test_registro_fora_do_recorte_eh_inesperado_nomeado():
    indicador = calcular_cobertura(
        "cadastro de entes", ESPERADO, [*ESPERADO, "3550308"]
    )
    assert indicador.status is StatusCobertura.PARTIAL
    assert indicador.inesperados == ("3550308",)
    assert indicador.observado_unico == 11


@pytest.mark.parametrize(
    ("esperado", "observado"),
    [
        ([], []),
        (["3538709", "3538709"], ["3538709"]),
        ([""], []),
        (["   "], []),
        (ESPERADO, [""]),
        (ESPERADO, [3538709]),
        (ESPERADO, [None]),
    ],
)
def test_entrada_invalida_eh_recusada(esperado, observado):
    with pytest.raises((TypeError, ValueError)):
        calcular_cobertura("cadastro de entes", esperado, observado)


@pytest.mark.parametrize(
    ("esperado", "observado"),
    [
        # Observado inválido com denominador desconhecido.
        (None, [""]),
        (None, ["   "]),
        (None, "abc"),
        (None, [123]),
        (None, [None]),
        # Denominador inválido sem observação.
        ([], None),
        (["3538709", "3538709"], None),
        ([""], None),
        ("3538709", None),
        ([3538709], None),
    ],
)
def test_entrada_invalida_eh_recusada_tambem_no_unknown(esperado, observado):
    with pytest.raises((TypeError, ValueError)):
        calcular_cobertura("cadastro de entes", esperado, observado)


def test_unknown_com_lado_presente_valido_continua_desconhecido():
    sem_denominador = calcular_cobertura("fontes", None, [])
    assert sem_denominador.status is StatusCobertura.UNKNOWN
    assert sem_denominador.esperado is None
    assert sem_denominador.razao is None
    sem_nada = calcular_cobertura("fontes", None, None)
    assert sem_nada.status is StatusCobertura.UNKNOWN
    assert sem_nada.razao is None


def test_tipo_vazio_e_texto_como_conjunto_sao_recusados():
    with pytest.raises(ValueError):
        calcular_cobertura("  ", ESPERADO, list(ESPERADO))
    with pytest.raises(TypeError):
        calcular_cobertura("cadastro de entes", "3538709", list(ESPERADO))


def test_complementar_falho_nao_derruba_o_principal():
    principal = calcular_cobertura("cadastro de entes", ESPERADO, list(ESPERADO))
    complementar = calcular_cobertura("páginas públicas", ESPERADO, None)
    resumo = resumir_piloto([principal], [complementar])
    assert resumo.status_principal is StatusCobertura.COMPLETE
    assert resumo.status_geral is StatusCobertura.UNKNOWN
    assert "cadastro de entes completa" in resumo.divulgacao
    assert "páginas públicas desconhecida" in resumo.divulgacao


def test_resumo_completo_exige_principal_e_complementar():
    principal = calcular_cobertura("cadastro de entes", ESPERADO, list(ESPERADO))
    complementar = calcular_cobertura("fontes", ESPERADO, list(ESPERADO))
    resumo = resumir_piloto([principal], [complementar])
    assert resumo.status_principal is StatusCobertura.COMPLETE
    assert resumo.status_geral is StatusCobertura.COMPLETE


def test_resumo_sem_principal_e_tipo_repetido_sao_recusados():
    indicador = calcular_cobertura("fontes", ESPERADO, list(ESPERADO))
    with pytest.raises(ValueError):
        resumir_piloto([], [indicador])
    with pytest.raises(ValueError):
        resumir_piloto([indicador], [indicador])
