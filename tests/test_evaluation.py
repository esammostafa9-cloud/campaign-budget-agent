"""The evaluator finds broken plans on its own, and reports verdicts and usage correctly."""

import json

import pytest
from conftest import FakeClient, completion, make_evidence

from campaign_agent import output
from campaign_agent.evaluation import report, usage
from campaign_agent.evaluation.checks import check_case, ranking_notes
from campaign_agent.evaluation.judge import JudgedCase, judge, summarise
from campaign_agent.evaluation.signed_terms import SignedTerms, read_terms, with_signed_values
from campaign_agent.planning.allocation import allocate
from campaign_agent.planning.row import build_row
from campaign_agent.planning.schemas import Explanation
from campaign_agent.planning.terms import Terms

NOTHING = Explanation(creative_recommendations=[], comparisons=[], evidence_refs=[], rationale="Cheapest first.")
CAPS = (
    "The shared cap published and effective on 2026-06-01 was $90. The shared cap published and effective on "
    "2026-06-09 is $70. The shared cap published and effective on 2026-06-20 is $95."
)


def planned(evidence, terms=None):
    return build_row(evidence, allocate(evidence, terms or Terms()), NOTHING)


def verdict(case_id, mark="PASS"):
    return {
        "case_id": case_id,
        "reason": "Clear | short.",
        "evidence": "pass",
        "reasoning": "pass",
        "decision": "pass",
        "verdict": mark,
    }


def test_our_own_plan_passes():
    evidence = make_evidence()
    assert check_case(evidence, read_terms(evidence), planned(evidence)) == []


def test_the_latest_shared_cap_in_effect_is_enforced():
    evidence = make_evidence(question=CAPS)
    terms = read_terms(evidence)
    assert terms.shared_cap_usd == 70
    assert "above the shared cap of $70" in check_case(evidence, terms, planned(evidence))[0]
    assert check_case(evidence, terms, planned(evidence, Terms(shared_cap_usd=70))) == []


def test_one_booking_means_one_whole_block():
    evidence = make_evidence(
        question="Book at most one complete block at its signed amount.",
        limits=[("ad_1", 90, "Signed."), ("ad_2", 30, "Signed.")],
        objective="max_confirmed_outcomes",
    )
    terms = read_terms(evidence)
    errors = " | ".join(check_case(evidence, terms, planned(evidence)))
    assert "only one whole booking" in errors
    assert "partial blocks" in errors
    assert check_case(evidence, terms, planned(evidence, Terms(one_booking=True))) == []


def test_signed_values_are_read_from_the_question_and_from_limits():
    question = (
        "The signed contribution terms published and effective on 2026-06-01 are $22 per qualifying unit for ad_1."
    )
    evidence = make_evidence(question=question, objective="net_value")
    terms = read_terms(evidence)
    assert terms.unit_values == {"ad_1": 22}
    priced = with_signed_values(evidence, terms)
    assert "funds nothing although" in " ".join(check_case(priced, terms, planned(evidence)))
    reason = "Signed account finance terms for this full $100 booking. Contribution is $9.40 per qualifying order."
    assert read_terms(make_evidence(limits=[("ad_2", 100, reason)])).unit_values == {"ad_2": 9.4}


def test_wrong_metrics_costs_and_missing_citations_are_found():
    evidence = make_evidence()
    row = planned(evidence)
    row["decision_metrics_json"][0]["primary"]["value"] = 4.2
    row["evidence_refs_json"] = [{"source_id": "case_1", "detail": "x"}]
    row["comparisons_json"] = [
        {"status": "proposed", "comparison_id": None, "estimated_cost_usd": 40, "fits_budget": True}
    ]
    errors = " | ".join(check_case(evidence, SignedTerms(), row))
    for message in ("primary.value is 4.2, the records give 5", "decision rule", "fits_budget", "outcome report"):
        assert message in errors


def test_a_better_ad_that_was_passed_over_is_pointed_out_to_the_judge():
    evidence = make_evidence()
    row = planned(evidence, Terms(excluded={"R2": "x"}))
    notes = ranking_notes(evidence, SignedTerms(), row)
    assert "ad_2 in scope_1 qualifies with a better cost_per_outcome (2)" in notes[0]
    summary = summarise(JudgedCase(evidence, SignedTerms(shared_cap_usd=70), row, notes))
    assert "NOTE: ad_2" in summary
    assert "at most $70" in summary
    assert "spend $50, outcomes 25" in summary


def test_the_judge_works_in_batches_and_survives_a_bad_one(make_llm):
    cases = [
        JudgedCase(evidence, SignedTerms(), planned(evidence), [])
        for evidence in (make_evidence(case_id=f"case_{n}") for n in (1, 2, 3))
    ]
    good = completion(json.dumps({"cases": [verdict("case_1"), verdict("case_2")]}))
    llm = make_llm(gemini=FakeClient(good, completion("no"), completion("no")))
    verdicts = judge(llm, cases, batch_size=2, workers=1, log=lambda message: None)
    assert set(verdicts) == {"case_1", "case_2"}


def test_the_report_combines_checks_judge_and_worked_plans(make_llm, tmp_path, monkeypatch):
    evidences = {f"case_{n}": make_evidence(case_id=f"case_{n}") for n in (1, 2, 3)}
    monkeypatch.setattr(report, "gather", lambda request: evidences[request.case_id])
    rows = [planned(evidence) for evidence in evidences.values()]
    output.write(rows, tmp_path / "worked.csv")
    rows[1]["unallocated_budget_usd"] = 7  # breaks the budget
    output.write(rows[:2], tmp_path / "output.csv")
    llm = make_llm(gemini=FakeClient(completion(json.dumps({"cases": [verdict("case_1", "PARTIAL")]}))))
    requests = [evidence.request for evidence in evidences.values()]
    result = report.evaluate(requests, tmp_path / "output.csv", llm, tmp_path / "worked.csv", log=lambda m: None)
    assert result.counts == {"PARTIAL": 1, "FAIL": 2}
    text = report.render(result, "output.csv", "judge-model")
    assert "| case_1 | PARTIAL |" in text
    assert "Clear / short." in text
    assert "no output row" in text
    assert "exact allocations 2/2" in text


def test_checks_can_run_without_a_model(tmp_path, monkeypatch):
    evidence = make_evidence()
    monkeypatch.setattr(report, "gather", lambda request: evidence)
    output.write([planned(evidence)], tmp_path / "output.csv")
    result = report.evaluate([evidence.request], tmp_path / "output.csv", llm=None, log=lambda message: None)
    assert result.counts == {report.CHECKS_ONLY: 1}


def test_usage_counts_real_calls_only():
    call = {"provider": "gemini", "model": "m", "cached": False, "purpose": "decide"}
    rows = [
        {**call, "prompt_tokens": 100, "completion_tokens": 20, "reasoning_tokens": 5, "cost_usd": 0.0},
        {**call, "prompt_tokens": 50, "completion_tokens": 10, "cost_usd": None},
        {**call, "cached": True},
    ]
    used = usage.summarise(rows)["gemini", "m"]
    assert (used.calls, used.cache_hits, used.tokens, used.calls_without_cost) == (2, 1, 185, 1)
    text = usage.render(rows, ["full"], requests=2)
    assert "| gemini | `m` | 2 | 1 | 150 | 35 | 185 | 0.0000 |" in text
    assert "| decide | 2 |" in text


@pytest.mark.dataset
def test_the_evaluator_reads_the_terms_of_every_known_family(requests_by_id, evidence_for):
    found = [read_terms(evidence_for(case_id)) for case_id in requests_by_id.scored]
    assert sum(terms.shared_cap_usd is not None for terms in found) == 18
    assert sum(bool(terms.unit_values) for terms in found) >= 16
    assert sum(terms.one_booking for terms in found) == 20
