"""Configuração por variáveis de ambiente, com defaults seguros e sem segredo."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "veritasbr-api"
    version: str = "0.1.0"
    host: str = "127.0.0.1"
    port: int = 8000


def load_settings() -> Settings:
    return Settings(
        service_name=os.environ.get("VERITASBR_API_NAME", "veritasbr-api"),
        version=os.environ.get("VERITASBR_API_VERSION", "0.1.0"),
        host=os.environ.get("VERITASBR_API_HOST", "127.0.0.1"),
        port=int(os.environ.get("VERITASBR_API_PORT", "8000")),
    )
