"""Chunks -> embeddings with sentence-transformers/all-MiniLM-L6-v2 (384 dimensions).

    from Services.rag import embedding
    embeddedData = embedding(chunks)      # chunks + "vector"
    vector = embed_query("pension for farmers")

The model is loaded lazily on first use, so importing this module is cheap.
Set EMBEDDING_MODEL in .env to swap models (e.g. a multilingual one for Hindi pages);
run the pipeline again afterwards so stored vectors match.
"""
import threading
from typing import Union

from config import settings

_model = None
_lock = threading.Lock()


def get_model():
    global _model
    if _model is None:
        with _lock:
            if _model is None:
                from sentence_transformers import SentenceTransformer  # heavy import, keep lazy

                _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


def embedding_dimension() -> int:
    model = get_model()
    getter = getattr(model, "get_embedding_dimension", None) or model.get_sentence_embedding_dimension
    return int(getter())


def _encode(texts: list[str], batch_size: int = 64) -> list[list[float]]:
    vectors = get_model().encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    )
    return vectors.tolist()


def embedding(sentences: Union[list[str], list[dict]], batch_size: int = 64):
    """Embed sentences.

    - list[str]  -> list of vectors
    - list[dict] (chunks with "text") -> same chunks with an added "vector" key
    """
    if not sentences:
        return []
    if isinstance(sentences[0], str):
        return _encode(list(sentences), batch_size)
    vectors = _encode([chunk["text"] for chunk in sentences], batch_size)
    return [{**chunk, "vector": vector} for chunk, vector in zip(sentences, vectors)]


def embed_query(text: str) -> list[float]:
    return _encode([text])[0]
