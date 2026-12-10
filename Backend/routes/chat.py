"""POST /api/chat — streams the assistant's answer as Server-Sent Events.

Each event is a JSON line after "data: ":
    {"type": "token", "content": "..."}             a piece of the answer
    {"type": "done", "sources": [...], "ai": bool}  end of answer
    {"type": "error", "message": "..."}             something went wrong
"""
import json
import logging
from typing import Iterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from schemas.chat import ChatRequest
from Services.chat import chat_stream

log = logging.getLogger("schemesetu.routes.chat")
router = APIRouter(tags=["chat"])


def _sse(event: dict) -> str:
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


def _events(request: ChatRequest) -> Iterator[str]:
    try:
        for event in chat_stream(request):
            yield _sse(event)
    except Exception:
        log.exception("Chat stream failed")
        yield _sse({"type": "error", "message": "Something went wrong while answering. Try again."})


@router.post("/chat")
def chat(request: ChatRequest) -> StreamingResponse:
    # a sync generator is iterated in a worker thread, so retrieval + Groq never block the event loop
    return StreamingResponse(
        _events(request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
