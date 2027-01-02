"""Testes da API pública de entes federativos, issue #11, corte parcial.

A fixture monta um artefato no formato real da ingestão
(``to_dataset``), em escala reduzida declarada, com a exclusão
nomeada de Brasília. Nenhum dado da fixture é apresentado como coleta
real, os hashes são de fixture e a data é fixa.
"""

import copy
import json
import os
from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.ingestion.ibge_localidades import to_dataset, transform
from app.main import create_app

STATES = [
    {"id": 35, "sigla": "SP", "nome": "São Paulo"},
    {"id": 53, "sigla": "DF", "nome": "Distrito Federal"},
]
MUNICIPALITIES = [
    {"id": 3550308, "nome": "São Paulo"},
    {"id": 3509502, "nome": "Campinas"},
    {"id": 5300108, "nome": "Brasília"},
]


def _dataset_payload() -> dict:
    result = transform(
        STATES,
        MUNICIPALITIES,
        collected_at=datetime(2027, 1, 1, tzinfo=UTC),
        states_sha256="a" * 64,
        municipalities_sha256="b" * 64,
        expected_state_count=1,
        expected_federal_district_count=1,
        min_municipality_count=2,
    )
    assert result.report.ok, result.report.errors
    return to_dataset(result)


def _client(tmp_path, monkeypatch, payload=None) -> TestClient:
    path = tmp_path / "normalizado.json"
    path.write_text(
        json.dumps(payload if payload is not None else _dataset_payload()),
        encoding="utf-8",
    )
    monkeypatch.setenv("VERITASBR_ENTES_DATASET_PATH", str(path))
    return TestClient(create_app())


def test_lista_serve_artefato_com_proveniencia_e_cobertura_parcial(
    tmp_path, monkeypatch
) -> None:
    client = _client(tmp_path, monkeypatch)
    response = client.get("/entes")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 5
    codes = [item["ibge_code"] for item in payload["items"]]
    assert codes == [None, "35", "53", "3509502", "3550308"]
    dataset = payload["dataset"]
    assert dataset["status"] == "available"
    assert dataset["provenance"]["source_name"] == "IBGE, API de Localidades"
    assert dataset["published_data_label_available"] is True
    coverage = dataset["coverage"]
    assert coverage["status"] == "partial"
    assert "2 de 3" in coverage["text"]
    assert "Brasília" in coverage["text"]
    assert coverage["excluded"][0]["ibge_code"] == "5300108"


def test_detalhe_municipio_com_pai_e_vigencia_ausente_nao_estimada(
    tmp_path, monkeypatch
) -> None:
    client = _client(tmp_path, monkeypatch)
    response = client.get("/entes/3550308")
    assert response.status_code == 200
    payload = response.json()
    assert payload["official_name"] == "São Paulo"
    assert payload["type_code"] == "municipality"
    assert payload["parent"]["ibge_code"] == "35"
    assert payload["parent"]["short_name"] == "SP"
    assert payload["valid_from"] is None
    assert payload["valid_to"] is None
    assert payload["valid_precision"] == "unknown"
    assert payload["absence_reason"] == "not_provided_by_source"


def test_detalhe_uf_e_uniao_sem_codigo_inventado(tmp_path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    uf = client.get("/entes/53").json()
    assert uf["type_code"] == "federal_district"
    assert uf["children_count"] == 0
    uniao = client.get("/entes/uniao")
    assert uniao.status_code == 200
    payload = uniao.json()
    assert payload["type_code"] == "union"
    assert payload["ibge_code"] is None
    assert payload["alias"] == "uniao"
    assert payload["children_count"] == 2


def test_filtro_por_tipo_e_uf(tmp_path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    municipios = client.get("/entes", params={"tipo": "municipality"}).json()
    assert municipios["total"] == 2
    sp = client.get("/entes", params={"uf": "sp"}).json()
    assert [item["ibge_code"] for item in sp["items"]] == [
        "35",
        "3509502",
        "3550308",
    ]
    sp_municipios = client.get(
        "/entes", params={"uf": "35", "tipo": "municipality"}
    ).json()
    assert sp_municipios["total"] == 2
    df = client.get("/entes", params={"uf": "DF"}).json()
    assert [item["ibge_code"] for item in df["items"]] == ["53"]


def test_paginacao_e_pagina_alem_do_fim(tmp_path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    page1 = client.get("/entes", params={"pagina": 1, "por_pagina": 2}).json()
    assert page1["total"] == 5
    assert page1["total_paginas"] == 3
    assert len(page1["items"]) == 2
    page3 = client.get("/entes", params={"pagina": 3, "por_pagina": 2}).json()
    assert len(page3["items"]) == 1
    beyond = client.get("/entes", params={"pagina": 9, "por_pagina": 2})
    assert beyond.status_code == 200
    assert beyond.json()["items"] == []
    assert beyond.json()["total"] == 5


def test_filtros_e_paginacao_invalidos_sao_422_estruturados(
    tmp_path, monkeypatch
) -> None:
    client = _client(tmp_path, monkeypatch)
    for params, code in [
        ({"tipo": "regiao"}, "invalid_type_filter"),
        ({"uf": "SPP"}, "invalid_uf_filter"),
        ({"pagina": 0}, "invalid_pagination"),
        ({"por_pagina": 201}, "invalid_pagination"),
    ]:
        response = client.get("/entes", params=params)
        assert response.status_code == 422, params
        assert response.json()["error"]["code"] == code
    uf_ausente = client.get("/entes", params={"uf": "RJ"})
    assert uf_ausente.status_code == 404
    assert uf_ausente.json()["error"]["code"] == "uf_not_found"


def test_codigo_invalido_inexistente_e_brasilia_excluida(
    tmp_path, monkeypatch
) -> None:
    client = _client(tmp_path, monkeypatch)
    invalido = client.get("/entes/35503")
    assert invalido.status_code == 422
    assert invalido.json()["error"]["code"] == "invalid_ibge_code"
    assert client.get("/entes/abc").status_code == 422
    inexistente = client.get("/entes/9999999")
    assert inexistente.status_code == 404
    assert inexistente.json()["error"]["code"] == "ente_not_found"
    brasilia = client.get("/entes/5300108")
    assert brasilia.status_code == 404
    error = brasilia.json()["error"]
    assert error["code"] == "ente_excluded_named"
    assert "Brasília" in error["message"]
    assert "Distrito Federal" in error["message"]


def test_sem_artefato_configurado_estado_honesto_503(monkeypatch) -> None:
    monkeypatch.delenv("VERITASBR_ENTES_DATASET_PATH", raising=False)
    client = TestClient(create_app())
    for path in ("/entes", "/entes/3550308"):
        response = client.get(path)
        assert response.status_code == 503
        payload = response.json()
        assert payload["error"]["code"] == "entes_dataset_unavailable"
        assert payload["error"]["reason"] == "not_configured"
        assert payload["dataset"]["published_data_label_available"] is False


def test_artefato_ausente_e_invalido_nao_viram_dado(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv(
        "VERITASBR_ENTES_DATASET_PATH", str(tmp_path / "nao-existe.json")
    )
    ausente = TestClient(create_app()).get("/entes")
    assert ausente.status_code == 503
    assert ausente.json()["error"]["reason"] == "not_found"

    quebrado = tmp_path / "quebrado.json"
    quebrado.write_text("{ nao e json", encoding="utf-8")
    monkeypatch.setenv("VERITASBR_ENTES_DATASET_PATH", str(quebrado))
    invalido = TestClient(create_app()).get("/entes")
    assert invalido.status_code == 503
    assert invalido.json()["error"]["reason"] == "invalid_artifact"


def test_artefato_sem_proveniencia_ou_sem_validacao_e_recusado(
    tmp_path, monkeypatch
) -> None:
    sem_proveniencia = _dataset_payload()
    del sem_proveniencia["provenance"]
    client = _client(tmp_path, monkeypatch, sem_proveniencia)
    response = client.get("/entes")
    assert response.status_code == 503
    assert response.json()["error"]["reason"] == "invalid_artifact"

    sem_validacao = _dataset_payload()
    sem_validacao["validation"]["ok"] = False
    client = _client(tmp_path, monkeypatch, sem_validacao)
    assert client.get("/entes").status_code == 503

    contagem_divergente = _dataset_payload()
    contagem_divergente["validation"]["loaded_counts"]["municipality"] = 99
    client = _client(tmp_path, monkeypatch, contagem_divergente)
    assert client.get("/entes").status_code == 503


def test_brasilia_como_municipio_no_artefato_e_recusada(
    tmp_path, monkeypatch
) -> None:
    payload = _dataset_payload()
    brasilia = dict(payload["territorial_units"][-1])
    brasilia["id"] = "fixture-brasilia"
    brasilia["ibge_code"] = "5300108"
    brasilia["official_name"] = "Brasília"
    payload["territorial_units"].append(brasilia)
    payload["validation"]["loaded_counts"]["municipality"] = 3
    client = _client(tmp_path, monkeypatch, payload)
    response = client.get("/entes")
    assert response.status_code == 503
    assert response.json()["error"]["reason"] == "invalid_artifact"


def test_escrita_recusada(tmp_path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    for method in ("post", "put", "patch", "delete"):
        assert getattr(client, method)("/entes").status_code == 405
        assert getattr(client, method)("/entes/3550308").status_code == 405


def _unit(payload: dict, ibge_code: str) -> dict:
    return next(
        unit for unit in payload["territorial_units"]
        if unit["ibge_code"] == ibge_code
    )


def _assert_refused(tmp_path, monkeypatch, payload: dict) -> None:
    """Artefato fora da forma conhecida é 503, sem rótulo de publicado."""
    client = _client(tmp_path, monkeypatch, payload)
    for path in ("/entes", "/entes/3550308", "/entes/uniao"):
        response = client.get(path)
        assert response.status_code == 503, path
        body = response.json()
        assert body["error"]["code"] == "entes_dataset_unavailable"
        assert body["error"]["reason"] == "invalid_artifact"
        assert body["dataset"]["published_data_label_available"] is False


def test_contagens_e_cobertura_obrigatorias_e_conferidas(
    tmp_path, monkeypatch
) -> None:
    mutations = []

    def mutate(name):
        def register(fn):
            mutations.append((name, fn))
            return fn
        return register

    @mutate("sem loaded_counts")
    def _(p):
        del p["validation"]["loaded_counts"]

    @mutate("loaded_counts vazio")
    def _(p):
        p["validation"]["loaded_counts"] = {}

    @mutate("loaded_counts só município")
    def _(p):
        p["validation"]["loaded_counts"] = {"municipality": 2}

    @mutate("loaded_counts booleano")
    def _(p):
        p["validation"]["loaded_counts"]["union"] = True

    @mutate("loaded_counts chave extra")
    def _(p):
        p["validation"]["loaded_counts"]["regiao"] = 0

    @mutate("sem source_counts e sem excluded")
    def _(p):
        del p["validation"]["source_counts"]
        del p["validation"]["excluded"]

    @mutate("municipios_endpoint adulterado")
    def _(p):
        p["validation"]["source_counts"]["municipios_endpoint"] = 9999

    @mutate("estados_endpoint adulterado")
    def _(p):
        p["validation"]["source_counts"]["estados_endpoint"] = 9999

    @mutate("source_counts incompleto")
    def _(p):
        del p["validation"]["source_counts"]["estados_endpoint"]

    @mutate("excluded lista de texto")
    def _(p):
        p["validation"]["excluded"] = ["Brasilia"]

    @mutate("excluded sem nome e motivo")
    def _(p):
        p["validation"]["excluded"] = [{"ibge_code": "5300108"}]

    @mutate("excluded vazio com contagem ajustada some Brasília")
    def _(p):
        p["validation"]["excluded"] = []
        p["validation"]["source_counts"]["municipios_endpoint"] = 2

    @mutate("excluded nome vazio")
    def _(p):
        p["validation"]["excluded"][0]["name"] = ""

    @mutate("excluded motivo vazio")
    def _(p):
        p["validation"]["excluded"][0]["reason"] = " "

    @mutate("excluded campo extra repassado")
    def _(p):
        p["validation"]["excluded"][0]["extra"] = "x"

    @mutate("exclusão inventada com contagem ajustada")
    def _(p):
        p["validation"]["excluded"].append(
            {"ibge_code": "3599999", "name": "Inventada", "reason": "x"}
        )
        p["validation"]["source_counts"]["municipios_endpoint"] = 4

    @mutate("errors ausente")
    def _(p):
        del p["validation"]["errors"]

    @mutate("errors registrado com ok verdadeiro")
    def _(p):
        p["validation"]["errors"] = ["erro"]

    for name, fn in mutations:
        payload = copy.deepcopy(_dataset_payload())
        fn(payload)
        try:
            _assert_refused(tmp_path, monkeypatch, payload)
        except AssertionError as exc:
            raise AssertionError(f"mutação não recusada: {name}") from exc


def test_hierarquia_e_composicao_revalidadas(tmp_path, monkeypatch) -> None:
    mutations = []

    def mutate(name):
        def register(fn):
            mutations.append((name, fn))
            return fn
        return register

    @mutate("município de SP com pai DF")
    def _(p):
        _unit(p, "3550308")["parent_id"] = _unit(p, "53")["id"]

    @mutate("segunda União com contagem ajustada")
    def _(p):
        outra = copy.deepcopy(p["territorial_units"][0])
        outra["id"] = "fixture-outra-uniao"
        outra["official_name"] = "Outra União"
        p["territorial_units"].append(outra)
        p["validation"]["loaded_counts"]["union"] = 2

    @mutate("UF inventada 99 com sigla duplicada")
    def _(p):
        inventada = copy.deepcopy(_unit(p, "35"))
        inventada.update(
            id="fixture-uf-99", ibge_code="99",
            official_name="Estado Inventado", short_name="SP",
        )
        p["territorial_units"].append(inventada)
        p["validation"]["loaded_counts"]["state"] = 2
        p["validation"]["source_counts"]["estados_endpoint"] = 3

    @mutate("sigla trocada por outra real")
    def _(p):
        _unit(p, "35")["short_name"] = "RJ"

    @mutate("sigla duplicada no DF")
    def _(p):
        _unit(p, "53")["short_name"] = "SP"

    @mutate("DF declarado como estado")
    def _(p):
        _unit(p, "53")["type_code"] = "state"
        p["validation"]["loaded_counts"]["state"] = 2
        p["validation"]["loaded_counts"]["federal_district"] = 0

    @mutate("município filho direto da União")
    def _(p):
        _unit(p, "3550308")["parent_id"] = p["territorial_units"][0]["id"]

    @mutate("estado filho de município")
    def _(p):
        _unit(p, "35")["parent_id"] = _unit(p, "3550308")["id"]

    @mutate("prefixo divergente da UF pai real")
    def _(p):
        rj = copy.deepcopy(_unit(p, "35"))
        rj.update(
            id="fixture-uf-33", ibge_code="33",
            official_name="Rio de Janeiro", short_name="RJ",
        )
        p["territorial_units"].append(rj)
        p["validation"]["loaded_counts"]["state"] = 2
        p["validation"]["source_counts"]["estados_endpoint"] = 3
        _unit(p, "3550308")["parent_id"] = rj["id"]

    @mutate("vigência inventada")
    def _(p):
        unit = _unit(p, "3550308")
        unit.update(
            valid_from="1500-01-01", valid_to="1600-01-01",
            valid_precision="day", absence_reason=None,
        )

    @mutate("precisão de vigência inventada")
    def _(p):
        _unit(p, "3550308")["valid_precision"] = "day"

    @mutate("motivo de ausência removido")
    def _(p):
        _unit(p, "3550308")["absence_reason"] = None

    @mutate("nome curto inventado em município")
    def _(p):
        _unit(p, "3550308")["short_name"] = "Capital"

    @mutate("campo extra em registro")
    def _(p):
        _unit(p, "3550308")["extra"] = "x"

    @mutate("pai ausente")
    def _(p):
        _unit(p, "3550308")["parent_id"] = "fixture-inexistente"

    @mutate("código duplicado")
    def _(p):
        _unit(p, "3509502")["ibge_code"] = "3550308"

    for name, fn in mutations:
        payload = copy.deepcopy(_dataset_payload())
        fn(payload)
        try:
            _assert_refused(tmp_path, monkeypatch, payload)
        except AssertionError as exc:
            raise AssertionError(f"mutação não recusada: {name}") from exc


def test_proveniencia_ibge_forma_conhecida_travada(
    tmp_path, monkeypatch
) -> None:
    mutations = []

    def mutate(name):
        def register(fn):
            mutations.append((name, fn))
            return fn
        return register

    @mutate("fonte qualquer")
    def _(p):
        p["provenance"]["source_name"] = "Fonte Qualquer"

    @mutate("URL não oficial")
    def _(p):
        p["provenance"]["source_urls"] = ["https://example.com/x"]

    @mutate("só uma URL oficial")
    def _(p):
        p["provenance"]["source_urls"] = p["provenance"]["source_urls"][:1]

    @mutate("URL oficial extra")
    def _(p):
        p["provenance"]["source_urls"].append(
            "https://servicodados.ibge.gov.br/api/v1/localidades/regioes"
        )

    @mutate("hash com chave não oficial")
    def _(p):
        p["provenance"]["content_sha256"] = {
            "https://example.com/x": "c" * 64
        }

    @mutate("hash de um endpoint só")
    def _(p):
        hashes = p["provenance"]["content_sha256"]
        del hashes[p["provenance"]["source_urls"][1]]

    @mutate("hash fora do formato")
    def _(p):
        url = p["provenance"]["source_urls"][0]
        p["provenance"]["content_sha256"][url] = "A" * 64

    @mutate("coleta futura")
    def _(p):
        p["provenance"]["collected_at"] = "2999-01-01T00:00:00+00:00"

    @mutate("coleta sem fuso")
    def _(p):
        p["provenance"]["collected_at"] = "2027-01-01T00:00:00"

    @mutate("coleta implausível antiga")
    def _(p):
        p["provenance"]["collected_at"] = "1999-01-01T00:00:00+00:00"

    @mutate("campo extra na proveniência")
    def _(p):
        p["provenance"]["extra"] = "x"

    @mutate("nota de cobertura alterada")
    def _(p):
        p["provenance"]["coverage_note"] = "cobertura completa"

    @mutate("município inventado com proveniência falsa do auditor")
    def _(p):
        inventada = copy.deepcopy(_unit(p, "3550308"))
        inventada.update(
            id="fixture-cidade-inventada", ibge_code="3599999",
            official_name="Cidade Inventada",
        )
        p["territorial_units"].append(inventada)
        p["validation"]["loaded_counts"]["municipality"] = 3
        p["validation"]["source_counts"]["municipios_endpoint"] = 4
        p["provenance"].update(
            source_name="Fonte Qualquer",
            source_urls=["https://example.com/x"],
            collected_at="2999-01-01T00:00:00+00:00",
            content_sha256={"https://example.com/x": "c" * 64},
        )

    @mutate("município inventado sem ajustar contagens")
    def _(p):
        inventada = copy.deepcopy(_unit(p, "3550308"))
        inventada.update(
            id="fixture-cidade-inventada", ibge_code="3599999",
            official_name="Cidade Inventada",
        )
        p["territorial_units"].append(inventada)

    for name, fn in mutations:
        payload = copy.deepcopy(_dataset_payload())
        fn(payload)
        try:
            _assert_refused(tmp_path, monkeypatch, payload)
        except AssertionError as exc:
            raise AssertionError(f"mutação não recusada: {name}") from exc


def test_menores_paginacao_tipo_e_cache_por_conteudo(
    tmp_path, monkeypatch
) -> None:
    client = _client(tmp_path, monkeypatch)
    for params in ({"pagina": "abc"}, {"por_pagina": "1.5"}):
        response = client.get("/entes", params=params)
        assert response.status_code == 422, params
        assert response.json()["error"]["code"] == "invalid_pagination"
    # Tipo aceita caixa como uf e alias já aceitavam.
    estados = client.get("/entes", params={"tipo": "State"})
    assert estados.status_code == 200
    assert estados.json()["total"] == 1
    assert estados.json()["filters"]["tipo"] == "state"
    # Troca com mesmo tamanho e mtime restaurado não serve o velho,
    # o cache é pelo conteúdo.
    path = tmp_path / "normalizado.json"
    before = path.stat()
    text = path.read_text(encoding="utf-8")
    assert "Campinas" in text
    path.write_text(text.replace("Campinas", "CampinaX"), encoding="utf-8")
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    names = [
        item["official_name"] for item in client.get("/entes").json()["items"]
    ]
    assert "CampinaX" in names
    assert "Campinas" not in names
