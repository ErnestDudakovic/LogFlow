from __future__ import annotations

import asyncio
import logging
import socket
import time
from typing import Any, Awaitable, Callable

from redis.asyncio import Redis

from .aggregator import window_start
from .alerts import triggered_rules
from .config import settings
from .db import Database
from .processing import normalize

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("logflow.worker")


async def wait_ready(
    action: Callable[[], Awaitable[Any]], name: str, attempts: int = 30, delay: float = 2.0
) -> None:
    for attempt in range(1, attempts + 1):
        try:
            await action()
            return
        except Exception as exc:
            logger.warning("Čekam %s (%d/%d): %s", name, attempt, attempts, exc)
            await asyncio.sleep(delay)
    raise RuntimeError(f"{name} nije dostupan nakon {attempts} pokušaja")


async def ensure_group(redis: Redis) -> None:
    try:
        await redis.xgroup_create(
            settings.redis_stream, settings.consumer_group, id="0", mkstream=True
        )
    except Exception:
        pass


async def store_message(
    db: Database, rules: list[dict[str, Any]], fields: dict[str, str]
) -> None:
    record = normalize(fields)
    await db.insert_log(**record)

    window = window_start(record["event_time"], settings.window_seconds)
    count = await db.upsert_aggregate(window, record["service"], record["level"])

    for rule in triggered_rules(rules, record["service"], record["level"], count):
        await db.insert_alert_event(
            rule["id"], window, record["service"], record["level"], count
        )
        logger.warning(
            "ALARM '%s': %s %s = %s (prag %s)",
            rule["name"],
            record["service"],
            record["level"],
            count,
            rule["threshold"],
        )


async def process_once(
    redis: Redis, db: Database, consumer: str, rules: list[dict[str, Any]]
) -> int:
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
            await store_message(db, rules, fields)
            await redis.xack(settings.redis_stream, settings.consumer_group, message_id)
            processed += 1
    return processed


async def reclaim_pending(
    redis: Redis, db: Database, consumer: str, rules: list[dict[str, Any]]
) -> int:
    cursor = "0-0"
    reclaimed = 0
    while True:
        cursor, messages, _deleted = await redis.xautoclaim(
            settings.redis_stream,
            settings.consumer_group,
            consumer,
            settings.reclaim_idle_ms,
            start_id=cursor,
            count=settings.batch_size,
        )
        for message_id, fields in messages:
            if fields:
                await store_message(db, rules, fields)
            await redis.xack(settings.redis_stream, settings.consumer_group, message_id)
            reclaimed += 1
        if not messages or cursor == "0-0":
            break
    if reclaimed:
        logger.info("preuzeto zaostalih poruka: %d", reclaimed)
    return reclaimed


async def run() -> None:
    consumer = settings.consumer_name or socket.gethostname()
    # socket_timeout mora nadmasiti block vrijeme, inace klijent prekine vezu
    # dok XREADGROUP jos ceka nove poruke
    redis = Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_timeout=settings.block_ms / 1000 + 5,
    )
    db = Database()

    await wait_ready(redis.ping, "Redis")
    await wait_ready(db.connect, "PostgreSQL")
    await ensure_group(redis)

    rules = await db.load_alert_rules()
    last_reload = time.monotonic()
    logger.info("Worker %s spreman (%d pravila za alarme)", consumer, len(rules))

    try:
        while True:
            await process_once(redis, db, consumer, rules)
            await reclaim_pending(redis, db, consumer, rules)
            if time.monotonic() - last_reload >= settings.rules_reload_seconds:
                rules = await db.load_alert_rules()
                last_reload = time.monotonic()
    finally:
        await db.close()
        await redis.aclose()


if __name__ == "__main__":
    asyncio.run(run())
