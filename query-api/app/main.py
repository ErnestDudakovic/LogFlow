from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, Query, status
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import settings
from .db import Database

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("logflow.query")

db = Database()
STATIC_DIR = Path(__file__).parent / "static"


class AlertRuleIn(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    service: str | None = None
    level: str
    threshold: int = Field(ge=1)


async def wait_ready(name: str, attempts: int = 30, delay: float = 2.0) -> None:
    for attempt in range(1, attempts + 1):
        try:
            await db.connect()
            return
        except Exception as exc:
            logger.warning("Čekam %s (%d/%d): %s", name, attempt, attempts, exc)
            await asyncio.sleep(delay)
    raise RuntimeError(f"{name} nije dostupan nakon {attempts} pokušaja")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    await wait_ready("PostgreSQL")
    logger.info("Query API spreman")
    yield
    await db.close()


app = FastAPI(title="LogFlow Query API", version="0.1.0", lifespan=lifespan)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/logs")
async def get_logs(
    service: str | None = None,
    level: str | None = None,
    text: str | None = None,
    since: datetime | None = None,
    until: datetime | None = None,
    limit: int = Query(default=settings.default_limit, ge=1),
    offset: int = Query(default=0, ge=0),
) -> list[dict[str, Any]]:
    limit = min(limit, settings.max_limit)
    return await db.query_logs(service, level, text, since, until, limit, offset)


@app.get("/api/trends")
async def get_trends(
    service: str | None = None,
    since: datetime | None = None,
) -> list[dict[str, Any]]:
    return await db.query_trends(service, since)


@app.get("/api/services")
async def get_services() -> list[str]:
    return await db.list_services()


@app.get("/api/alerts")
async def get_alerts(limit: int = Query(default=50, ge=1, le=500)) -> list[dict[str, Any]]:
    return await db.query_alerts(limit)


@app.get("/api/alert-rules")
async def get_alert_rules() -> list[dict[str, Any]]:
    return await db.list_alert_rules()


@app.post("/api/alert-rules", status_code=status.HTTP_201_CREATED)
async def create_alert_rule(rule: AlertRuleIn) -> dict[str, Any]:
    service = rule.service.strip().lower() if rule.service else None
    return await db.create_alert_rule(rule.name, service, rule.level.upper(), rule.threshold)


app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="dashboard")
