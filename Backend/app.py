"""SchemeSetu API server.

Run from the Backend folder:
    py -3.12 app.py                         (or: uvicorn app:app --reload)

Flow
    daily update   Services.scheduler  -> scrapedData() -> chunking() -> embedding() -> upsert()
    /api/service   profile (pydantic)  -> retreive(top_k=20, state filter) -> eligibility cards
    /api/chat      question            -> retreive() -> Groq LLM (streamed)
"""
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import settings
from DB.database import init_db
from routes import auth, chat, service, system
from Services.rag import ensure_seeded
from Services.rag.qdrant_store import close as close_qdrant
from Services.scheduler import start_daily_update

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("schemesetu")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    # first start (or edited seed file): index the curated catalogue before serving
    result = await run_in_threadpool(ensure_seeded)
    if result:
        log.info("Curated catalogue indexed: %s", result)
    daily_task = start_daily_update()  # dailyUpdate
    yield
    if daily_task:
        daily_task.cancel()
    close_qdrant()


app = FastAPI(
    title="SchemeSetu API",
    description="Personalised government scheme discovery through chat.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# routes
app.include_router(service.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(system.router, prefix="/api")

# serve the built frontend (Frontend/dist) from the same server when it exists
if settings.FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=settings.FRONTEND_DIST, html=True), name="frontend")


# server
if __name__ == "__main__":
    uvicorn.run("app:app", host=settings.HOST, port=settings.PORT, reload=False)
