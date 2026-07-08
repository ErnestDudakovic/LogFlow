"""LogFlow worker — čita logove iz Redis reda, sprema ih u PostgreSQL
i održava agregacije po vremenskim prozorima.

Više instanci workera dijeli posao kroz Redis consumer grupu: svaka poruka
ide samo jednom workeru, a potvrđuje se (XACK) tek nakon uspješne pohrane.
"""
from __future__ import annotations

import asyncio
import logging
import socket

from redis.asyncio import Redis

from .aggregator import window_start
from .config import settings
from .db import Database
from .processing import normalize

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("logflow.worker")


async def ensure_group(redis: Redis) -> None:
    try:
        await redis.xgroup_create(
            settings.redis_stream, settings.consumer_group, id="0", mkstream=True
        )
    except Exception:
        pass


async def process_once(redis: Redis, db: Database, consumer: str) -> int:
    response = await redis.xreadgroup(
        settings.consumer_group,
        consumer,
        {settings.redis_stream: ">"},
        count=settings.batch_size,
        block=settings.block_ms,
    )
    processed = 0
    for _stream, messages in response or []:
        for message_id, fields in messages:
            record = normalize(fields)
            await db.insert_log(**record)
            await db.upsert_aggregate(
                window_start(record["event_time"], settings.window_seconds),
                record["service"],
                record["level"],
            )
            await redis.xack(settings.redis_stream, settings.consumer_group, message_id)
            processed += 1
            logger.info(
                "pohranjen log id=%s service=%s level=%s",
                message_id,
                record["service"],
                record["level"],
            )
    return processed


async def run() -> None:
    consumer = settings.consumer_name or socket.gethostname()
    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    await redis.ping()
    db = Database()
    await db.connect()
    await ensure_group(redis)
    logger.info("Worker %s spreman", consumer)
    try:
        while True:
            await process_once(redis, db, consumer)
    finally:
        await db.close()
        await redis.aclose()


if __name__ == "__main__":
    asyncio.run(run())
