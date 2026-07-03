"""Ujednačavanje (normalizacija) log događaja pročitanih iz reda poruka."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

VALID_LEVELS = {"DEBUG", "INFO", "WARN", "ERROR", "CRITICAL"}


def normalize(fields: dict[str, str]) -> dict[str, Any]:
    level = (fields.get("level") or "INFO").upper()
    if level not in VALID_LEVELS:
        level = "INFO"

    raw_time = fields.get("timestamp")
    try:
        event_time = datetime.fromisoformat(raw_time) if raw_time else datetime.now(timezone.utc)
    except ValueError:
        event_time = datetime.now(timezone.utc)

    return {
        "event_time": event_time,
        "service": (fields.get("service") or "unknown").strip().lower(),
        "host": (fields.get("host") or "unknown").strip().lower(),
        "level": level,
        "message": fields.get("message", ""),
        "meta": fields.get("meta", "{}"),
    }
