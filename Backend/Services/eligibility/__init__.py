"""Eligibility scoring.

    from Services.eligibility import match_schemes, evaluate
"""
from Services.eligibility.matcher import clear_cache, match_schemes
from Services.eligibility.rules import evaluate, format_inr, verdict_for

__all__ = ["clear_cache", "evaluate", "format_inr", "match_schemes", "verdict_for"]
