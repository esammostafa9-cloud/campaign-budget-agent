"""A term found by the model counts only if its quote and amount are really in the source."""

import pytest
from conftest import make_evidence

from campaign_agent.planning.schemas import Decision, Exclusion, OneBooking, SharedCap, UnitValue
from campaign_agent.planning.terms import Terms, verify_terms

QUESTION = (
    "The shared cap published and effective on 2026-06-01 was $90. The shared cap published and effective on "
    "2026-06-09 is $70. The signed terms are $22 per qualifying unit for ad_1 and $25 for ad_2. "
    "Book at most one complete block at its signed amount."
)
RULE = "Use the silent graphic cut. A live performer opening is outside this booking."


def decide(**fields):
    defaults = {
        "reasoning": "x",
        "shared_cap": None,
        "unit_values": [],
        "one_booking": None,
        "exclusions": [],
        "ranking": "objective",
        "custom_order": [],
    }
    return Decision(**{**defaults, **fields})


@pytest.fixture
def evidence():
    return make_evidence(question=QUESTION, objective="net_value", limits=[("ad_1", 80, RULE)])


def test_quoted_terms_are_accepted(evidence):
    both = "$22 per qualifying unit for ad_1 and $25 for ad_2"
    decision = decide(
        shared_cap=SharedCap(max_usd=70, quote="effective on 2026-06-09 is $70"),
        unit_values=[
            UnitValue(ad_id="ad_1", value_usd=22, quote=both),
            UnitValue(ad_id="ad_2", value_usd=25, quote=both),
        ],
        one_booking=OneBooking(quote="book at most  one complete block"),
        exclusions=[Exclusion(row_id="R1", reason="live opening", quote="A live performer opening is outside")],
    )
    assert verify_terms(evidence, decision) == (Terms(70, {"ad_1": 22, "ad_2": 25}, True, {"R1": "live opening"}), [])


@pytest.mark.parametrize(
    "fields",
    [
        {"shared_cap": SharedCap(max_usd=70, quote="the shared cap is seventy dollars, $70")},  # not in the source
        {"shared_cap": SharedCap(max_usd=60, quote="effective on 2026-06-09 is $70")},  # another amount
        {"shared_cap": SharedCap(max_usd=70, quote="is $70")},  # too short to prove anything
        {"unit_values": [UnitValue(ad_id="ad_1", value_usd=25, quote=QUESTION)]},  # the other ad's value
        {"one_booking": OneBooking(quote="only a single placement may be booked")},
        {"exclusions": [Exclusion(row_id="R9", reason="x", quote=RULE)]},  # no such row
        {"exclusions": [Exclusion(row_id="R2", reason="x", quote=RULE)]},  # a limit on ad_1 says nothing about ad_2
        {"ranking": "custom"},
        {"ranking": "custom", "custom_order": ["R9"]},
    ],
)
def test_unsupported_terms_are_reported_and_ignored(evidence, fields):
    terms, problems = verify_terms(evidence, decide(**fields))
    assert problems
    assert (terms.shared_cap_usd, terms.unit_values, terms.one_booking, terms.excluded) == (None, {}, False, {})


def test_unit_values_do_not_apply_to_other_objectives():
    evidence = make_evidence(question=QUESTION)
    value = UnitValue(ad_id="ad_1", value_usd=22, quote="$22 per qualifying unit for ad_1")
    terms, problems = verify_terms(evidence, decide(unit_values=[value]))
    assert terms.unit_values == {}
    assert "net_value" in problems[0]
