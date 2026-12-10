"""Unit tests for rule-based eligibility scoring (no model or database needed).

Run from the Backend folder:  py -3.12 -m pytest -q
"""
from datetime import date

import pytest

from schemas.profile import UserProfile, age_from_dob
from Services.eligibility.rules import evaluate, format_inr, specificity, verdict_for
from Services.Scraping.seedData import get_seed_scheme


def make_profile(**overrides) -> UserProfile:
    data = dict(
        name="Asha",
        state="Madhya Pradesh",
        district="Sehore",
        age=30,
        gender="female",
        occupation="farmer",
        annual_income=150_000,
        caste="OBC",
        area="rural",
    )
    data.update(overrides)
    return UserProfile(**data)


def statuses(criteria: list[dict]) -> dict[str, str]:
    return {c["label"]: c["status"] for c in criteria}


def test_age_is_derived_from_dob():
    profile = make_profile(age=None, dob=date(2000, 1, 1))
    assert profile.age == age_from_dob(date(2000, 1, 1))


def test_profile_requires_age_or_dob():
    with pytest.raises(ValueError):
        make_profile(age=None)


def test_state_name_is_normalised():
    assert make_profile(state="madhya pradesh").state == "Madhya Pradesh"
    with pytest.raises(ValueError):
        make_profile(state="Atlantis")


def test_state_scheme_scores_well_for_matching_resident():
    score, verdict, criteria = evaluate(make_profile(), get_seed_scheme("mp-ladli-behna"))
    assert statuses(criteria)["Resident of Madhya Pradesh"] == "met"
    # marital status is still unconfirmed, so it cannot be "highly" eligible yet
    assert verdict == "Likely eligible" and score == 79


def test_all_conditions_met_is_highly_eligible():
    score, verdict, _ = evaluate(make_profile(), get_seed_scheme("mgnrega"))
    assert score == 100 and verdict == "Highly eligible"


def test_soft_income_guideline_failure_lowers_score():
    within, _, _ = evaluate(make_profile(age=72, annual_income=80_000), get_seed_scheme("ignoaps"))
    above, verdict, _ = evaluate(make_profile(age=72, annual_income=400_000), get_seed_scheme("ignoaps"))
    assert above < within and verdict == "Partly eligible"


def test_other_state_resident_is_unlikely():
    score, verdict, criteria = evaluate(make_profile(state="Kerala"), get_seed_scheme("mp-ladli-behna"))
    assert score < 35 and verdict == "Unlikely"
    assert criteria[0]["status"] == "unmet"  # failures are listed first


def test_gender_mismatch_is_heavily_penalised():
    score, _, _ = evaluate(make_profile(gender="male"), get_seed_scheme("pmuy"))
    assert score < 35


def test_income_limit():
    rich, _, _ = evaluate(make_profile(occupation="student", caste="SC", annual_income=900_000), get_seed_scheme("post-matric-sc"))
    poor, _, _ = evaluate(make_profile(occupation="student", caste="SC", annual_income=200_000), get_seed_scheme("post-matric-sc"))
    assert poor > rich


def test_unconfirmed_condition_keeps_score_below_highly_eligible():
    score, verdict, criteria = evaluate(make_profile(), get_seed_scheme("ssy"))
    assert verdict != "Highly eligible"
    assert "check" in statuses(criteria).values()


def test_income_tax_condition_resolved_from_income():
    _, _, low = evaluate(make_profile(annual_income=200_000), get_seed_scheme("apy"))
    _, _, high = evaluate(make_profile(annual_income=1_500_000), get_seed_scheme("apy"))
    assert statuses(low)["You do not pay income tax"] == "met"
    assert statuses(high)["You do not pay income tax"] == "check"


def test_any_of_group():
    scheme = get_seed_scheme("standup-india")
    woman, _, _ = evaluate(make_profile(gender="female", caste="General"), scheme)
    sc_man, _, _ = evaluate(make_profile(gender="male", caste="SC"), scheme)
    general_man, _, _ = evaluate(make_profile(gender="male", caste="General"), scheme)
    assert woman == sc_man
    assert general_man < 35


def test_senior_citizen_qualifies_for_pmjay_regardless_of_income():
    score, _, criteria = evaluate(make_profile(age=72, annual_income=2_000_000), get_seed_scheme("pm-jay"))
    assert statuses(criteria)["Low-income family, or aged 70 or above"] == "met"
    assert score >= 60


def test_specificity_counts_targeted_matches():
    profile = make_profile()
    assert specificity(profile, get_seed_scheme("mp-ladli-behna")) > specificity(profile, get_seed_scheme("pmsby"))


@pytest.mark.parametrize(
    "amount, text",
    [(5_000, "₹5,000"), (250_000, "₹2.5 lakh"), (10_000_000, "₹1 crore")],
)
def test_format_inr(amount, text):
    assert format_inr(amount) == text


def test_verdict_thresholds():
    assert [verdict_for(s) for s in (95, 70, 40, 10)] == [
        "Highly eligible",
        "Likely eligible",
        "Partly eligible",
        "Unlikely",
    ]
