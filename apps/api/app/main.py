"""API do Veritas Brasil, saúde e interface pública de fontes.

Rotas somente leitura, GET /health e o catálogo público de fontes da
issue #12 em /fontes, sem dependência de banco e sem rota de escrita.
Documentação interativa e OpenAPI desabilitados de propósito, a API
pública formal não é prometida nesta etapa, conforme a ADR 0008.
"""

from fastapi import FastAPI

from app.config import Settings, load_settings
from app.fontes import register_fontes_routes


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or load_settings()
    app = FastAPI(
        title=resolved.service_name,
        version=resolved.version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "service": resolved.service_name,
            "version": resolved.version,
        }

    register_fontes_routes(app)

    return app


app = create_app()
