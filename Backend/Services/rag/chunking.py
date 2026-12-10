"""Raw data -> chunks, using LangChain's recursive chunking strategy.

    from Services.rag import chunking
    chunks = chunking(rawData)

Each chunk keeps its document's metadata (state, url, source_id...) so that it can be
filtered by state at retrieval time, and starts with the document title so a chunk
read on its own still says which scheme it is about.
"""
from typing import Callable, Optional, Sequence, Union

from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import settings

DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", "; ", ", ", " ", ""]


def splitter(
    chunkSize: int = settings.CHUNK_SIZE,
    chunkOverlap: int = settings.CHUNK_OVERLAP,
    sep: Optional[Sequence[str]] = None,
    length: Callable[[str], int] = len,
) -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=chunkSize,
        chunk_overlap=chunkOverlap,
        separators=list(sep or DEFAULT_SEPARATORS),
        length_function=length,
    )


def chunking(
    rawData: Union[str, list[dict]],
    chunkSize: int = settings.CHUNK_SIZE,
    chunkOverlap: int = settings.CHUNK_OVERLAP,
) -> list[dict]:
    """Split documents into chunks.

    rawData: a plain string, or a list of {"text": str, "metadata": dict} documents
    returns: [{"text": str, "metadata": {..., "chunk_index": int}}, ...]
    """
    if isinstance(rawData, str):
        rawData = [{"text": rawData, "metadata": {}}]

    text_splitter = splitter(chunkSize, chunkOverlap)
    chunks: list[dict] = []
    for document in rawData:
        text = (document.get("text") or "").strip()
        if not text:
            continue
        metadata = dict(document.get("metadata") or {})
        title = metadata.get("title")
        for index, piece in enumerate(text_splitter.split_text(text)):
            # prefix with the title so every chunk is self-describing
            body = piece if (not title or piece.startswith(title)) else f"{title}\n{piece}"
            chunks.append({"text": body, "metadata": {**metadata, "chunk_index": index}})
    return chunks
