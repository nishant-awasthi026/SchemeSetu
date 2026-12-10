"""Daily data refresh: scrape -> chunk -> embed -> upsert at DAILY_UPDATE_TIME.

    from Services.scheduler import start_daily_update
    task = start_daily_update()     # inside a running event loop (FastAPI lifespan)

Runs as an asyncio task; the heavy pipeline runs in a worker thread so the API stays
responsive while scraping.
"""
import asyncio
import logging
from datetime import datetime, timedelta

from config import settings
from Services.eligibility.matcher import clear_cache
from Services.rag.pipeline import run_pipeline

log = logging.getLogger("schemesetu.scheduler")


def seconds_until(hhmm: str, now: datetime | None = None) -> float:
    now = now or datetime.now()
    hour, minute = (int(part) for part in hhmm.split(":", 1))
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return (target - now).total_seconds()


async def _daily_loop() -> None:
    while True:
        wait = seconds_until(settings.DAILY_UPDATE_TIME)
        log.info("Next scheme data update in %.1f hours (at %s)", wait / 3600, settings.DAILY_UPDATE_TIME)
        await asyncio.sleep(wait)
        try:
            result = await asyncio.to_thread(run_pipeline, True, True)
            clear_cache()
            log.info("Daily update finished: %s", result)
        except RuntimeError as exc:  # already running (e.g. started manually)
            log.warning("Daily update skipped: %s", exc)
        except Exception:
            log.exception("Daily update failed")


def start_daily_update() -> asyncio.Task | None:
    if not settings.ENABLE_DAILY_UPDATE:
        log.info("Daily update disabled (ENABLE_DAILY_UPDATE=false)")
        return None
    return asyncio.create_task(_daily_loop(), name="schemesetu-daily-update")
