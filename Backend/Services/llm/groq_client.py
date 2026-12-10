"""Groq chat-completion wrapper.

    from Services.llm import llm_available, complete, stream, complete_json

If GROQ_APIKEY is missing, or Groq rejects it, llm_available() returns False and the
rest of the app falls back to rule-based answers instead of failing.
"""
import json
import logging
import threading
from typing import Iterator, Optional

from config import settings

log = logging.getLogger("schemesetu.llm")

_client = None
_lock = threading.Lock()
_disabled_reason: Optional[str] = None if settings.GROQ_API_KEY else "GROQ_APIKEY is not set in Backend/.env"


class LLMUnavailable(RuntimeError):
    pass


def llm_available() -> bool:
    return _disabled_reason is None


def llm_status() -> dict:
    return {
        "provider": "groq",
        "model": settings.GROQ_MODEL,
        "available": llm_available(),
        "reason": _disabled_reason,
    }


def _get_client():
    global _client
    if not llm_available():
        raise LLMUnavailable(_disabled_reason)
    if _client is None:
        with _lock:
            if _client is None:
                from groq import Groq

                _client = Groq(api_key=settings.GROQ_API_KEY, timeout=settings.LLM_TIMEOUT_SECONDS, max_retries=1)
    return _client


_REASONING_MODELS = ("gpt-oss", "qwen3")


def _model_options() -> dict:
    """Extra request options for the configured model."""
    model = settings.GROQ_MODEL.lower()
    if settings.LLM_REASONING_EFFORT and any(name in model for name in _REASONING_MODELS):
        return {"reasoning_effort": settings.LLM_REASONING_EFFORT}
    return {}


def _handle_error(exc: Exception) -> None:
    """Disable the LLM for this process on errors a retry cannot fix (bad key, missing
    model); re-raise as LLMUnavailable."""
    global _disabled_reason
    try:
        from groq import AuthenticationError, NotFoundError, PermissionDeniedError
    except ImportError:  # pragma: no cover
        AuthenticationError = NotFoundError = PermissionDeniedError = ()  # type: ignore
    if isinstance(exc, (AuthenticationError, PermissionDeniedError)):
        _disabled_reason = "Groq rejected GROQ_APIKEY — check the key in Backend/.env"
    elif isinstance(exc, NotFoundError) and "model" in str(exc).lower():
        _disabled_reason = (
            f"Groq model '{settings.GROQ_MODEL}' is not available to this key — "
            "set GROQ_MODEL in Backend/.env to one listed at https://console.groq.com/docs/models"
        )
    log.warning("Groq request failed: %s", exc)
    raise LLMUnavailable(str(exc)) from exc


def complete(messages: list[dict], temperature: Optional[float] = None, max_tokens: int = 2048) -> str:
    try:
        response = _get_client().chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=settings.LLM_TEMPERATURE if temperature is None else temperature,
            max_completion_tokens=max_tokens,
            **_model_options(),
        )
    except LLMUnavailable:
        raise
    except Exception as exc:
        _handle_error(exc)
    return response.choices[0].message.content or ""


def complete_json(messages: list[dict], max_tokens: int = 3072) -> dict:
    """Chat completion in JSON mode; returns the parsed object.

    No retry: callers have a rule-based fallback, which beats waiting out a rate limit."""
    try:
        response = _get_client().with_options(max_retries=0).chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=0.1,
            max_completion_tokens=max_tokens,
            response_format={"type": "json_object"},
            **_model_options(),
        )
    except LLMUnavailable:
        raise
    except Exception as exc:
        _handle_error(exc)
    content = response.choices[0].message.content or "{}"
    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        raise LLMUnavailable("The model returned invalid JSON") from exc


def stream(messages: list[dict], temperature: Optional[float] = None, max_tokens: int = 2048) -> Iterator[str]:
    """Yield the answer token by token."""
    try:
        response = _get_client().chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=settings.LLM_TEMPERATURE if temperature is None else temperature,
            max_completion_tokens=max_tokens,
            stream=True,
            **_model_options(),
        )
        for chunk in response:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
    except LLMUnavailable:
        raise
    except Exception as exc:
        _handle_error(exc)
