"""Rule-based eligibility scoring for curated schemes.

    from Services.eligibility import evaluate
    score, verdict, criteria = evaluate(profile, scheme)

Each criterion becomes a check with a status:
  met    — the profile satisfies it
  unmet  — the profile fails it
  check  — the user has to confirm it (e.g. "owns cultivable land")

Score = weighted share of met checks (a "check" counts as half). Failing any hard
criterion multiplies the score by 0.4, so a scheme you clearly cannot get never
looks promising; failing a soft guideline multiplies it by 0.75. While anything is
left to confirm the score stays at or below 79, so "Highly eligible" always means
every listed condition is met.
"""
import re
from typing import Optional

from schemas.constants import ALL_INDIA, OCCUPATION_GROUP_LABELS
from schemas.profile import UserProfile

HARD = 1.0
SOFT = 0.5
UNMET_PENALTY = 0.4
SOFT_UNMET_PENALTY = 0.75
UNCONFIRMED_CAP = 79
# family income at or below this cannot include an income-tax payer under the current slabs
NO_TAX_INCOME = 500_000
INCOME_TAX_CONDITION = re.compile(r"income tax", re.IGNORECASE)
# criteria that single out a group the user belongs to (used to rank targeted schemes first)
TARGETING_KEYS = ("gender", "caste", "occupation", "area", "any_of")

GENDER_LABELS = {"female": "Women", "male": "Men", "transgender": "Transgender persons"}


def format_inr(amount: int) -> str:
    if amount >= 10_000_000:
        return f"₹{amount / 10_000_000:g} crore"
    if amount >= 100_000:
        return f"₹{amount / 100_000:g} lakh"
    return f"₹{amount:,}"


def verdict_for(score: int) -> str:
    if score >= 80:
        return "Highly eligible"
    if score >= 60:
        return "Likely eligible"
    if score >= 35:
        return "Partly eligible"
    return "Unlikely"


def _age_label(rule: dict) -> str:
    low, high = rule.get("min"), rule.get("max")
    if low is not None and high is not None:
        return f"Age {low} to {high}"
    if low is not None:
        return f"Age {low} or above"
    return f"Age up to {high}"


def _check_age(profile: UserProfile, rule: dict) -> bool:
    low, high = rule.get("min"), rule.get("max")
    return (low is None or profile.age >= low) and (high is None or profile.age <= high)


def _join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " or " + items[-1]


def _single_checks(profile: UserProfile, criteria: dict) -> list[tuple[str, bool, float]]:
    """(label, passed, weight) for every simple criterion present."""
    checks: list[tuple[str, bool, float]] = []
    if "age" in criteria:
        checks.append((_age_label(criteria["age"]), _check_age(profile, criteria["age"]), HARD))
    if "gender" in criteria:
        allowed = criteria["gender"]
        label = _join([GENDER_LABELS[g] for g in allowed]) + " only"
        checks.append((label, profile.gender in allowed, HARD))
    if "caste" in criteria:
        allowed = criteria["caste"]
        checks.append((f"{_join(allowed)} category", profile.caste in allowed, HARD))
    if "income" in criteria:
        rule = criteria["income"]
        strict = rule.get("strict", True)
        label = f"Family income up to {format_inr(rule['max'])}" + ("" if strict else " (usually)")
        checks.append((label, profile.annual_income <= rule["max"], HARD if strict else SOFT))
    if "occupation" in criteria:
        allowed = criteria["occupation"]
        groups = [OCCUPATION_GROUP_LABELS.get(o, o) for o in allowed]
        label = "For " + _join(groups[:3]) + (" and others" if len(groups) > 3 else "")
        checks.append((label, profile.occupation in allowed, HARD))
    if "area" in criteria:
        area = criteria["area"]
        checks.append(("Rural households" if area == "rural" else "Urban residents", profile.area == area, HARD))
    return checks


def _resolve_condition(profile: UserProfile, condition: str) -> bool:
    """True when the profile already answers a free-text condition."""
    if INCOME_TAX_CONDITION.search(condition) and "employee" not in condition.lower():
        return profile.annual_income <= NO_TAX_INCOME
    return False


def specificity(profile: UserProfile, scheme: dict) -> int:
    """How many targeting criteria (state, gender, caste, occupation...) this profile matches."""
    criteria = scheme.get("criteria") or {}
    count = 1 if scheme.get("state") == profile.state else 0
    for key in TARGETING_KEYS:
        if key not in criteria:
            continue
        if key == "any_of":
            options = criteria["any_of"]["options"]
            count += any(all(ok for _, ok, _ in _single_checks(profile, option)) for option in options)
        else:
            count += all(ok for _, ok, _ in _single_checks(profile, {key: criteria[key]}))
    return count


def evaluate(profile: UserProfile, scheme: dict) -> tuple[int, str, list[dict]]:
    """Score one curated scheme for one profile."""
    criteria = scheme.get("criteria") or {}
    results: list[dict] = []
    total = earned = 0.0
    hard_fail = soft_fail = unconfirmed = False

    def record(label: str, status: str, weight: float, hard: bool) -> None:
        nonlocal total, earned, hard_fail, soft_fail, unconfirmed
        total += weight
        if status == "met":
            earned += weight
        elif status == "check":
            earned += weight * 0.5
            unconfirmed = True
        elif hard:
            hard_fail = True
        else:
            soft_fail = True
        results.append({"label": label, "status": status})

    state = scheme.get("state", ALL_INDIA)
    if state != ALL_INDIA:
        record(f"Resident of {state}", "met" if profile.state == state else "unmet", HARD, True)

    for label, passed, weight in _single_checks(profile, criteria):
        record(label, "met" if passed else "unmet", weight, weight == HARD)

    if "any_of" in criteria:
        group = criteria["any_of"]
        passed = any(all(ok for _, ok, _ in _single_checks(profile, option)) for option in group["options"])
        record(group["label"], "met" if passed else "unmet", HARD, True)

    for condition in criteria.get("conditions", []):
        resolved = "met" if _resolve_condition(profile, condition) else "check"
        # full weight, half credit: an unconfirmed key condition keeps the score below "highly eligible"
        record(condition, resolved, HARD, False)

    score = 100.0 * earned / total if total else 60.0
    if hard_fail:
        score *= UNMET_PENALTY
    elif soft_fail:
        score *= SOFT_UNMET_PENALTY
    if unconfirmed:
        score = min(score, UNCONFIRMED_CAP)
    score_int = max(0, min(100, round(score)))

    # show failures first, then confirmed matches, then things to confirm
    order = {"unmet": 0, "met": 1, "check": 2}
    results.sort(key=lambda item: order[item["status"]])
    return score_int, verdict_for(score_int), results


def personal_summary(profile: UserProfile, scheme: dict, criteria: list[dict]) -> Optional[str]:
    """A one-sentence, rule-based explanation used when the LLM is unavailable."""
    unmet = [c["label"] for c in criteria if c["status"] == "unmet"]
    to_check = [c["label"] for c in criteria if c["status"] == "check"]
    if unmet:
        return f"You may not qualify. This scheme needs: {unmet[0]}."
    if to_check:
        return f"Your profile fits. Please confirm: {to_check[0]}."
    return None  # every condition is ticked on the card; nothing to add
