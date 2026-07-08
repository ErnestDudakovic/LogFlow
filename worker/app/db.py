"""Pristup PostgreSQL bazi za pohranu logova i agregacija."""
from __future__ import annotations

from datetime import datetime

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

    async def upsert_aggregate(self, window: datetime, service: str, level: str) -> None:
        assert self._pool is not None
        await self._pool.execute(UPSERT_AGGREGATE_SQL, window, service, level)
