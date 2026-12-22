"""A second, separate reading of the booking terms, used only to check the agent.

The agent finds terms with a language model, so the evaluator must not trust the same reading. These patterns
are written for this dataset's wording. They would miss a rule phrased in a new way, which is why the agent does
not use them, but where they match they are exact.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from campaign_agent.data.evidence import Evidence

_SHARED_CAP = re.compile(r"shared cap published and effective on (\d{4}-\d\d-\d\d) (?:is|was) \$(\d+(?:\.\d+)?)", re.I)
_VALUE_IN_QUESTION = re.compile(r"\$(\d+(?:\.\d+)?)(?: per qualifying unit)? for (ad_\d+)")
_VALUE_IN_LIMIT = re.compile(r"Signed account finance terms .*?Contribution is \$(\d+(?:\.\d+)?) per qualifying order")
_ONE_BOOKING = re.compile(
    r"at most one complete block|reservations are full-budget alternatives\. use at most one", re.IGNORECASE
)


@dataclass(frozen=True)
class SignedTerms:
    shared_cap_usd: float | None = None
    unit_values: dict[str, float] = field(default_factory=dict)
    one_booking: bool = False


def read_terms(evidence: Evidence) -> SignedTerms:
    question, as_of = evidence.request.question, evidence.request.as_of
    caps = sorted((date, float(amount)) for date, amount in _SHARED_CAP.findall(question) if date <= as_of)
    values: dict[str, float] = {}
    if "signed contribution terms published and effective" in question:
        values = {ad_id: float(amount) for amount, ad_id in _VALUE_IN_QUESTION.findall(question)}
    for limit in evidence.limits:
        match = _VALUE_IN_LIMIT.search(limit["reason"] or "")
        if match:
            values[limit["ad_id"]] = float(match.group(1))
    return SignedTerms(caps[-1][1] if caps else None, values, bool(_ONE_BOOKING.search(question)))


def with_signed_values(evidence: Evidence, terms: SignedTerms) -> Evidence:
    if not terms.unit_values or evidence.request.objective != "net_value":
        return evidence
    incentive = evidence.request.incentive_cost_usd or 0.0
    return evidence.with_values({ad: (value, incentive) for ad, value in terms.unit_values.items()})
