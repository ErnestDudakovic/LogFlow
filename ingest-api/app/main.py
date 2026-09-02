from __future__ import annotations

import logging
from collections import Counter
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException, status

from .config import settings
from .models import IngestResponse, LogEvent
from .queue import EventQueue

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("logflow.ingest")

_received_per_service: Counter[str] = Counter()
queue = EventQueue()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("Ingest API se pokreće (%s)", settings.app_name)
    try:
        await queue.connect()
    except Exception as exc:
        # Servis se diže i bez Redisa; stanje veze vidljivo je na /health.
        logger.warning("Redis trenutno nije dostupan: %s", exc)
    yield
    await queue.close()
    logger.info("Ingest API se gasi")


app = FastAPI(title="LogFlow Ingest API", version="0.1.0", lifespan=lifespan)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "redis": "ok" if await queue.is_alive() else "unavailable"}


@app.post(
    "/ingest",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=IngestResponse,
)
async def ingest(event: LogEvent) -> IngestResponse:
    try:
        message_id = await queue.publish(event)
    except Exception as exc:
        logger.error("Objava u red poruka nije uspjela: %s", exc)
        raise HTTPException(status_code=503, detail="red poruka nedostupan") from exc

    _received_per_service[event.service] += 1
    logger.info(
        "objavljen log id=%s service=%s host=%s level=%s",
        message_id,
        event.service,
        event.host,
        event.level.value,
    )
    return IngestResponse(received=1)


@app.get("/stats")
async def stats() -> dict[str, Any]:
    return {
        "received_per_service": dict(_received_per_service),
        "stream_length": await queue.length(),
    }
