"""Turning a ranking into whole dollars.

The model never sets an amount. Rows are ranked by a computed key, then filled in order, each up to the ad's
limit, what is left of its scope's cap, what is left of a shared cap, and the budget.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

from campaign_agent.data.evidence import Evidence, EvidenceRow
from campaign_agent.data.metrics import EPSILON, projected_outcomes, tidy
from campaign_agent.planning.terms import Terms


@dataclass(frozen=True)
class Projection:
    """What one whole booking should bring at the ad's historical rate."""

    price_usd: int
    outcomes: int
    net_value_usd: int | float | None


@dataclass
class Allocation:
    amounts: dict[str, int] = field(default_factory=dict)  # row id -> whole dollars, in funding order
    not_funded: dict[str, str] = field(default_factory=dict)  # qualifying row id -> why it got nothing
    filled: list[str] = field(default_factory=list)  # the limits that stopped a funded row from taking more
    projections: dict[str, Projection] = field(default_factory=dict)
    unallocated_usd: int | float = 0


def qualifying_rows(evidence: Evidence) -> list[EvidenceRow]:
    return [row for row in evidence.rows if row.not_qualified is None]


def _sort_key(evidence: Evidence, row: EvidenceRow, ranking: str) -> float:
    """Smaller is better."""
    value = float(row.primary.value or 0)
    if evidence.request.objective == "cost_per_outcome":
        return value  # cost per outcome and outcomes per dollar give the same order
    return -(value / float(row.spend_usd) if ranking == "per_dollar" and row.spend_usd else value)


def rank(evidence: Evidence, terms: Terms) -> list[EvidenceRow]:
    """Qualifying rows, best first. Ties go to the earlier row."""
    rows = [row for row in qualifying_rows(evidence) if row.row_id not in terms.excluded]
    if terms.ranking == "custom":
        by_id = {row.row_id: row for row in rows}
        return [by_id[row_id] for row_id in dict.fromkeys(terms.custom_order) if row_id in by_id]
    return sorted(rows, key=lambda row: (_sort_key(evidence, row, terms.ranking), row.number))


def allocate(evidence: Evidence, terms: Terms) -> Allocation:
    ranked = rank(evidence, terms)
    result = _book_one(evidence, terms, ranked) if terms.one_booking else _fill(evidence, terms, ranked)
    for row in qualifying_rows(evidence):
        if row.row_id in terms.excluded:
            result.not_funded[row.row_id] = f"excluded by an approval condition: {terms.excluded[row.row_id]}"
        elif row.row_id not in result.amounts and row.row_id not in result.not_funded:
            result.not_funded[row.row_id] = "left out of the order the question asks for"
    result.unallocated_usd = tidy(evidence.request.budget_usd - sum(result.amounts.values())) or 0
    return result


def _fill(evidence: Evidence, terms: Terms, ranked: list[EvidenceRow]) -> Allocation:
    result = Allocation()
    budget_left = evidence.request.budget_usd
    shared_left = terms.shared_cap_usd
    scope_used: Counter[str] = Counter()
    for row in ranked:
        room = {"the budget": budget_left}
        ad_cap, _ = evidence.ad_cap(row.ad_id, row.scope_id)
        if ad_cap is not None:
            room[f"the ${ad_cap:g} limit on {row.ad_id} in {row.scope_id}"] = ad_cap
        scope_cap = evidence.scope_cap(row.scope_id)
        if scope_cap is not None:
            room[f"the ${scope_cap:g} cap on {row.scope_id}"] = scope_cap - scope_used[row.scope_id]
        if shared_left is not None:
            room[f"the ${terms.shared_cap_usd:g} shared cap"] = shared_left
        tightest = min(room, key=lambda name: room[name])
        amount = math.floor(room[tightest] + EPSILON)
        if amount < 1:
            result.not_funded[row.row_id] = f"{tightest} is already used up"
            continue
        result.amounts[row.row_id] = amount
        if tightest != "the budget" and tightest not in result.filled:
            result.filled.append(tightest)
        budget_left -= amount
        scope_used[row.scope_id] += amount
        if shared_left is not None:
            shared_left -= amount
    return result


def project(evidence: Evidence, terms: Terms, row: EvidenceRow) -> Projection:
    """One whole booking at its signed price: the ad's own limit, or the full budget when none is quoted."""
    price, _ = evidence.ad_cap(row.ad_id, row.scope_id)
    price_usd = math.floor((price if price is not None else evidence.request.budget_usd) + EPSILON)
    outcomes = projected_outcomes(price_usd, float(row.spend_usd), row.outcomes or 0)
    value = terms.unit_values.get(row.ad_id, evidence.request.outcome_value_usd)
    net = None
    if evidence.request.objective == "net_value" and value is not None:
        net = tidy(outcomes * (value - (evidence.request.incentive_cost_usd or 0)) - price_usd)
    return Projection(price_usd, outcomes, net)


def _book_one(evidence: Evidence, terms: Terms, ranked: list[EvidenceRow]) -> Allocation:
    """Reserve at most one whole block, the one with the best projected result at its signed price."""
    result = Allocation(projections={row.row_id: project(evidence, terms, row) for row in ranked})
    objective, bookable = evidence.request.objective, []
    for row in ranked:
        projection = result.projections[row.row_id]
        ceilings = [evidence.request.budget_usd, evidence.scope_cap(row.scope_id), terms.shared_cap_usd]
        if any(ceiling is not None and projection.price_usd > ceiling + EPSILON for ceiling in ceilings):
            result.not_funded[row.row_id] = f"its ${projection.price_usd} block does not fit the money available"
        elif projection.outcomes < 1 or (projection.net_value_usd is not None and projection.net_value_usd <= 0):
            result.not_funded[row.row_id] = "its projected result is not positive"
        else:
            bookable.append(row)

    def score(row: EvidenceRow) -> float:
        projection = result.projections[row.row_id]
        if objective == "net_value":
            return float(projection.net_value_usd or 0)
        if objective == "cost_per_outcome":
            return -projection.price_usd / projection.outcomes
        return projection.outcomes

    if bookable:
        winner = bookable[0] if terms.ranking == "custom" else max(bookable, key=lambda row: (score(row), -row.number))
        result.amounts[winner.row_id] = result.projections[winner.row_id].price_usd
        result.filled.append("the one-booking rule")
        for row in bookable:
            if row is not winner:
                result.not_funded[row.row_id] = "only one whole booking is allowed and another projects a better result"
    return result
