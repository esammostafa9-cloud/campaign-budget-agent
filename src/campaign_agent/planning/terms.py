"""Booking terms found by the model, checked against the source text before they may move any money.

Some requests carry rules that no database column holds: a cap shared by two ads, a signed value per order,
"at most one complete block", a sign-off that only one creative meets. The model reads them and returns the
exact words. A term counts only if those words are really in the question or in a limit that applies to the
ad, and if the amount is in them. Anything else is reported back to the model once, then ignored.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from campaign_agent.data.evidence import Evidence
from campaign_agent.data.metrics import EPSILON
from campaign_agent.planning.schemas import Decision

MIN_QUOTE = 12  # characters; shorter quotes prove nothing
_AMOUNT = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)")


@dataclass(frozen=True)
class Terms:
    shared_cap_usd: float | None = None
    unit_values: dict[str, float] = field(default_factory=dict)  # ad id -> value per outcome
    one_booking: bool = False
    excluded: dict[str, str] = field(default_factory=dict)  # row id -> reason
    ranking: str = "objective"
    custom_order: list[str] = field(default_factory=list)


def _plain(text: str) -> str:
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return " ".join(text.lower().split()).strip(" .\"'")


def _quoted(quote: str, sources: list[str]) -> bool:
    needle = _plain(quote)
    return len(needle) >= MIN_QUOTE and any(needle in _plain(source) for source in sources)


def _amounts(text: str) -> list[float]:
    return [float(amount.replace(",", "")) for amount in _AMOUNT.findall(text)]


def _has_amount(amount: float, text: str) -> bool:
    return any(abs(amount - found) < EPSILON for found in _amounts(text))


def _value_for_ad(ad_id: str, quote: str) -> float | None:
    """The amount tied to this ad when one sentence prices several: '$22 per unit for ad_1 and $25 for ad_2'."""
    match = re.search(rf"\$\s?(\d[\d,]*(?:\.\d+)?)[^$]*?\b{re.escape(ad_id)}\b", quote)
    return float(match.group(1).replace(",", "")) if match else None


def verify_terms(evidence: Evidence, decision: Decision) -> tuple[Terms, list[str]]:
    """The terms that hold up against the source text, and a problem report for the rest."""
    question = evidence.request.question
    problems: list[str] = []

    def limits(ad_id: str | None = None) -> list[str]:
        return [limit["reason"] or "" for limit in evidence.limits if ad_id in (None, limit["ad_id"])]

    shared_cap = None
    if decision.shared_cap:
        cap = decision.shared_cap
        if _quoted(cap.quote, [question, *limits()]) and _has_amount(cap.max_usd, cap.quote):
            shared_cap = cap.max_usd
        else:
            problems.append(f"shared_cap ${cap.max_usd:g}: the quote is not in the evidence or lacks the amount")

    values: dict[str, float] = {}
    for item in decision.unit_values:
        tied = _value_for_ad(item.ad_id, item.quote)
        if (
            _quoted(item.quote, [question, *limits(item.ad_id)])
            and _has_amount(item.value_usd, item.quote)
            and (tied is None or abs(tied - item.value_usd) < EPSILON)
        ):
            values[item.ad_id] = item.value_usd
        else:
            problems.append(f"unit value ${item.value_usd:g} for {item.ad_id}: not what the quoted source says")
    if values and evidence.request.objective != "net_value":
        problems.append("unit_values only apply when the objective is net_value")
        values = {}

    one_booking = decision.one_booking is not None
    if decision.one_booking and not _quoted(decision.one_booking.quote, [question, *limits()]):
        problems.append("one_booking: the quote is not in the evidence")
        one_booking = False

    excluded: dict[str, str] = {}
    rows = {row.row_id: row for row in evidence.rows}
    for exclusion in decision.exclusions:
        row = rows.get(exclusion.row_id)
        if row is None:
            problems.append(f"exclusion of {exclusion.row_id}: no such row")
        elif not _quoted(exclusion.quote, [question, *limits(row.ad_id)]):
            problems.append(f"exclusion of {exclusion.row_id}: the quoted condition is not in the evidence")
        else:
            excluded[exclusion.row_id] = exclusion.reason

    unknown = [row_id for row_id in decision.custom_order if row_id not in rows]
    if unknown:
        problems.append(f"custom_order lists unknown rows: {unknown}")
    if decision.ranking == "custom" and not decision.custom_order:
        problems.append("ranking is custom but custom_order is empty")
    ranking = "objective" if decision.ranking == "custom" and not decision.custom_order else decision.ranking
    order = [row_id for row_id in decision.custom_order if row_id in rows]
    return Terms(shared_cap, values, one_booking, excluded, ranking, order), problems
