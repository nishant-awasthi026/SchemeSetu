"""Scheme chat: retrieve context, then stream an answer from Groq.

    from Services.chat import chat_stream
    for event in chat_stream(request):   # {"type": "token" | "done" | "error", ...}
        ...

Without a working LLM, answers are built from the curated catalogue so the chat
still gives correct application steps.
"""
import logging
import re
from typing import Iterator, Optional

from config import settings
from schemas.chat import ChatRequest
from Services.eligibility.rules import evaluate
from Services.llm import LLMUnavailable, build_chat_messages, llm_available, stream
from Services.rag.retreive import retreive
from Services.Scraping.seedData import display_title, get_seed_scheme, load_seed_schemes

log = logging.getLogger("schemesetu.chat")

OFFLINE_NOTE = "\n\n_AI answers are switched off, so this is the standard guide from the SchemeSetu catalogue._"


def gather_context(request: ChatRequest) -> list[dict]:
    state = request.profile.state if request.profile else None
    query = f"{request.scheme.name}: {request.message}" if request.scheme else request.message
    hits: list[dict] = []
    if request.scheme:
        hits += retreive(query, top_k=settings.CHAT_TOP_K, source_id=request.scheme.source_id)
    hits += retreive(query, state=state, top_k=settings.CHAT_TOP_K)

    unique, seen = [], set()
    for hit in hits:
        key = (hit.get("source_id"), hit.get("chunk_index"))
        if key in seen:
            continue
        seen.add(key)
        unique.append(hit)
    return unique


def _sources(hits: list[dict], limit: int = 4) -> list[dict]:
    out, seen = [], set()
    for hit in hits:
        url = hit.get("url")
        if not url or url in seen:
            continue
        seen.add(url)
        out.append({"title": hit.get("title") or url, "url": url})
        if len(out) >= limit:
            break
    return out


def _scheme_guide(request: ChatRequest, scheme: dict) -> str:
    """Markdown guide built from the curated catalogue (blocks separated by blank lines)."""
    wants_docs = bool(re.search(r"document|papers|kagaz|दस्तावेज", request.message, re.IGNORECASE))
    blocks = [f"**{display_title(scheme)}**", f"**What you get:** {scheme['benefit']}"]
    if request.profile:
        score, verdict, criteria = evaluate(request.profile, scheme)
        unmet = [c["label"] for c in criteria if c["status"] == "unmet"]
        check = [c["label"] for c in criteria if c["status"] == "check"]
        line = f"**Your match:** {score}% ({verdict.lower()})."
        if unmet:
            line += " Not met: " + "; ".join(unmet) + "."
        if check:
            line += " Please confirm: " + "; ".join(check) + "."
        blocks.append(line)
    documents = "**Documents to keep ready**\n\n" + "\n".join(f"- {doc}" for doc in scheme.get("documents", []))
    steps = "**How to apply**\n\n" + "\n".join(
        f"{i}. {step}" for i, step in enumerate(scheme.get("how_to_apply", []), start=1)
    )
    if wants_docs:
        blocks += [documents, steps]
    else:
        blocks += [f"**Who can apply:** {scheme.get('eligibility_text', '')}", steps, documents]
        if scheme.get("notes"):
            blocks.append("**Good to know**\n\n" + "\n".join(f"- {note}" for note in scheme["notes"]))
    blocks.append(f"Official website: {scheme.get('official_url')}")
    blocks.append("Applying is free. Never pay an agent or share your OTP or bank PIN.")
    return "\n\n".join(blocks)


def fallback_answer(request: ChatRequest, hits: list[dict]) -> str:
    scheme: Optional[dict] = get_seed_scheme(request.scheme.id) if request.scheme else None
    if scheme:
        return _scheme_guide(request, scheme) + OFFLINE_NOTE

    if request.scheme:  # a scheme found on a government website
        own = [h for h in hits if h.get("source_id") == request.scheme.source_id]
        excerpt = (own[0]["text"] if own else "").strip()[:900]
        link = request.scheme.official_url or (own[0].get("url") if own else None)
        text = f"Here is what the official page says about **{request.scheme.name}**:\n\n> " + excerpt.replace("\n", "\n> ")
        if link:
            text += f"\n\nRead the full details and apply at: {link}"
        return text + OFFLINE_NOTE

    # general question: suggest the closest curated schemes
    names, picks = set(), []
    for hit in hits:
        scheme_id = hit.get("scheme_id")
        if scheme_id and scheme_id not in names:
            found = get_seed_scheme(scheme_id)
            if found:
                names.add(scheme_id)
                picks.append(found)
        if len(picks) == 3:
            break
    if not picks:
        picks = list(load_seed_schemes())[:3]
    bullets = "\n".join(f"- **{s['short_name']}**: {s['benefit']}" for s in picks)
    return (
        "These schemes are closest to your question:\n\n"
        f"{bullets}\n\n"
        f"Ask “How do I apply for {picks[0]['short_name']}?” to get the steps." + OFFLINE_NOTE
    )


def _word_chunks(text: str, size: int = 4) -> Iterator[str]:
    words = re.split(r"(\s+)", text)
    for start in range(0, len(words), size * 2):
        yield "".join(words[start : start + size * 2])


def chat_stream(request: ChatRequest) -> Iterator[dict]:
    hits = gather_context(request)
    # with a scheme in focus, cite that scheme's own pages rather than everything retrieved
    focused = [h for h in hits if request.scheme and h.get("source_id") == request.scheme.source_id]
    sources = _sources(focused or hits)
    history = [turn.model_dump() for turn in request.history]

    if llm_available():
        messages = build_chat_messages(
            request.message,
            request.profile,
            request.scheme.name if request.scheme else None,
            hits,
            history,
        )
        produced = False
        try:
            for token in stream(messages):
                produced = True
                yield {"type": "token", "content": token}
            yield {"type": "done", "sources": sources, "ai": True}
            return
        except LLMUnavailable as exc:
            log.info("Chat falling back to catalogue answer: %s", exc)
            if produced:
                yield {"type": "error", "message": "The answer was interrupted. Send your question again."}
                return

    for piece in _word_chunks(fallback_answer(request, hits)):
        yield {"type": "token", "content": piece}
    yield {"type": "done", "sources": sources, "ai": False}
