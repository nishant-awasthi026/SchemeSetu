"""Embedded chunks -> Qdrant points (payload carries the state used for filtering).

    from Services.rag import upsert
    count = upsert(embeddedData)

Point ids are deterministic (source + chunk index) and every source's old points are
deleted first, so the daily update replaces pages instead of duplicating them.
"""
import uuid
from datetime import datetime, timezone

from qdrant_client import models

from config import settings
from Services.rag.qdrant_store import ensure_collection, get_client, lock

BATCH_SIZE = 256


def _point_id(source_id: str, chunk_index: int) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{source_id}#{chunk_index}"))


def upsert(embeddedData: list[dict], replace_sources: bool = True) -> int:
    """Store chunks that carry a "vector". Returns the number of points written."""
    if not embeddedData:
        return 0
    ensure_collection(len(embeddedData[0]["vector"]))
    client = get_client()
    collection = settings.QDRANT_COLLECTION
    now = datetime.now(timezone.utc).isoformat()

    points = []
    for chunk in embeddedData:
        metadata = chunk.get("metadata") or {}
        source_id = metadata.get("source_id") or "unknown"
        index = int(metadata.get("chunk_index", 0))
        payload = {**metadata, "text": chunk["text"], "updated_at": now}
        payload.setdefault("state", "All India")
        points.append(models.PointStruct(id=_point_id(source_id, index), vector=chunk["vector"], payload=payload))

    with lock:
        if replace_sources:
            source_ids = sorted({p.payload["source_id"] for p in points if p.payload.get("source_id")})
            for start in range(0, len(source_ids), 500):
                client.delete(
                    collection_name=collection,
                    points_selector=models.FilterSelector(
                        filter=models.Filter(
                            must=[
                                models.FieldCondition(
                                    key="source_id", match=models.MatchAny(any=source_ids[start : start + 500])
                                )
                            ]
                        )
                    ),
                )
        for start in range(0, len(points), BATCH_SIZE):
            client.upsert(collection_name=collection, points=points[start : start + BATCH_SIZE])
    return len(points)
