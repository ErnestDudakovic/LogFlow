from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogEvent(BaseModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    service: str = Field(min_length=1, max_length=128, description="Naziv servisa izvora")
    host: str = Field(min_length=1, max_length=128, description="Računalo / izvor")
    level: LogLevel
    message: str = Field(min_length=1, max_length=10_000)
    meta: dict[str, Any] = Field(default_factory=dict, description="Dodatni proizvoljni podaci")

    @field_validator("service", "host")
    @classmethod
    def normalize(cls, value: str) -> str:
        return value.strip().lower()


class IngestResponse(BaseModel):
    status: str = "accepted"
    received: int
