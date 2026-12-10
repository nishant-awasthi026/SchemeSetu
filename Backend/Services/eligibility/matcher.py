"""Profile -> ranked scheme cards (the brain behind the /service route).

    from Services.eligibility import match_schemes
    cards, ai_used = match_schemes(profile)

1. Every curated scheme for the user's state, plus every central scheme, gets an
   exact rule-based score (rules.evaluate). The catalogue is small and the rules are
   cheap, so none is left out just because vector search did not rank it highly.
2. Build a few retrieval queries from the profile and call retreive() with the
   user's state filter, grouping chunks by source. This finds scraped web pages,
   and its similarity scores break ties between curated cards with the same rank.
3. If Groq is available, one JSON call personalises the summaries and assesses
   scraped web pages, which have no structured rules.
"""
import hashlib
import json
import logging
import threading
import time
from collections import OrderedDict

from config import settings
from schemas.constants import ALL_INDIA
from schemas.profile import UserProfile
from schemas.scheme import Criterion, SchemeCard
from Services.eligibility.rules import evaluate, personal_summary, specificity, verdict_for
from Services.llm import LLMUnavailable, build_eligibility_messages, complete_json, llm_available
from Services.rag.retreive import retreive
from Services.Scraping.seedData import load_seed_schemes, seed_source_id

log = logging.getLogger("schemesetu.matcher")

CACHE_TTL_SECONDS = 30 * 60
CACHE_MAX = 256
_cache: "OrderedDict[str, tuple[float, list[SchemeCard], bool]]" = OrderedDict()
_cache_lock = threading.Lock()
MAX_WEB_CANDIDATES = 8
# slots kept for schemes found on scraped pages, so a long curated list cannot push them all out
MAX_WEB_CARDS = 6


# ---------------------------------------------------------------- retrieval
def build_queries(profile: UserProfile) -> list[tuple[str, int]]:
    """(query, top_k) pairs: one broad profile query plus a few focused ones."""
    who = {"female": "women", "male": "men", "transgender": "transgender persons"}[profile.gender]
    queries = [
        (f"Government schemes for a {profile.summary()}", settings.RETRIEVE_TOP_K),
        (f"Schemes and benefits for {profile.occupation_label.lower()}s in {profile.state}", 10),
        (f"Welfare schemes for {who} of {profile.caste} category in {profile.area} {profile.state}", 10),
    ]
    if profile.occupation == "student":
        queries.append((f"Scholarship for {profile.caste} students with family income Rs {profile.annual_income}", 10))
    if profile.age >= 58:
        queries.append(("Old age pension and health cover for senior citizens", 10))
    if profile.annual_income <= 300000:
        queries.append(("Free ration, housing, LPG and health insurance for poor families", 10))
    return queries


def gather_candidates(profile: UserProfile) -> list[dict]:
    """Retrieve and group chunks by source; returns candidates sorted by similarity."""
    grouped: dict[str, dict] = {}
    for query, top_k in build_queries(profile):
        for hit in retreive(query, state=profile.state, top_k=top_k):
            source_id = hit.get("source_id")
            if not source_id:
                continue
            candidate = grouped.setdefault(
                source_id,
                {"source_id": source_id, "score": 0.0, "hits": {}, "kind": hit.get("kind"), "meta": hit},
            )
            candidate["score"] = max(candidate["score"], hit["score"])
            candidate["hits"][hit.get("chunk_index", 0)] = hit.get("text", "")
    return sorted(grouped.values(), key=lambda c: c["score"], reverse=True)


# ---------------------------------------------------------------- cards
def _curated_card(profile: UserProfile, scheme: dict) -> tuple[SchemeCard, int]:
    """Card plus its specificity (how targeted the scheme is at this profile)."""
    score, verdict, criteria = evaluate(profile, scheme)
    card = SchemeCard(
        id=scheme["id"],
        source_id=seed_source_id(scheme["id"]),
        name=scheme["name"],
        short_name=scheme["short_name"],
        level=scheme["level"],
        state=scheme["state"],
        category=scheme.get("category"),
        eligibility=score,
        verdict=verdict,
        benefit=scheme.get("benefit"),
        summary=personal_summary(profile, scheme, criteria),
        criteria=[Criterion(**c) for c in criteria],
        how_to_apply=scheme.get("how_to_apply", []),
        documents=scheme.get("documents", []),
        official_url=scheme.get("official_url"),
        source="curated",
    )
    return card, specificity(profile, scheme)


def _web_payload(candidate: dict) -> dict:
    text = "\n".join(candidate["hits"][i] for i in sorted(candidate["hits"]))
    return {
        "key": candidate["source_id"],
        "title": candidate["meta"].get("title"),
        "state": candidate["meta"].get("state"),
        "text": text[:1500],
    }


def _curated_payload(card: SchemeCard) -> dict:
    return {
        "key": card.source_id,
        "name": card.short_name,
        "rule_score": card.eligibility,
        "benefit": card.benefit,
        "criteria": [f"{c.status}: {c.label}" for c in card.criteria],
    }


def _normalise(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


def _is_known(name: str, known: set[str]) -> bool:
    """True when a web page's scheme is already in the catalogue: same name, or one name
    contains the other ("Bihar Student Credit Card" vs "... Card Scheme")."""
    name = _normalise(name)
    return any(
        # short names only match exactly: "Ladli Behna" must not hide "Ladli Behna Awas Yojana"
        name == other or (min(len(name), len(other)) >= 12 and (name in other or other in name))
        for other in known
    )


def _apply_llm(profile: UserProfile, curated: list[SchemeCard], web: list[dict]) -> list[SchemeCard]:
    """Personalise curated summaries and turn useful web pages into cards. Mutates curated cards."""
    payload = [_curated_payload(card) for card in curated] + [_web_payload(c) for c in web]
    if not payload:
        return []
    # size the reply budget to the work: Groq counts the whole budget against the
    # per-minute token limit, so an oversized one blocks the chat that follows a search
    budget = min(3072, 400 + 70 * len(curated) + 220 * len(web))
    result = complete_json(build_eligibility_messages(profile, payload), max_tokens=budget)
    by_key = {item.get("key"): item for item in result.get("schemes", []) if isinstance(item, dict)}

    for card in curated:
        item = by_key.get(card.source_id)
        if item and isinstance(item.get("summary"), str) and item["summary"].strip():
            card.summary = item["summary"].strip()

    # a page about a catalogue scheme is a duplicate even when that scheme is not shown
    known = {_normalise(s[key]) for s in load_seed_schemes() for key in ("name", "short_name")}
    web_cards: list[SchemeCard] = []
    for candidate in web:
        item = by_key.get(candidate["source_id"])
        if not item or not item.get("is_scheme"):
            continue
        name = str(item.get("name") or candidate["meta"].get("title") or "Government scheme").strip()[:120]
        if _is_known(name, known):
            continue
        try:
            score = max(0, min(100, int(item.get("eligibility", 0))))
        except (TypeError, ValueError):
            continue
        criteria = [Criterion(label=str(m)[:120], status="met") for m in (item.get("matched") or [])[:3]]
        criteria += [Criterion(label=str(m)[:120], status="check") for m in (item.get("missing") or [])[:3]]
        state = candidate["meta"].get("state") or ALL_INDIA
        web_cards.append(
            SchemeCard(
                id="web-" + candidate["source_id"].split(":", 1)[-1][:12],
                source_id=candidate["source_id"],
                name=name,
                short_name=name,
                level="Central" if state == ALL_INDIA else "State",
                state=state,
                category=None,
                eligibility=score,
                verdict=verdict_for(score),
                benefit=item.get("benefit") or None,
                summary=item.get("summary") or None,
                criteria=criteria,
                official_url=candidate["meta"].get("url"),
                source="web",
            )
        )
        known.add(_normalise(name))
    return web_cards


# ---------------------------------------------------------------- entry point
def _cache_key(profile: UserProfile) -> str:
    data = profile.model_dump(mode="json", exclude={"name", "email", "dob"})
    return hashlib.sha1(json.dumps(data, sort_keys=True).encode()).hexdigest()


def match_schemes(profile: UserProfile, use_cache: bool = True) -> tuple[list[SchemeCard], bool]:
    key = _cache_key(profile)
    if use_cache:
        with _cache_lock:
            cached = _cache.get(key)
            if cached and time.time() - cached[0] < CACHE_TTL_SECONDS:
                return [card.model_copy(deep=True) for card in cached[1]], cached[2]

    # vector search: web pages to assess, and how relevant each curated scheme looks
    relevance: dict[str, float] = {}
    web: list[dict] = []
    for candidate in gather_candidates(profile):
        if candidate.get("kind") == "curated":
            scheme_id = candidate["meta"].get("scheme_id", "")
            relevance[scheme_id] = max(relevance.get(scheme_id, 0.0), candidate["score"])
        elif len(web) < MAX_WEB_CANDIDATES:
            web.append(candidate)

    # rules: every curated scheme that applies to this state
    curated: list[SchemeCard] = []
    targeted: dict[str, int] = {}
    for scheme in load_seed_schemes():
        if scheme.get("state", ALL_INDIA) not in (ALL_INDIA, profile.state):
            continue
        card, card_specificity = _curated_card(profile, scheme)
        targeted[card.id] = card_specificity
        curated.append(card)

    def rank(card: SchemeCard) -> tuple[int, float]:
        # displayed % stays the eligibility; ordering also favours schemes aimed at this
        # user, then the ones vector search found most relevant
        return card.eligibility + 5 * targeted.get(card.id, 0), relevance.get(card.id, 0.0)

    curated.sort(key=rank, reverse=True)
    curated = [c for c in curated if c.eligibility >= settings.MIN_ELIGIBILITY_TO_SHOW][: settings.MAX_SCHEME_CARDS]

    ai_used = False
    web_cards: list[SchemeCard] = []
    if llm_available():
        try:
            web_cards = _apply_llm(profile, curated, web)
            ai_used = True
        except LLMUnavailable as exc:
            log.info("Eligibility AI step skipped: %s", exc)

    web_cards = [c for c in web_cards if c.eligibility >= settings.MIN_ELIGIBILITY_TO_SHOW]
    web_cards = sorted(web_cards, key=rank, reverse=True)[:MAX_WEB_CARDS]
    cards = curated[: max(0, settings.MAX_SCHEME_CARDS - len(web_cards))] + web_cards
    cards.sort(key=lambda c: (rank(c)[0], c.source == "curated", rank(c)[1]), reverse=True)

    with _cache_lock:
        _cache[key] = (time.time(), [card.model_copy(deep=True) for card in cards], ai_used)
        _cache.move_to_end(key)
        while len(_cache) > CACHE_MAX:
            _cache.popitem(last=False)
    return cards, ai_used


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()
