"""The hard rules, checked again on the finished row.

The planner runs this before writing and the evaluator runs it on the CSV, so a row that breaks an eligibility,
budget, limit or cutoff rule is never written and never passes.
"""

from __future__ import annotations

from collections import Counter

from campaign_agent.data.evidence import Evidence
from campaign_agent.data.metrics import EPSILON


def check_row(evidence: Evidence, row: dict) -> list[str]:
    return [
        *_check_allocations(evidence, row["allocations_json"]),
        *_check_budget(evidence, row),
        *_check_sources(evidence, row),
    ]


def _check_allocations(evidence: Evidence, allocations: list[dict]) -> list[str]:
    errors: list[str] = []
    per_scope: Counter[str] = Counter()
    seen: set[tuple[str, str]] = set()
    for item in allocations:
        ad_id, scope_id, amount = item["ad_variant_id"], item["scope"]["scope_id"], item["allocation_usd"]
        name = f"allocation to {ad_id} in {scope_id}"
        if (ad_id, scope_id) in seen:
            errors.append(f"{name} is listed twice")
        seen.add((ad_id, scope_id))
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            errors.append(f"{name} is not a positive whole-dollar amount")
        row = evidence.row(ad_id, scope_id)
        reason = row.not_qualified if row else evidence.not_fundable(ad_id, scope_id) or "no evidence by the cutoff"
        if reason:
            errors.append(f"{name}: {reason}")
        ad_cap, limit_id = evidence.ad_cap(ad_id, scope_id)
        if ad_cap is not None and amount > ad_cap + EPSILON:
            errors.append(f"{name} exceeds the ${ad_cap:g} cap of {limit_id}")
        per_scope[scope_id] += amount
    for scope_id, total in per_scope.items():
        cap = evidence.scope_cap(scope_id)
        if cap is not None and total > cap + EPSILON:
            errors.append(f"{scope_id} gets ${total}, above its ${cap:g} cap")
    return errors


def _check_budget(evidence: Evidence, row: dict) -> list[str]:
    left = row["unallocated_budget_usd"]
    total = sum(item["allocation_usd"] for item in row["allocations_json"]) + left
    errors = []
    if abs(total - evidence.request.budget_usd) > EPSILON:
        errors.append(f"allocations + unallocated = {total:g}, but the budget is {evidence.request.budget_usd:g}")
    if left < 0:
        errors.append("the unallocated budget is negative")
    return errors


def _check_sources(evidence: Evidence, row: dict) -> list[str]:
    cited = {ref["source_id"] for ref in row["evidence_refs_json"]}
    cited |= {rec["source_id"] for rec in row["creative_recommendations_json"] if rec.get("source_id")}
    cited |= {c.get("comparison_id") for c in row["comparisons_json"] if c.get("status") == "analyzed"}
    unknown = sorted(str(source) for source in cited - evidence.source_ids)
    return [f"cites sources not on record by the cutoff: {unknown}"] if unknown else []
