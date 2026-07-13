"""Čitanje logova, agregacija i alarma te upravljanje pravilima alarma."""
from __future__ import annotations

from datetime import datetime
from typing import Any

import asyncpg

from .config import settings


class Database:
    def __init__(self) -> None:
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self._pool = await asyncpg.create_pool(settings.database_url, min_size=1, max_size=5)

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    async def query_logs(
        self,
        service: str | None,
        level: str | None,
        text: str | None,
        since: datetime | None,
        until: datetime | None,
        limit: int,
        offset: int,
    ) -> list[dict[str, Any]]:
        conditions: list[str] = []
        params: list[Any] = []

        def add(template: str, value: Any) -> None:
            params.append(value)
            conditions.append(template.format(n=len(params)))

        if service:
            add("service = ${n}", service.lower())
        if level:
            add("level = ${n}", level.upper())
        if text:
            add("message ILIKE ${n}", f"%{text}%")
        if since:
            add("event_time >= ${n}", since)
        if until:
            add("event_time <= ${n}", until)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)
        limit_pos = len(params)
        params.append(offset)
        offset_pos = len(params)

        sql = f"""
            SELECT event_time, received_at, service, host, level, message, meta
            FROM logs
            {where}
            ORDER BY event_time DESC
            LIMIT ${limit_pos} OFFSET ${offset_pos}
        """
        assert self._pool is not None
        rows = await self._pool.fetch(sql, *params)
        return [dict(row) for row in rows]

    async def query_trends(
        self,
        service: str | None,
        since: datetime | None,
    ) -> list[dict[str, Any]]:
        conditions: list[str] = []
        params: list[Any] = []

        def add(template: str, value: Any) -> None:
            params.append(value)
            conditions.append(template.format(n=len(params)))

        if service:
            add("service = ${n}", service.lower())
        if since:
            add("window_start >= ${n}", since)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"""
            SELECT window_start, service, level, count
            FROM aggregates
            {where}
            ORDER BY window_start
        """
        assert self._pool is not None
        rows = await self._pool.fetch(sql, *params)
        return [dict(row) for row in rows]

    async def list_services(self) -> list[str]:
        assert self._pool is not None
        rows = await self._pool.fetch("SELECT DISTINCT service FROM logs ORDER BY service")
        return [row["service"] for row in rows]

    async def query_alerts(self, limit: int) -> list[dict[str, Any]]:
        assert self._pool is not None
        rows = await self._pool.fetch(
            """
            SELECT e.triggered_at, e.window_start, e.service, e.level, e.count,
                   r.name AS rule_name, r.threshold
            FROM alert_events e
            JOIN alert_rules r ON r.id = e.rule_id
            ORDER BY e.triggered_at DESC
            LIMIT $1
            """,
            limit,
        )
        return [dict(row) for row in rows]

    async def list_alert_rules(self) -> list[dict[str, Any]]:
        assert self._pool is not None
        rows = await self._pool.fetch(
            "SELECT id, name, service, level, threshold, enabled FROM alert_rules ORDER BY id"
        )
        return [dict(row) for row in rows]

    async def create_alert_rule(
        self, name: str, service: str | None, level: str, threshold: int
    ) -> dict[str, Any]:
        assert self._pool is not None
        row = await self._pool.fetchrow(
            """
            INSERT INTO alert_rules (name, service, level, threshold)
            VALUES ($1, $2, $3, $4)
            RETURNING id, name, service, level, threshold, enabled
            """,
            name,
            service,
            level,
            threshold,
        )
        return dict(row)
