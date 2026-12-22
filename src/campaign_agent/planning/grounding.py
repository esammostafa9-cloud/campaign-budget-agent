"""Finding figures and ids in the model's text that are not in the evidence it was given."""

from __future__ import annotations

import re

from campaign_agent.planning.schemas import Explanation

_FIGURE = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?\s?%")
_ID = re.compile(r"\b(?:ad|scope|campaign|delivery|arm|ab-test|ad-limit|[a-z]+-report)_\d+\b")
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _value(text: str) -> float:
    match = _NUMBER.search(text)
    return float(match.group().replace(",", "")) if match else 0.0


def unsupported_claims(explanation: Explanation, context: str) -> list[str]:
    """Dollar amounts, percentages and record ids the model wrote that the evidence does not contain.

    Values it proposes itself (a test price, a decision rule's threshold) are not claims, so only the rationale,
    the findings and the evidence details are read.
    """
    known = {_value(number) for number in _NUMBER.findall(context)}
    texts = [explanation.rationale, *(ref.detail for ref in explanation.evidence_refs)]
    texts += [item.finding for item in explanation.comparisons if item.finding]
    found: dict[str, None] = {}
    for text in texts:
        for figure in _FIGURE.findall(text):
            value = _value(figure)
            if not any(abs(value - k) < 0.0051 or (value == round(value) and round(k) == value) for k in known):
                found[figure.strip()] = None
        for source in _ID.findall(text):
            if source not in context:
                found[source] = None
    return list(found)
