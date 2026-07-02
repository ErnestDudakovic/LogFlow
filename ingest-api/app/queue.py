"""Objava log događaja u Redis stream.

`EventQueue` je tanak omotač oko Redis streama. Ingest sloj kroz njega
dodaje događaje u red poruka (`XADD`), odvojen od bilo kakve obrade.
"""
from __future__ import annotations

import json
import logging

from redis.asyncio import Redis

from .config import settings
from .models import LogEvent

logger = logging.getLogger("logflow.ingest.queue")


class EventQueue:
    def __init__(self) -> None:
        self._redis: Redis | None = None

    async def connect(self) -> None:
        """Otvara vezu na Redis i provjerava je li dostupan (ping)."""
        self._redis = Redis.from_url(settings.redis_url, decode_responses=True)
        await self._redis.ping()
        logger.info("Povezan na Redis (%s)", settings.redis_url)

    async def close(self) -> None:
        if self._redis is not None:
            await self._redis.aclose()
            self._redis = None

    async def is_alive(self) -> bool:
        """Vraća True ako je Redis trenutno dostupan."""
        if self._redis is None:
            return False
        try:
            return bool(await self._redis.ping())
        except Exception:
            return False

    async def publish(self, event: LogEvent) -> str:
        """Dodaje događaj u stream (XADD) i vraća ID poruke."""
        if self._redis is None:
            raise RuntimeError("Redis veza nije uspostavljena")
        fields = {
            "timestamp": event.timestamp.isoformat(),
            "service": event.service,
            "host": event.host,
            "level": event.level.value,
            "message": event.message,
            "meta": json.dumps(event.meta),
        }
        return await self._redis.xadd(settings.redis_stream, fields)

    async def length(self) -> int:
        """Broj poruka trenutno u streamu (0 ako Redis nije dostupan)."""
        if self._redis is None:
            return 0
        try:
            return await self._redis.xlen(settings.redis_stream)
        except Exception:
            return 0
