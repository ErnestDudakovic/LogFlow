"""Generator sintetičkih logova za testiranje opterećenja i skaliranja."""
from __future__ import annotations

import asyncio
import os
import random

import httpx

INGEST_URL = os.environ.get("INGEST_URL", "http://localhost:8000/ingest")
RATE = float(os.environ.get("RATE", "10"))

SERVICES = ["auth-service", "payment-service", "web-frontend", "search-service"]
HOSTS = ["node-1", "node-2", "node-3"]
LEVELS = ["DEBUG", "INFO", "INFO", "INFO", "WARN", "ERROR"]
MESSAGES = [
    "request handled",
    "user logged in",
    "cache miss",
    "database timeout",
    "connection refused",
    "payment declined",
]


async def main() -> None:
    delay = 1.0 / RATE if RATE > 0 else 0.1
    async with httpx.AsyncClient(timeout=5.0) as client:
        while True:
            event = {
                "service": random.choice(SERVICES),
                "host": random.choice(HOSTS),
                "level": random.choice(LEVELS),
                "message": random.choice(MESSAGES),
            }
            try:
                await client.post(INGEST_URL, json=event)
            except Exception:
                pass
            await asyncio.sleep(delay)


if __name__ == "__main__":
    asyncio.run(main())
