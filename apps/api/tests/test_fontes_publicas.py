"""Testes da interface pública de fontes, issue #12, corte parcial.

Contra o catálogo real de ``app.catalog``, sem dado duplicado à mão
além dos slugs e status que o corte promete expor como estão.
"""

from fastapi.testclient import TestClient

from app.catalog import CATALOG
from app.main import create_app

client = TestClient(create_app())


def _by_slug(sources: list[dict]) -> dict[str, dict]:
    return {source["slug"]: source for source in sources}


def test_lista_serve_o_catalogo_real_com_status_real() -> None:
    response = client.get("/fontes")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == len(CATALOG) == 14
    sources = _by_slug(payload["sources"])
    assert set(sources) == {entry.slug for entry in CATALOG}
    for entry in CATALOG:
        assert sources[entry.slug]["status"] == entry.status
        assert sources[entry.slug]["name"] == entry.name
    approved = [
        slug
        for slug, source in sources.items()
        if source["status"] == "approved_initial_ingestion"
    ]
    assert approved == ["ibge-localidades"]
    assert sources["ibge-localidades"]["public_label_available"] is True
    assert sources["tse-dados-abertos-2026"]["status"] == (
        "inventoried_not_approved"
    )
    assert sources["tse-dados-abertos-2026"]["public_label_available"] is False


def test_detalhe_aprovado_com_cobertura_parcial_nomeada() -> None:
    response = client.get("/fontes/ibge-localidades")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "approved_initial_ingestion"
    assert payload["official_url"] == (
        "https://servicodados.ibge.gov.br/api/docs/localidades"
    )
    coverage = payload["coverage"]
    assert coverage["status"] == "partial"
    assert coverage["expected_records"] == 5571
    assert coverage["observed_records"] == 5570
    assert "Brasília" in coverage["missing_description"]
    public_label = payload["public_label"]
    assert public_label["available"] is True
    label = public_label["label"]
    assert label["catalog_slug"] == "ibge-localidades"
    assert label["status"] == "approved_initial_ingestion"
    assert "Cobertura parcial" in label["coverage_text"]
    assert "Brasília" in label["coverage_text"]
    # Catálogo sozinho não fabrica rótulo de dado publicado, sem
    # proveniência com coleta registrada ele segue indisponível.
    assert public_label["published_data_label_available"] is False
    assert public_label["published_data_label_reason"] == (
        "requires_provenance_record_with_registered_collection"
    )


def test_detalhe_tse_nao_aprovado_sem_rotulo() -> None:
    for slug in ("tse-dados-abertos-2026", "tse-candidatos-2026"):
        response = client.get(f"/fontes/{slug}")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "inventoried_not_approved"
        public_label = payload["public_label"]
        assert public_label["available"] is False
        assert public_label["label"] is None
        assert public_label["status"] == "inventoried_not_approved"
        assert public_label["reason"] == (
            "source_not_approved_for_publication"
        )
        assert public_label["published_data_label_available"] is False


def test_rotulo_so_para_aprovada_e_recusa_explicita_para_tse() -> None:
    approved = client.get("/fontes/ibge-localidades/rotulo")
    assert approved.status_code == 200
    assert approved.json()["public_label"]["available"] is True

    refused = client.get("/fontes/tse-candidatos-2026/rotulo")
    assert refused.status_code == 403
    payload = refused.json()
    assert payload["error"]["code"] == "public_label_refused"
    assert payload["error"]["slug"] == "tse-candidatos-2026"
    assert payload["error"]["status"] == "inventoried_not_approved"
    assert payload["public_label"]["label"] is None


def test_slug_inexistente_retorna_404_estruturado() -> None:
    for path in ("/fontes/nao-existe", "/fontes/nao-existe/rotulo"):
        response = client.get(path)
        assert response.status_code == 404
        assert response.json() == {
            "error": {
                "code": "source_not_found",
                "message": "Fonte fora do catálogo: nao-existe",
                "slug": "nao-existe",
            }
        }


def test_ausencia_nomeada_nao_e_estimada_nem_preenchida() -> None:
    response = client.get("/fontes/ibge-malhas")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "pending_evaluation"
    assert payload["official_url"] is None
    assert payload["url_absence_reason"] == "not_confirmed_in_inventory"
    assert payload["license_summary"] is None
    assert payload["coverage"]["status"] == "unknown"
    assert payload["coverage"]["expected_records"] is None
    assert payload["coverage"]["observed_records"] is None
    assert payload["public_label"]["available"] is False


def test_interface_publica_nao_aceita_escrita() -> None:
    for path in (
        "/fontes",
        "/fontes/ibge-localidades",
        "/fontes/ibge-localidades/rotulo",
    ):
        assert client.post(path).status_code == 405
        assert client.put(path).status_code == 405
        assert client.delete(path).status_code == 405
