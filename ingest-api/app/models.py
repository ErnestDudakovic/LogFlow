"""Pydantic modeli koji opisuju oblik podataka koje sustav prima.

Ovdje se vidi gradivo RS2 (napredniji Python koncepti):
type hints, Enum, Pydantic validacija i validatori polja.
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class LogLevel(str, Enum):
    """Dozvoljene razine loga. Nasljeđivanje od `str` omogućuje
    da se vrijednost ponaša i kao obični string (npr. kod serijalizacije)."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogEvent(BaseModel):
    """Jedan log događaj koji neki servis šalje u LogFlow.

    Pydantic automatski validira tipove i pretvara JSON u ovaj objekt.
    Ako podaci ne odgovaraju, FastAPI sam vraća HTTP 422 s opisom greške.
    """

    # Ako klijent ne pošalje vrijeme, postavljamo trenutno (UTC).
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    service: str = Field(min_length=1, max_length=128, description="Naziv servisa izvora")
    host: str = Field(min_length=1, max_length=128, description="Računalo / izvor")
    level: LogLevel
    message: str = Field(min_length=1, max_length=10_000)
    meta: dict[str, Any] = Field(default_factory=dict, description="Dodatni proizvoljni podaci")

    @field_validator("service", "host")
    @classmethod
    def normalize(cls, value: str) -> str:
        """Ujednačavanje izvora: makni razmake i pretvori u mala slova."""
        return value.strip().lower()


class IngestResponse(BaseModel):
    """Odgovor koji ingest vraća nakon primitka događaja."""

    status: str = "accepted"
    received: int
