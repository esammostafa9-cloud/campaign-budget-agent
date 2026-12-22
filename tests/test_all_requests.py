"""Every request in the dataset, without a model.

The evaluator's own reading of the signed terms stands in for the model's decision. This proves the Python half:
if the terms are read correctly, no plan breaks a rule. It says nothing about how well the model reads them.
"""

import pytest

from campaign_agent.evaluation.checks import check_case
from campaign_agent.evaluation.signed_terms import read_terms, with_signed_values
from campaign_agent.planning.allocation import allocate
from campaign_agent.planning.rendering import decision_view, explanation_view
from campaign_agent.planning.row import build_row
from campaign_agent.planning.schemas import Explanation
from campaign_agent.planning.terms import Terms

BLANK = Explanation(creative_recommendations=[], comparisons=[], evidence_refs=[], rationale="Best result first.")


@pytest.mark.dataset
@pytest.mark.parametrize("part", range(10))
def test_correctly_read_terms_always_give_a_valid_plan(part, requests_by_id, evidence_for):
    for case_id in list(requests_by_id.scored)[part::10]:
        evidence = evidence_for(case_id)
        signed = read_terms(evidence)
        terms = Terms(signed.shared_cap_usd, signed.unit_values, signed.one_booking)
        assert decision_view(evidence, {})
        evidence = with_signed_values(evidence, signed)
        allocation = allocate(evidence, terms)
        assert explanation_view(evidence, {}, terms, allocation)
        assert check_case(evidence, signed, build_row(evidence, allocation, BLANK)) == [], case_id
