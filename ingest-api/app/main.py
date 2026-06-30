"""LogFlow Ingest API — ulazni sloj sustava.

Faza 1 (Dan 1): servis prima log događaje, validira ih i zasad ih
samo zapisuje u konzolu te broji koliko ih je stiglo po servisu.

U Fazi 2 (Dan 2) umjesto zapisa u konzolu, događaj će se gurati u
Redis stream (XADD). Mjesto na kojem to dolazi je jasno označeno.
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

# Privremeno "skladište" u memoriji.
# U 2. fazi ga zamjenjuje Redis stream — ovo služi samo da Dan 1 radi.
_received_per_service: Counter[str] = Counter()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Kod prije `yield` izvodi se kod pokretanja, a poslije kod gašenja.
    Ovdje ćemo kasnije otvarati/zatvarati konekciju na Redis."""
    logger.info("Ingest API se pokreće (%s)", settings.app_name)
    yield
    logger.info("Ingest API se gasi")


app = FastAPI(title="LogFlow Ingest API", version="0.1.0", lifespan=lifespan)


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check — load balancer će ga koristiti u 7. fazi."""
    return {"status": "ok"}


@app.post(
    "/ingest",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=IngestResponse,
)
async def ingest(event: LogEvent) -> IngestResponse:
    """Prima jedan log događaj.

    FastAPI je već validirao tijelo zahtjeva u `LogEvent` prije ulaska ovdje.
    Vraćamo 202 (Accepted) jer ćemo obradu kasnije raditi asinkrono preko reda.
    """
    _received_per_service[event.service] += 1
    logger.info(
        "primljen log service=%s host=%s level=%s msg=%s",
        event.service,
        event.host,
        event.level.value,
        event.message,
    )

    # >>> FAZA 2: ovdje ide objava u Redis stream (XADD) umjesto logiranja. <<<

    return IngestResponse(received=1)


@app.get("/stats")
async def stats() -> dict[str, int]:
    """Koliko je logova stiglo po pojedinom servisu (samo za provjeru u Fazi 1)."""
    return dict(_received_per_service)
