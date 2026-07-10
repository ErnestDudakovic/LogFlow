"""Evaluacija pravila za alarme nad brojačima agregacija."""
from __future__ import annotations

from typing import Any


def triggered_rules(
    rules: list[dict[str, Any]], service: str, level: str, count: int
) -> list[dict[str, Any]]:
    """Vrati pravila koja su okinuta za zadani brojač (window/service/level)."""
    result = []
    for rule in rules:
        if not rule["enabled"]:
            continue
        if rule["level"] != level:
            continue
        if rule["service"] is not None and rule["service"] != service:
            continue
        if count >= rule["threshold"]:
            result.append(rule)
    return result
