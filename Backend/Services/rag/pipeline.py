"""Ingestion pipeline: data sources -> chunking -> embedding -> upsert.

    from Services.rag import run_pipeline, ensure_seeded
    run_pipeline()                       # curated seed + live scraping
    run_pipeline(include_scraping=False) # curated seed only (fast)

Command line (run from the Backend folder):
    python -m Services.rag.pipeline --seed-only
    python -m Services.rag.pipeline --states "All India" "Bihar"
"""
import argparse
import logging
import threading
import time
from datetime import datetime, timezone
from typing import Iterable, Optional

from config import settings
from Services.rag.chunking import chunking
from Services.rag.embedding import embedding
from Services.rag.qdrant_store import collection_count
from Services.rag.upsert import upsert
from Services.Scraping.scrapedData import scrapedData
from Services.Scraping.seedData import seed_fingerprint, seedData

log = logging.getLogger("schemesetu.pipeline")

_run_lock = threading.Lock()
_status_lock = threading.Lock()
STATUS: dict = {"running": False, "last_started": None, "last_finished": None, "last_result": None, "last_error": None}
SEED_MARKER = settings.DB_DIR / ".seed_fingerprint"


def _set_status(**changes) -> None:
    with _status_lock:
        STATUS.update(changes)


def pipeline_status() -> dict:
    with _status_lock:
        return dict(STATUS)


def run_pipeline(
    include_seed: bool = True,
    include_scraping: bool = True,
    states: Optional[Iterable[str]] = None,
) -> dict:
    """Run the full ingestion once. Concurrent calls are rejected rather than queued."""
    if not _run_lock.acquire(blocking=False):
        raise RuntimeError("The data pipeline is already running")
    started = time.perf_counter()
    _set_status(running=True, last_started=datetime.now(timezone.utc).isoformat(), last_error=None)
    try:
        rawData: list[dict] = []
        if include_seed:
            rawData += seedData()
        scraped_pages = 0
        if include_scraping:
            scraped = scrapedData(states=states)
            scraped_pages = len(scraped)
            rawData += scraped

        chunkedData = chunking(rawData)
        embeddedData = embedding(chunkedData)
        written = upsert(embeddedData)

        if include_seed:
            SEED_MARKER.write_text(seed_fingerprint(), encoding="utf-8")

        result = {
            "documents": len(rawData),
            "scraped_pages": scraped_pages,
            "chunks": len(chunkedData),
            "points_written": written,
            "total_points": collection_count(),
            "seconds": round(time.perf_counter() - started, 1),
        }
        log.info("bhaiya apka scheme data update hogya hai — %s", result)
        _set_status(last_result=result)
        return result
    except Exception as exc:
        _set_status(last_error=f"{type(exc).__name__}: {exc}")
        raise
    finally:
        _set_status(running=False, last_finished=datetime.now(timezone.utc).isoformat())
        _run_lock.release()


def ensure_seeded() -> Optional[dict]:
    """Index the curated catalogue on first start, or again when seed_schemes.json changed."""
    current = seed_fingerprint()
    previous = SEED_MARKER.read_text(encoding="utf-8").strip() if SEED_MARKER.exists() else ""
    if current and (current != previous or collection_count() == 0):
        log.info("Indexing curated scheme catalogue...")
        return run_pipeline(include_seed=True, include_scraping=False)
    return None


def _cli() -> None:
    parser = argparse.ArgumentParser(description="Run the SchemeSetu ingestion pipeline")
    parser.add_argument("--seed-only", action="store_true", help="Index only DB/seed_schemes.json")
    parser.add_argument("--scrape-only", action="store_true", help="Index only scraped pages")
    parser.add_argument("--states", nargs="*", help='Limit scraping to these states, e.g. "All India" Bihar')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    result = run_pipeline(
        include_seed=not args.scrape_only,
        include_scraping=not args.seed_only,
        states=args.states,
    )
    print(result)


if __name__ == "__main__":
    _cli()
