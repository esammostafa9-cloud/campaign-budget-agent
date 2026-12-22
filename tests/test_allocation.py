"""Whole dollars, in rank order, within every limit. R1 is ad_1 ($5 per order), R2 is ad_2 ($2 per order)."""

import pytest
from conftest import make_evidence

from campaign_agent.planning.allocation import Projection, allocate, rank
from campaign_agent.planning.row import funding_sentence
from campaign_agent.planning.terms import Terms


def test_the_cheapest_outcome_is_funded_first():
    result = allocate(make_evidence(), Terms())
    assert result.amounts == {"R2": 100}
    assert result.not_funded == {"R1": "the budget is already used up"}
    assert result.unallocated_usd == 0


def test_every_kind_of_cap_binds_and_is_named():
    evidence = make_evidence(scopes={"scope_1": 60}, limits=[("ad_2", 40, "Current clearance.")])
    result = allocate(evidence, Terms())
    assert result.amounts == {"R2": 40, "R1": 20}
    assert result.unallocated_usd == 40
    assert "the $40 limit on ad_2 in scope_1 and the $60 cap on scope_1 are fully used" in funding_sentence(
        evidence, result
    )


def test_a_shared_cap_covers_all_ads_together():
    evidence = make_evidence(limits=[("ad_2", 40, "Current clearance.")])
    result = allocate(evidence, Terms(shared_cap_usd=70))
    assert result.amounts == {"R2": 40, "R1": 30}
    assert result.unallocated_usd == 30


def test_cents_in_a_budget_stay_unallocated():
    result = allocate(make_evidence(budget_usd=99.75), Terms())
    assert (result.amounts, result.unallocated_usd) == ({"R2": 99}, 0.75)


def test_unqualified_rows_never_get_money():
    evidence = make_evidence([("ad_1", "scope_1", 50, 10, None), ("ad_2", "scope_1", 50, 25, 11)])
    assert [row.not_qualified for row in evidence.rows] == [
        "secondary result is pending at the cutoff",
        "misses the secondary limit",
    ]
    result = allocate(evidence, Terms(ranking="custom", custom_order=["R1", "R2"]))
    assert (result.amounts, result.unallocated_usd) == ({}, 100)
    assert funding_sentence(evidence, result).startswith("Nothing is funded: no placement has a confirmed result")


def test_an_excluded_row_is_skipped_with_its_reason():
    result = allocate(make_evidence(), Terms(excluded={"R2": "it opens on a live performer"}))
    assert result.amounts == {"R1": 100}
    assert "live performer" in result.not_funded["R2"]


@pytest.mark.parametrize(
    ("ranking", "order", "expected"),
    [("objective", [], ["R1", "R2"]), ("per_dollar", [], ["R2", "R1"]), ("custom", ["R2"], ["R2"])],
)
def test_rankings(ranking, order, expected):
    # net value: R1 = 30 * $10 - $100 = $200 ($2 per dollar); R2 = 10 * $10 - $20 = $80 ($4 per dollar)
    deliveries = [("ad_1", "scope_1", 100, 30, 5), ("ad_2", "scope_1", 20, 10, 5)]
    evidence = make_evidence(deliveries, objective="net_value", outcome_value_usd=10.0)
    assert [row.row_id for row in rank(evidence, Terms(ranking=ranking, custom_order=order))] == expected


BLOCKS = [("ad_1", 90, "Signed block."), ("ad_2", 30, "Signed block.")]


def test_one_booking_takes_the_block_with_the_most_projected_outcomes():
    evidence = make_evidence(limits=BLOCKS, objective="max_confirmed_outcomes")
    result = allocate(evidence, Terms(one_booking=True))
    # ad_1: 90 * 10/50 = 18 orders. ad_2: 30 * 25/50 = 15 orders, although its history has more in total.
    assert result.projections == {"R1": Projection(90, 18, None), "R2": Projection(30, 15, None)}
    assert (result.amounts, result.unallocated_usd) == ({"R1": 90}, 10)


def test_a_block_that_does_not_fit_the_budget_is_not_booked_in_part():
    evidence = make_evidence(limits=BLOCKS, objective="max_confirmed_outcomes", budget_usd=80.0)
    result = allocate(evidence, Terms(one_booking=True))
    assert result.amounts == {"R2": 30}
    assert "does not fit" in result.not_funded["R1"]


@pytest.mark.parametrize(("value", "funded"), [(4.0, {}), (9.0, {"R2": 100})])
def test_a_booking_needs_a_positive_net_value(value, funded):
    terms = Terms(one_booking=True, unit_values={"ad_1": 1.0, "ad_2": value})
    evidence = make_evidence(objective="net_value", incentive_cost_usd=3.0)
    evidence = evidence.with_values({"ad_1": (1.0, 3.0), "ad_2": (value, 3.0)})
    result = allocate(evidence, terms)  # ad_2: 50 orders * (value - $3) - $100
    assert result.amounts == funded


def test_signed_values_make_a_row_without_a_value_qualify():
    evidence = make_evidence(objective="net_value")
    assert {row.not_qualified for row in evidence.rows} == {"primary result is unavailable at the cutoff"}
    priced = evidence.with_values({"ad_1": (20.0, 0.0), "ad_2": (3.0, 0.0)})
    assert [row.primary.value for row in priced.rows] == [150, 25]
    assert allocate(priced, Terms()).amounts == {"R1": 100}
