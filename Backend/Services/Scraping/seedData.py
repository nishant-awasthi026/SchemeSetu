"""Curated scheme catalogue (Backend/DB/seed_schemes.json) as RAG documents.

    from Services.Scraping import seedData
    docs = seedData()          # same document shape as scrapedData()

Curated schemes carry structured eligibility criteria in their metadata, which the
eligibility scorer uses to compute exact match percentages.
"""
import hashlib
import json
from functools import lru_cache

from config import settings

# bump when scheme_to_text() or the metadata changes, so the index rebuilds on next start
SEED_FORMAT_VERSION = "3"


def seed_source_id(scheme_id: str) -> str:
    return f"seed:{scheme_id}"


def display_title(scheme: dict) -> str:
    name, short = scheme["name"], scheme["short_name"]
    return name if name == short else f"{name} ({short})"


@lru_cache(maxsize=1)
def load_seed_schemes() -> tuple[dict, ...]:
    if not settings.SEED_FILE.exists():
        return tuple()
    data = json.loads(settings.SEED_FILE.read_text(encoding="utf-8"))
    return tuple(data.get("schemes", []))


def seed_fingerprint() -> str:
    """Hash of the seed file, used to re-index automatically when it is edited."""
    if not settings.SEED_FILE.exists():
        return ""
    return hashlib.sha1(SEED_FORMAT_VERSION.encode() + settings.SEED_FILE.read_bytes()).hexdigest()


def scheme_to_text(scheme: dict) -> str:
    level = "Central government scheme (all of India)" if scheme["level"] == "Central" else f"State scheme of {scheme['state']}"
    steps = "\n".join(f"{i}. {step}" for i, step in enumerate(scheme.get("how_to_apply", []), start=1))
    documents = "\n".join(f"- {doc}" for doc in scheme.get("documents", []))
    notes = "\n".join(f"- {note}" for note in scheme.get("notes", []))
    return (
        f"{display_title(scheme)}\n"
        f"Level: {level}\n"
        f"Department: {scheme.get('ministry', '')}\n"
        f"Category: {scheme.get('category', '')}\n\n"
        f"What it gives: {scheme.get('benefit', '')}\n"
        f"About: {scheme.get('description', '')}\n\n"
        f"Who can apply: {scheme.get('eligibility_text', '')}\n\n"
        f"How to apply:\n{steps}\n\n"
        f"Documents required:\n{documents}\n\n"
        + (f"Good to know:\n{notes}\n\n" if notes else "")
        + f"Official website: {scheme.get('official_url', '')}"
    )


def seedData() -> list[dict]:
    documents = []
    for scheme in load_seed_schemes():
        documents.append(
            {
                "text": scheme_to_text(scheme),
                "metadata": {
                    "source_id": seed_source_id(scheme["id"]),
                    "url": scheme.get("official_url"),
                    "title": display_title(scheme),
                    "state": scheme["state"],
                    "kind": "curated",
                    "scheme_id": scheme["id"],
                },
            }
        )
    return documents


def get_seed_scheme(scheme_id: str) -> dict | None:
    for scheme in load_seed_schemes():
        if scheme["id"] == scheme_id:
            return scheme
    return None
