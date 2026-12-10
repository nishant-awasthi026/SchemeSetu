"""LLM access (Groq) and prompt builders.

    from Services.llm import stream, complete_json, llm_available
"""
from Services.llm.groq_client import LLMUnavailable, complete, complete_json, llm_available, llm_status, stream
from Services.llm.prompts import build_chat_messages, build_eligibility_messages

__all__ = [
    "LLMUnavailable",
    "build_chat_messages",
    "build_eligibility_messages",
    "complete",
    "complete_json",
    "llm_available",
    "llm_status",
    "stream",
]
