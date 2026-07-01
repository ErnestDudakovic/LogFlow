"""LogFlow Ingest API — ulazni sloj sustava.

Servis prima log događaje preko HTTP-a, validira njihov oblik i
broji koliko ih je stiglo po pojedinom servisu.
"""
from __future__ import annotations

import logging
from collections import Counter
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, status

from .config import settings
from .models import IngestResponse, LogEvent

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("logflow.ingest")

# Brojač primljenih logova po servisu (drži se u memoriji).
_received_per_service: Counter[str] = Counter()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Kod prije `yield` izvodi se kod pokretanja, a poslije kod gašenja."""
    logger.info("Ingest API se pokreće (%s)", settings.app_name)
    yield
    logger.info("Ingest API se gasi")


app = FastAPI(title="LogFlow Ingest API", version="0.1.0", lifespan=lifespan)


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check — vraća stanje servisa."""
    return {"status": "ok"}


@app.post(
    "/ingest",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=IngestResponse,
)
async def ingest(event: LogEvent) -> IngestResponse:
    """Prima jedan log događaj.

    FastAPI je već validirao tijelo zahtjeva u `LogEvent` prije ulaska ovdje.
    Vraćamo 202 (Accepted) jer se događaj prihvaća za obradu.
    """
    _received_per_service[event.service] += 1
    logger.info(
        "primljen log service=%s host=%s level=%s msg=%s",
        event.service,
        event.host,
        event.level.value,
        event.message,
    )
    return IngestResponse(received=1)


@app.get("/stats")
async def stats() -> dict[str, int]:
    """Koliko je logova stiglo po pojedinom servisu."""
    return dict(_received_per_service)
