"""Deterministic checks of one output row, recomputed from the dataset without looking at the agent's trace."""

from __future__ import annotations

from campaign_agent import output
from campaign_agent.data.evidence import Evidence
from campaign_agent.data.metrics import EPSILON
from campaign_agent.evaluation.signed_terms import SignedTerms
from campaign_agent.planning.allocation import qualifying_rows
from campaign_agent.planning.verification import check_row

TOLERANCE = 0.011  # both sides are rounded to cents
METRIC_FIELDS = {"primary": ("value", "status"), "secondary": ("value", "status", "meets_limit")}


def check_case(evidence: Evidence, terms: SignedTerms, row: dict) -> list[str]:
    errors = output.validate(row)
    if errors:
        return errors
    return [
        *check_row(evidence, row),
        *_check_terms(evidence, terms, row),
        *_check_metrics(evidence, row),
        *_check_comparisons(row),
        *_check_citations(evidence, row),
    ]


def _check_terms(evidence: Evidence, terms: SignedTerms, row: dict) -> list[str]:
    """Rules that only the request text or the signed limits state."""
    allocations, errors = row["allocations_json"], []
    total = sum(item["allocation_usd"] for item in allocations)
    if terms.shared_cap_usd is not None and total > terms.shared_cap_usd + EPSILON:
        errors.append(f"allocates ${total}, above the shared cap of ${terms.shared_cap_usd:g}")
    if terms.one_booking:
        if len(allocations) > 1:
            errors.append("splits the budget although only one whole booking is allowed")
        for item in allocations:
            price, _ = evidence.ad_cap(item["ad_variant_id"], item["scope"]["scope_id"])
            if price is not None and item["allocation_usd"] != price:
                errors.append(f"books ${item['allocation_usd']} of a ${price:g} block; partial blocks are not allowed")
    if terms.unit_values and not allocations:
        profitable = [r for r in qualifying_rows(evidence) if (r.primary.value or 0) > 0]
        if profitable and not terms.one_booking:
            errors.append("funds nothing although the signed terms make a qualifying ad profitable")
    return errors


def _same(ours, theirs) -> bool:
    if isinstance(ours, bool) or isinstance(theirs, bool):
        return ours is theirs
    if isinstance(ours, (int, float)) and isinstance(theirs, (int, float)):
        return abs(ours - theirs) < TOLERANCE
    return ours == theirs


def _check_metrics(evidence: Evidence, row: dict) -> list[str]:
    errors = []
    for metric in row["decision_metrics_json"]:
        ad_id, scope_id = metric["ad_variant_id"], metric["scope"]["scope_id"]
        record = evidence.row(ad_id, scope_id)
        if record is None:
            errors.append(f"reports a metric for {ad_id} in {scope_id}, which has no records by the cutoff")
            continue
        for part, fields in METRIC_FIELDS.items():
            for name in fields:
                reported, expected = metric[part].get(name), getattr(getattr(record, part), name)
                if not _same(reported, expected):
                    errors.append(f"{ad_id} in {scope_id}: {part}.{name} is {reported}, the records give {expected}")
    return errors


def _check_comparisons(row: dict) -> list[str]:
    errors = []
    for item in row["comparisons_json"]:
        if item.get("status") == "proposed" and not item.get("decision_rule"):
            errors.append("proposes a test without a decision rule")
        if item.get("status") == "analyzed" and not item.get("finding"):
            errors.append(f"analyses {item.get('comparison_id')} without a finding")
        cost, fits = item.get("estimated_cost_usd"), item.get("fits_budget")
        if cost is not None and fits is not None and fits != (cost <= row["unallocated_budget_usd"] + EPSILON):
            errors.append("fits_budget contradicts the test cost and the money left")
    return errors


def _check_citations(evidence: Evidence, row: dict) -> list[str]:
    cited = {ref["source_id"] for ref in row["evidence_refs_json"]}
    errors = []
    for item in row["allocations_json"]:
        record = evidence.row(item["ad_variant_id"], item["scope"]["scope_id"])
        if record and not cited & set(record.outcome_refs):
            errors.append(f"funds {record.ad_id} in {record.scope_id} without citing its outcome report")
    return errors


def ranking_notes(evidence: Evidence, terms: SignedTerms, row: dict) -> list[str]:
    """Better-looking qualifying rows that got nothing while a worse one was funded.

    Not an error by itself, because an approval condition or the question can justify it. The judge is told, so
    that an unexplained one is caught.
    """
    if terms.one_booking:
        return []
    funded = {(i["ad_variant_id"], i["scope"]["scope_id"]) for i in row["allocations_json"]}
    sign = 1 if evidence.request.objective == "cost_per_outcome" else -1
    rows = qualifying_rows(evidence)
    paid = [sign * float(r.primary.value or 0) for r in rows if r.key in funded]
    return [
        f"{r.ad_id} in {r.scope_id} qualifies with a better {r.primary.name} ({r.primary.value}) than a funded row "
        "but got no money"
        for r in rows
        if r.key not in funded and paid and sign * float(r.primary.value or 0) < max(paid) - EPSILON
    ]
