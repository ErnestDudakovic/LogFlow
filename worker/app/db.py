"""Pristup PostgreSQL bazi za pohranu logova, agregacija i alarma."""
from __future__ import annotations

from datetime import datetime
from typing import Any

import asyncpg

from .config import settings

INSERT_LOG_SQL = """
    INSERT INTO logs (event_time, service, host, level, message, meta)
    VALUES ($1, $2, $3, $4, $5, $6::jsonb)
"""

UPSERT_AGGREGATE_SQL = """
    INSERT INTO aggregates (window_start, service, level, count)
    VALUES ($1, $2, $3, 1)
    ON CONFLICT (window_start, service, level)
    DO UPDATE SET count = aggregates.count + 1
    RETURNING count
"""

INSERT_ALERT_EVENT_SQL = """
    INSERT INTO alert_events (rule_id, window_start, service, level, count)
    VALUES ($1, $2, $3, $4, $5)
    ON CONFLICT (rule_id, window_start, service, level) DO NOTHING
"""


class Database:
    def __init__(self) -> None:
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self._pool = await asyncpg.create_pool(settings.database_url, min_size=1, max_size=5)

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    async def insert_log(
        self,
        event_time: datetime,
        service: str,
        host: str,
        level: str,
        message: str,
        meta: str,
    ) -> None:
        assert self._pool is not None
        await self._pool.execute(INSERT_LOG_SQL, event_time, service, host, level, message, meta)

    async def upsert_aggregate(self, window: datetime, service: str, level: str) -> int:
        assert self._pool is not None
        return await self._pool.fetchval(UPSERT_AGGREGATE_SQL, window, service, level)

    async def load_alert_rules(self) -> list[dict[str, Any]]:
        assert self._pool is not None
        rows = await self._pool.fetch(
            "SELECT id, name, service, level, threshold, enabled FROM alert_rules WHERE enabled = TRUE"
        )
        return [dict(row) for row in rows]

    async def insert_alert_event(
        self, rule_id: int, window: datetime, service: str, level: str, count: int
    ) -> None:
        assert self._pool is not None
        await self._pool.execute(INSERT_ALERT_EVENT_SQL, rule_id, window, service, level, count)
