"""The AI step of the matcher, with retrieval and Groq replaced by fakes."""
import pytest

from schemas.profile import UserProfile
from Services.eligibility import matcher
from Services.llm import LLMUnavailable


@pytest.fixture
def profile():
    return UserProfile(
        name="Asha", state="Bihar", district="Gaya", age=21, gender="female",
        occupation="student", annual_income=180_000, caste="SC", area="rural",
    )


def fake_candidates(_profile):
    curated = {
        "source_id": "seed:post-matric-sc", "score": 0.7, "kind": "curated",
        "hits": {0: "Post Matric Scholarship..."}, "meta": {"scheme_id": "post-matric-sc"},
    }
    web_scheme = {
        "source_id": "web:abc123", "score": 0.6, "kind": "web", "hits": {0: "Bihar Laghu Udyami Yojana ..."},
        "meta": {"title": "Laghu Udyami Yojana", "state": "Bihar", "url": "https://example.gov.in/blu"},
    }
    web_homepage = {
        "source_id": "web:home", "score": 0.5, "kind": "web", "hits": {0: "Home | Tenders | Contact"},
        "meta": {"title": "Home", "state": "Bihar", "url": "https://example.gov.in"},
    }
    web_duplicate = {
        "source_id": "web:dup", "score": 0.55, "kind": "web", "hits": {0: "Bihar Student Credit Card ..."},
        "meta": {"title": "Student Credit Card", "state": "Bihar", "url": "https://example.gov.in/bscc"},
    }
    return [curated, web_scheme, web_homepage, web_duplicate]


@pytest.fixture(autouse=True)
def isolate(monkeypatch):
    matcher.clear_cache()
    monkeypatch.setattr(matcher, "gather_candidates", fake_candidates)
    monkeypatch.setattr(matcher, "llm_available", lambda: True)


def test_llm_personalises_and_adds_web_schemes(monkeypatch, profile):
    def fake_json(_messages, **_kwargs):
        return {
            "schemes": [
                {"key": "seed:post-matric-sc", "is_scheme": True, "eligibility": 5, "summary": "You fit: SC student."},
                {"key": "web:abc123", "is_scheme": True, "name": "Bihar Laghu Udyami Yojana", "eligibility": 70,
                 "benefit": "Grant for a small business", "summary": "You can apply.", "matched": ["Bihar resident"], "missing": ["Business plan"]},
                {"key": "web:home", "is_scheme": False},
                {"key": "web:dup", "is_scheme": True, "name": "Bihar Student Credit Card", "eligibility": 80},
            ]
        }

    monkeypatch.setattr(matcher, "complete_json", fake_json)
    cards, ai_used = matcher.match_schemes(profile, use_cache=False)
    by_id = {c.id: c for c in cards}

    assert ai_used
    curated = by_id["post-matric-sc"]
    assert curated.summary == "You fit: SC student."
    assert curated.eligibility > 5  # the rule score wins over whatever the model said
    web = next(c for c in cards if c.source == "web")
    assert web.name == "Bihar Laghu Udyami Yojana" and web.level == "State" and web.eligibility == 70
    assert [c.status for c in web.criteria] == ["met", "check"]
    assert all(c.source_id != "web:home" for c in cards)  # not a scheme -> dropped
    assert all(c.source_id != "web:dup" for c in cards)  # already in the catalogue -> dropped
    assert len(cards) <= 20  # web cards keep their slots within the cap


def test_llm_failure_falls_back_to_rules(monkeypatch, profile):
    def broken(_messages, **_kwargs):
        raise LLMUnavailable("timeout")

    monkeypatch.setattr(matcher, "complete_json", broken)
    cards, ai_used = matcher.match_schemes(profile, use_cache=False)
    assert not ai_used
    assert "post-matric-sc" in {c.id for c in cards}
    assert all(c.source == "curated" for c in cards)  # web pages need the AI step, so they're skipped


def test_rules_cover_schemes_vector_search_missed(monkeypatch, profile):
    monkeypatch.setattr(matcher, "gather_candidates", lambda _profile: [])  # search finds nothing
    monkeypatch.setattr(matcher, "llm_available", lambda: False)
    cards, _ = matcher.match_schemes(profile, use_cache=False)
    ids = {c.id for c in cards}
    # a Bihar SC student still gets the Bihar DRCC schemes and central scholarships
    assert {"br-student-credit-card", "br-kanya-utthan", "post-matric-sc"} <= ids
    assert all(c.state in ("All India", "Bihar") for c in cards)  # other states' schemes stay out
    assert all(c.eligibility >= 35 for c in cards)
