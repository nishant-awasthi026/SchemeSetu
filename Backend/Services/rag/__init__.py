"""RAG pipeline modules — import and call them directly:

    from Services.rag import chunking, embedding, upsert, retreive

    chunkedData  = chunking(rawData)
    embeddedData = embedding(chunkedData)
    upsert(embeddedData)
    hits = retreive("pension for farmers", state="Bihar", top_k=20)
"""
from Services.rag.chunking import chunking, splitter
from Services.rag.embedding import embed_query, embedding
from Services.rag.pipeline import ensure_seeded, pipeline_status, run_pipeline
from Services.rag.qdrant_store import collection_count
from Services.rag.retreive import retreive
from Services.rag.upsert import upsert

__all__ = [
    "chunking",
    "collection_count",
    "embed_query",
    "embedding",
    "ensure_seeded",
    "pipeline_status",
    "retreive",
    "run_pipeline",
    "splitter",
    "upsert",
]
