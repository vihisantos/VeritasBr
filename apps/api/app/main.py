"""Esqueleto da API do Veritas Brasil.

Única rota, GET /health, sem dependência de banco e sem rota de escrita.
Documentação interativa e OpenAPI desabilitados de propósito, a API
pública formal não é prometida nesta etapa, conforme a ADR 0008.
"""

from fastapi import FastAPI

from app.config import Settings, load_settings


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

    return app


app = create_app()
