"""Postavke query servisa."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LOGFLOW_", env_file=".env", extra="ignore")

    log_level: str = "INFO"
    database_url: str = "postgresql://logflow:logflow@localhost:5432/logflow"
    default_limit: int = 100
    max_limit: int = 1000


settings = Settings()
