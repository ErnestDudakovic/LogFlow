"""Postavke worker servisa."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LOGFLOW_", env_file=".env", extra="ignore")

    log_level: str = "INFO"
    redis_url: str = "redis://localhost:6379/0"
    redis_stream: str = "logflow:events"
    consumer_group: str = "workers"
    consumer_name: str = ""
    database_url: str = "postgresql://logflow:logflow@localhost:5432/logflow"
    batch_size: int = 50
    block_ms: int = 5000
    window_seconds: int = 60
    reclaim_idle_ms: int = 30000
    rules_reload_seconds: int = 30


settings = Settings()
