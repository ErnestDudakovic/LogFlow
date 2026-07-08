"""Računanje vremenskog prozora za agregacije."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def window_start(event_time: datetime, window_seconds: int) -> datetime:
    """Zaokruži vrijeme događaja na početak njegovog vremenskog prozora."""
    if event_time.tzinfo is None:
        event_time = event_time.replace(tzinfo=timezone.utc)
    seconds = int((event_time - _EPOCH).total_seconds())
    floored = seconds - (seconds % window_seconds)
    return _EPOCH + timedelta(seconds=floored)
