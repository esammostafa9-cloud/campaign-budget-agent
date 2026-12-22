"""The evidence table reproduces the worked plans and never sees past the cutoff."""

import pytest
from conftest import DATASET, sample_ids

from campaign_agent import output
from campaign_agent.data.metrics import meets_limit, primary_value, projected_outcomes, tidy
from campaign_agent.evaluation.checks import METRIC_FIELDS, _same
from campaign_agent.evaluation.report import funded
from campaign_agent.planning.allocation import allocate
from campaign_agent.planning.rendering import explanation_view
from campaign_agent.planning.terms import Terms
from campaign_agent.planning.verification import check_row

SAMPLES = sample_ids()


@pytest.fixture(scope="session")
def worked():
    return output.read(DATASET / "sample_output.csv")[1]


@pytest.mark.dataset
@pytest.mark.parametrize("case_id", SAMPLES)
def test_metrics_match_the_worked_plan(case_id, evidence_for, worked):
    evidence = evidence_for(case_id, samples=True)
    metrics = worked[case_id]["decision_metrics_json"]
    assert {(m["ad_variant_id"], m["scope"]["scope_id"]) for m in metrics} == {r.key for r in evidence.eligible_rows}
    for metric in metrics:
        row = evidence.row(metric["ad_variant_id"], metric["scope"]["scope_id"])
        for part, fields in METRIC_FIELDS.items():
            for name in fields:
                assert _same(metric[part][name], getattr(getattr(row, part), name)), (row.key, part, name)


@pytest.mark.dataset
@pytest.mark.parametrize("case_id", SAMPLES)
def test_worked_plans_pass_our_hard_rules(case_id, evidence_for, worked):
    assert check_row(evidence_for(case_id, samples=True), worked[case_id]) == []


@pytest.mark.dataset
def test_a_peer_ad_is_context_and_can_never_be_funded(evidence_for):
    evidence = evidence_for("case_33", samples=True)  # the client asks about a peer that ran in another placement
    (peer,) = [d for d in evidence.peer_deliveries if d["delivery_id"] == "delivery_736"]
    assert "delivery_736" in evidence.source_ids
    assert all(row.ad_id != peer["ad_id"] for row in evidence.rows)
    view = explanation_view(evidence, {}, Terms(), allocate(evidence, Terms()))
    assert "delivery_736 ad_91 in scope_273" in view
    assert "not a benchmark" in view


@pytest.mark.dataset
def test_the_client_objective_alone_reproduces_the_worked_allocations(evidence_for, worked):
    exact = 0
    for case_id in SAMPLES:
        evidence = evidence_for(case_id, samples=True)
        rows = {row.row_id: row.key for row in evidence.rows}
        ours = {rows[row_id]: amount for row_id, amount in allocate(evidence, Terms()).amounts.items()}
        exact += ours == funded(worked[case_id])
    assert exact >= 36  # one worked plan asks for a ranking per dollar


@pytest.mark.dataset
def test_nothing_after_the_cutoff_is_retrieved(requests_by_id, evidence_for):
    for case_id in list(requests_by_id.scored)[::25]:
        evidence = evidence_for(case_id)
        as_of = evidence.request.as_of
        assert all(d["delivery_date"] <= as_of for d in [*evidence.deliveries.values(), *evidence.peer_deliveries])
        assert all(r["reported_on"] <= as_of for d in evidence.peer_deliveries for r in d["outcomes"])
        assert all(limit["effective_on"] <= as_of for limit in evidence.limits)
        reports = [*evidence.outcome_reports, *evidence.secondary_reports, *evidence.limits, *evidence.ab_tests]
        assert all(report["reported_on"] <= as_of for report in reports)


@pytest.mark.parametrize(
    ("objective", "outcomes", "expected"),
    [
        ("cost_per_outcome", 8, 9.5),
        ("cost_per_outcome", 0, None),
        ("cost_per_outcome", None, None),
        ("max_confirmed_outcomes", 8, 8),
        ("net_value", 8, 116.0),
    ],
)
def test_primary_metric(objective, outcomes, expected):
    assert primary_value(objective, 76, outcomes, value_usd=26, incentive_usd=2) == expected


def test_metric_helpers():
    assert primary_value("net_value", 76, 8, None, None) is None
    with pytest.raises(ValueError, match="unknown objective"):
        primary_value("reach", 1, 1, None, None)
    assert (meets_limit(10, "<=", 10), meets_limit(9.9, ">=", 10), meets_limit(None, "<=", 1)) == (True, False, None)
    assert projected_outcomes(150, 1453.08, 108) == 11
    assert (tidy(4.0), tidy(4.126), tidy(None)) == (4, 4.13, None)
