"""Configuração por variáveis de ambiente, com defaults seguros e sem segredo."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = "veritasbr-api"
    version: str = "0.1.0"
    host: str = "127.0.0.1"
    port: int = 8000
    # Caminho do artefato normalizado de entes produzido pela ingestão.
    # Sem caminho, /entes declara o dado indisponível em vez de inventar.
    entes_dataset_path: str | None = None


def load_settings() -> Settings:
    return Settings(
        service_name=os.environ.get("VERITASBR_API_NAME", "veritasbr-api"),
        version=os.environ.get("VERITASBR_API_VERSION", "0.1.0"),
        host=os.environ.get("VERITASBR_API_HOST", "127.0.0.1"),
        port=int(os.environ.get("VERITASBR_API_PORT", "8000")),
        entes_dataset_path=os.environ.get("VERITASBR_ENTES_DATASET_PATH") or None,
    )
