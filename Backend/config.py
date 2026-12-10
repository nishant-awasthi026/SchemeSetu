"""Central configuration for SchemeSetu.

Every module reads settings from here instead of calling os.getenv directly,
so all tunables live in one place and can be overridden from Backend/.env.
"""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    value = os.getenv(name, "").strip()
    return int(value) if value else default


def _load_jwt_secret(db_dir: Path) -> str:
    """Use JWT_SECRET from env, otherwise persist a generated one so tokens survive restarts."""
    from_env = os.getenv("JWT_SECRET", "").strip()
    if from_env:
        return from_env
    secret_file = db_dir / ".jwt_secret"
    if secret_file.exists():
        return secret_file.read_text(encoding="utf-8").strip()
    db_dir.mkdir(parents=True, exist_ok=True)
    secret = secrets.token_urlsafe(48)
    secret_file.write_text(secret, encoding="utf-8")
    return secret


class Settings:
    # ---------- paths ----------
    BASE_DIR: Path = BASE_DIR
    DB_DIR: Path = BASE_DIR / "DB"
    RAW_DATA_DIR: Path = DB_DIR / "raw"
    SEED_FILE: Path = DB_DIR / "seed_schemes.json"
    SQLITE_PATH: Path = DB_DIR / "schemesetu.db"
    FRONTEND_DIST: Path = BASE_DIR.parent / "Frontend" / "dist"

    # ---------- LLM (Groq) ----------
    GROQ_API_KEY: str = (os.getenv("GROQ_APIKEY") or os.getenv("GROQ_API_KEY") or "").strip()
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
    # Only sent to reasoning models (gpt-oss, qwen3): low keeps answers fast and leaves
    # the token budget for the reply itself. Set empty to use the model's own default.
    LLM_REASONING_EFFORT: str = os.getenv("LLM_REASONING_EFFORT", "low").strip().lower()
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    LLM_TIMEOUT_SECONDS: int = _int("LLM_TIMEOUT_SECONDS", 45)

    # ---------- embeddings ----------
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2").strip()

    # ---------- vector DB (Qdrant) ----------
    # Leave QDRANT_URL empty to run Qdrant embedded on disk (no server needed).
    QDRANT_URL: str = os.getenv("QDRANT_URL", "").strip()
    QDRANT_API_KEY: str = os.getenv("QDRANT_API_KEY", "").strip()
    QDRANT_PATH: Path = DB_DIR / "qdrant"
    QDRANT_COLLECTION: str = os.getenv("QDRANT_COLLECTION", "schemes").strip()

    # ---------- RAG ----------
    CHUNK_SIZE: int = _int("CHUNK_SIZE", 800)
    CHUNK_OVERLAP: int = _int("CHUNK_OVERLAP", 120)
    RETRIEVE_TOP_K: int = _int("RETRIEVE_TOP_K", 20)
    CHAT_TOP_K: int = _int("CHAT_TOP_K", 6)
    MAX_SCHEME_CARDS: int = _int("MAX_SCHEME_CARDS", 20)
    MIN_ELIGIBILITY_TO_SHOW: int = _int("MIN_ELIGIBILITY_TO_SHOW", 35)

    # ---------- scraping + daily update ----------
    ENABLE_DAILY_UPDATE: bool = _bool("ENABLE_DAILY_UPDATE", True)
    DAILY_UPDATE_TIME: str = os.getenv("DAILY_UPDATE_TIME", "02:00").strip()  # 24h local time, HH:MM
    SCRAPE_MAX_PAGES_PER_SITE: int = _int("SCRAPE_MAX_PAGES_PER_SITE", 15)
    SCRAPE_DEPTH: int = _int("SCRAPE_DEPTH", 2)
    SCRAPE_TIMEOUT_SECONDS: int = _int("SCRAPE_TIMEOUT_SECONDS", 1800)

    # ---------- auth ----------
    JWT_SECRET: str = _load_jwt_secret(DB_DIR)
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = _int("JWT_EXPIRE_MINUTES", 60 * 24 * 7)
    ADMIN_TOKEN: str = os.getenv("ADMIN_TOKEN", "").strip()

    # ---------- server ----------
    HOST: str = os.getenv("HOST", "127.0.0.1").strip()
    PORT: int = _int("PORT", 8000)
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if origin.strip()
    ]


settings = Settings()
