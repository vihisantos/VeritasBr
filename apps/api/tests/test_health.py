from fastapi.testclient import TestClient

from app.main import create_app

client = TestClient(create_app())


def test_health_retorna_ok_com_servico_e_versao() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "veritasbr-api",
        "version": "0.1.0",
    }


def test_rotas_da_aplicacao_sao_saude_fontes_e_entes_publicos() -> None:
    app = create_app()
    rotas = {
        route.path
        for route in app.routes
        if getattr(route, "methods", None)
    }
    assert rotas == {
        "/health",
        "/fontes",
        "/fontes/{slug}",
        "/fontes/{slug}/rotulo",
        "/entes",
        "/entes/{codigo}",
    }


def test_documentacao_e_openapi_desabilitados() -> None:
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_health_nao_aceita_escrita() -> None:
    assert client.post("/health").status_code == 405
    assert client.put("/health").status_code == 405
    assert client.delete("/health").status_code == 405
