"""Health check and admin controls for the data pipeline."""
import threading

from fastapi import APIRouter, Header, HTTPException
from fastapi.concurrency import run_in_threadpool

from config import settings
from Services.eligibility import clear_cache
from Services.llm import llm_status
from Services.rag import collection_count, pipeline_status, run_pipeline

router = APIRouter(tags=["system"])


@router.get("/health")
async def health() -> dict:
    documents = await run_in_threadpool(collection_count)
    return {
        "status": "ok",
        "indexed_chunks": documents,
        "llm": llm_status(),
        "pipeline": pipeline_status(),
        "daily_update": {"enabled": settings.ENABLE_DAILY_UPDATE, "time": settings.DAILY_UPDATE_TIME},
    }


def _require_admin(token: str | None) -> None:
    if not settings.ADMIN_TOKEN:
        raise HTTPException(status_code=403, detail="Set ADMIN_TOKEN in Backend/.env to enable admin routes")
    if token != settings.ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid admin token")


@router.post("/admin/refresh", status_code=202)
def refresh_data(scrape: bool = True, x_admin_token: str | None = Header(default=None)) -> dict:
    """Start the scrape -> chunk -> embed -> upsert pipeline in the background."""
    _require_admin(x_admin_token)
    if pipeline_status()["running"]:
        raise HTTPException(status_code=409, detail="The pipeline is already running")

    def job() -> None:
        try:
            run_pipeline(include_seed=True, include_scraping=scrape)
            clear_cache()
        except Exception:  # status is recorded by run_pipeline
            pass

    threading.Thread(target=job, name="schemesetu-manual-refresh", daemon=True).start()
    return {"started": True, "scrape": scrape}


@router.get("/admin/status")
def refresh_status(x_admin_token: str | None = Header(default=None)) -> dict:
    _require_admin(x_admin_token)
    return pipeline_status()
