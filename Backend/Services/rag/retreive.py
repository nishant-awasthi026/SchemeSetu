"""inputData -> embed -> top_k search in Qdrant, filtered by state (state + central schemes).

    from Services.rag import retreive
    hits = retreive("scholarship for SC students", state="Bihar")
"""
from typing import Optional

from qdrant_client import models

from config import settings
from schemas.constants import ALL_INDIA
from Services.rag.embedding import embed_query
from Services.rag.qdrant_store import get_client, lock


def _build_filter(state: Optional[str], source_id: Optional[str], kind: Optional[str]) -> Optional[models.Filter]:
    must = []
    if state:
        # a resident of a state can use that state's schemes and every central scheme
        states = [ALL_INDIA] if state == ALL_INDIA else [state, ALL_INDIA]
        must.append(models.FieldCondition(key="state", match=models.MatchAny(any=states)))
    if source_id:
        must.append(models.FieldCondition(key="source_id", match=models.MatchValue(value=source_id)))
    if kind:
        must.append(models.FieldCondition(key="kind", match=models.MatchValue(value=kind)))
    return models.Filter(must=must) if must else None


def retreive(
    inputData: str,
    state: Optional[str] = None,
    top_k: int = settings.RETRIEVE_TOP_K,
    source_id: Optional[str] = None,
    kind: Optional[str] = None,
) -> list[dict]:
    """Return the top_k most similar chunks as dicts: {"score", "text", **payload}."""
    client = get_client()
    collection = settings.QDRANT_COLLECTION
    vector = embed_query(inputData)
    with lock:
        if not client.collection_exists(collection):
            return []
        result = client.query_points(
            collection_name=collection,
            query=vector,
            query_filter=_build_filter(state, source_id, kind),
            limit=top_k,
            with_payload=True,
        )
    return [{"score": float(point.score), **(point.payload or {})} for point in result.points]
