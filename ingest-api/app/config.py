"""Konfiguracija servisa.

Vrijednosti se mogu postaviti preko varijabli okruženja s prefiksom
LOGFLOW_ (npr. LOGFLOW_LOG_LEVEL=DEBUG) ili kroz .env datoteku.
"""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LOGFLOW_", env_file=".env", extra="ignore")

    app_name: str = "logflow-ingest"
    log_level: str = "INFO"

    # NAPOMENA: ovo dodajemo tek u 2. fazi (Redis):
    # redis_url: str = "redis://redis:6379/0"
    # redis_stream: str = "logflow:events"


settings = Settings()
