"""The whole flow for one case, with scripted model replies: decide, allocate, explain, check."""

import json

import pytest
from conftest import TWO_ADS, FakeClient, FakeTools, completion, make_evidence, make_request

from campaign_agent.data.evidence import gather
from campaign_agent.planning import planner as planner_module
from campaign_agent.planning.grounding import unsupported_claims
from campaign_agent.planning.planner import Planner, UnsafePlan
from campaign_agent.planning.schemas import EvidenceRef, Explanation
from campaign_agent.planning.verification import check_row

DECISION = {
    "reasoning": "Cheapest first.",
    "shared_cap": None,
    "unit_values": [],
    "one_booking": None,
    "exclusions": [],
    "ranking": "objective",
    "custom_order": [],
}
PROPOSED = {
    "status": "proposed",
    "comparison_id": "made-up",
    "arms": ["current", "new opening"],
    "varied": ["opening"],
    "held_fixed": ["audience", " "],
    "finding": None,
    "decision_rule": "Switch if cheaper.",
    "estimated_cost_usd": 48,
    "fits_deadline": None,
    "timing_note": None,
}
EXPLANATION = {
    "creative_recommendations": [
        {
            "ad_variant_id": "ad_99",
            "element": "x",
            "proposed_change": "x",
            "reference": None,
            "reason": "x",
            "source_id": None,
        }
    ],
    "comparisons": [PROPOSED, {**PROPOSED, "status": "analyzed", "comparison_id": "ab-test_9"}],
    "evidence_refs": [{"source_id": "outcome-report_2", "detail": "ad_2 cost $2 per order."}],
    "rationale": "R2 is the cheapest at $2 per order.",
}


@pytest.fixture
def plan(make_llm, monkeypatch):
    """plan(replies, limits=..., **request) -> (planned case, the requests sent to the model)"""

    def run(replies, limits=(), **request):
        monkeypatch.setattr(planner_module, "gather", lambda r: gather(r, FakeTools(TWO_ADS, limits=limits)))
        client = FakeClient(*[completion(json.dumps(reply)) for reply in replies])
        case = Planner(make_llm(gemini=client)).plan(make_request(**request))
        return case, [r["messages"][-1]["content"] for r in client.requests]

    return run


def test_a_case_from_question_to_checked_row(plan):
    case, prompts = plan([DECISION, EXPLANATION], limits=[("ad_2", 60, "Current clearance."), ("ad_1", 10, "Backup.")])
    row = case.row
    assert [(a["ad_variant_id"], a["allocation_usd"]) for a in row["allocations_json"]] == [("ad_2", 60), ("ad_1", 10)]
    assert row["unallocated_budget_usd"] == 30
    assert "FUNDED ad_2 in Market 1 (scope_1): $60" in prompts[1]  # the write-up starts from the final amounts
    assert "LEFT UNALLOCATED: $30" in prompts[1]
    assert row["rationale"].startswith("Funded: ad_2 in Market 1 (scope_1) $60 (cost per outcome $2.00")
    assert row["rationale"].endswith("ad_2 in scope_1 is the cheapest at $2 per order.")  # R2 was replaced
    assert row["creative_recommendations_json"] == []  # ad_99 does not exist
    (test,) = row["comparisons_json"]  # the analysed comparison does not exist either
    assert (test["comparison_id"], test["held_fixed"], test["fits_budget"]) == (None, ["audience"], False)
    cited = {ref["source_id"] for ref in row["evidence_refs_json"]}
    assert {"case_1", "outcome-report_1", "outcome-report_2", "secondary-report_2", "ad-limit_1"} <= cited
    assert [step["step"] for step in case.trace["steps"]] == ["decide", "explain"]


def test_an_unproven_term_goes_back_once_then_is_ignored(plan):
    invented = {**DECISION, "shared_cap": {"max_usd": 20, "quote": "a shared cap of $20 applies"}}
    case, prompts = plan([invented, invented, EXPLANATION])
    assert "shared_cap $20" in prompts[1]
    assert case.row["unallocated_budget_usd"] == 0
    assert case.trace["terms"]["shared_cap_usd"] is None
    assert case.trace["steps"][1]["ignored"]


def test_a_signed_value_from_the_question_prices_the_rows(plan):
    quote = "worth $12 per order for ad_1"
    decision = {**DECISION, "unit_values": [{"ad_id": "ad_1", "value_usd": 12, "quote": quote}]}
    explanation = {**EXPLANATION, "rationale": "ad_1 is the only ad with signed terms.", "evidence_refs": []}
    case, prompts = plan([decision, explanation], question=f"Orders are {quote}.", objective="net_value")
    assert "ROWS THAT NEED A SIGNED VALUE PER OUTCOME TO QUALIFY: R1, R2" in prompts[0]
    assert [a["ad_variant_id"] for a in case.row["allocations_json"]] == ["ad_1"]
    assert case.row["decision_metrics_json"][0]["primary"]["value"] == 70


def test_invented_figures_go_back_once(plan):
    invented = {**EXPLANATION, "rationale": "ad_2 costs $64.16 per order."}
    case, prompts = plan([DECISION, invented, EXPLANATION])
    assert "$64.16" in prompts[2]
    assert "$64.16" not in case.row["rationale"]


def test_a_row_that_breaks_a_rule_is_never_returned(plan, monkeypatch):
    monkeypatch.setattr(planner_module, "check_row", lambda evidence, row: ["over the cap"])
    with pytest.raises(UnsafePlan, match="over the cap"):
        plan([DECISION, EXPLANATION])


def test_claims_are_compared_with_the_evidence():
    explanation = Explanation(
        creative_recommendations=[],
        comparisons=[],
        evidence_refs=[EvidenceRef(source_id="x", detail="7.41% returns against $1,453.08 of spend")],
        rationale="ad_2 costs $2.5 per order, not $64.16, says outcome-report_77. About 7% came back.",
    )
    context = "ad_2 cost_per_outcome 2.5 return rate 7.41% spend $1453.08"
    assert unsupported_claims(explanation, context) == ["$64.16", "outcome-report_77"]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"allocation_usd": 101}, "budget is 100"),
        ({"allocation_usd": 9.5}, "whole-dollar"),
        ({"allocation_usd": 90}, "exceeds the $80 cap of ad-limit_1"),
        ({"ad_variant_id": "ad_3"}, "no evidence by the cutoff"),
        ({"ad_variant_id": "ad_7"}, "ad_7 is not a known ad"),
        ({"scope": {"scope_id": "scope_9"}}, "scope_9 is not a scope"),
    ],
)
def test_the_hard_rules_catch_a_bad_allocation(change, message):
    evidence = make_evidence(limits=[("ad_2", 80, "Current clearance.")])
    item = {"ad_variant_id": "ad_2", "scope": {"scope_id": "scope_1"}, "allocation_usd": 80, **change}
    row = {
        "allocations_json": [item],
        "unallocated_budget_usd": 20,
        "evidence_refs_json": [],
        "creative_recommendations_json": [],
        "comparisons_json": [],
    }
    assert any(message in error for error in check_row(evidence, row))


def test_the_hard_rules_catch_shared_caps_duplicates_and_unknown_sources():
    evidence = make_evidence(scopes={"scope_1": 60})
    item = {"ad_variant_id": "ad_2", "scope": {"scope_id": "scope_1"}, "allocation_usd": 50}
    row = {
        "allocations_json": [item, item],
        "unallocated_budget_usd": 0,
        "evidence_refs_json": [{"source_id": "secondary-report_99", "detail": "reported after the cutoff"}],
        "creative_recommendations_json": [],
        "comparisons_json": [],
    }
    errors = " | ".join(check_row(evidence, row))
    for message in ("listed twice", "above its $60 cap", "secondary-report_99"):
        assert message in errors
