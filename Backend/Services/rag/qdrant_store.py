"""Shared Qdrant connection used by upsert.py and retreive.py.

With QDRANT_URL empty, Qdrant runs embedded and stores data in Backend/DB/qdrant
(no separate server needed). Set QDRANT_URL (and QDRANT_API_KEY) to use a Qdrant
server or Qdrant Cloud instead.
"""
import logging
import threading

from qdrant_client import QdrantClient, models

from config import settings

log = logging.getLogger("schemesetu.qdrant")

_client: QdrantClient | None = None
# embedded Qdrant is not safe for concurrent writers; serialise access from this process
lock = threading.RLock()


def is_local() -> bool:
    return not settings.QDRANT_URL


def get_client() -> QdrantClient:
    global _client
    if _client is None:
        with lock:
            if _client is None:
                if is_local():
                    settings.QDRANT_PATH.mkdir(parents=True, exist_ok=True)
                    _client = QdrantClient(path=str(settings.QDRANT_PATH))
                else:
                    _client = QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY or None)
    return _client


def ensure_collection(dimension: int) -> None:
    client = get_client()
    name = settings.QDRANT_COLLECTION
    with lock:
        if client.collection_exists(name):
            current = client.get_collection(name).config.params.vectors
            size = getattr(current, "size", None)
            if size is not None and size != dimension:
                log.warning("Embedding size changed (%s -> %s); recreating collection %s", size, dimension, name)
                client.delete_collection(name)
            else:
                return
        client.create_collection(
            collection_name=name,
            vectors_config=models.VectorParams(size=dimension, distance=models.Distance.COSINE),
        )
        if not is_local():  # payload indexes are a no-op in embedded mode
            for field in ("state", "source_id", "kind"):
                client.create_payload_index(name, field_name=field, field_schema=models.PayloadSchemaType.KEYWORD)


def collection_count() -> int:
    client = get_client()
    with lock:
        if not client.collection_exists(settings.QDRANT_COLLECTION):
            return 0
        return client.count(settings.QDRANT_COLLECTION, exact=True).count


def close() -> None:
    global _client
    with lock:
        if _client is not None:
            _client.close()
            _client = None
