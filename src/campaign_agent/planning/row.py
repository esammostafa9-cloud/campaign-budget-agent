"""One output row from an allocation and its explanation. Python fills in every number and drops bad citations."""

from __future__ import annotations

import re
from dataclasses import asdict

from campaign_agent.data.evidence import Evidence, EvidenceRow
from campaign_agent.data.metrics import EPSILON
from campaign_agent.planning.allocation import Allocation
from campaign_agent.planning.rendering import leftover_reason, place
from campaign_agent.planning.schemas import Comparison, CreativeRecommendation, Explanation

_ROW_ID = re.compile(r"\bR\d+\b")
SECONDARY_FIELDS = ("name", "value", "unit", "status", "operator", "limit", "meets_limit")


def build_row(evidence: Evidence, allocation: Allocation, explanation: Explanation) -> dict:
    rows = {row.row_id: row for row in evidence.rows}
    funded = [(rows[row_id], amount) for row_id, amount in allocation.amounts.items()]
    recommendations = [_recommendation(evidence, r) for r in explanation.creative_recommendations]
    comparisons = [_comparison(evidence, allocation, c) for c in explanation.comparisons]
    text = f"{funding_sentence(evidence, allocation)} {' '.join(explanation.rationale.split())}"
    row = {
        "case_id": evidence.request.case_id,
        "allocations_json": [
            {"ad_variant_id": row.ad_id, "scope": {"scope_id": row.scope_id}, "allocation_usd": amount}
            for row, amount in funded
        ],
        "unallocated_budget_usd": allocation.unallocated_usd,
        "decision_metrics_json": [_metric(row) for row in evidence.eligible_rows],
        "creative_recommendations_json": [r for r in recommendations if r],
        "comparisons_json": [c for c in comparisons if c],
        "evidence_refs_json": _references(evidence, explanation, [row for row, _ in funded]),
        "rationale": text,
    }
    return _name_rows(row, rows)


def _name_rows(value, rows: dict[str, EvidenceRow]):
    """Row ids are internal to the prompt. If the model writes one in its text, show the ad and scope instead."""
    if isinstance(value, str):

        def name(match: re.Match) -> str:
            row = rows.get(match.group())
            return f"{row.ad_id} in {row.scope_id}" if row else match.group()

        return _ROW_ID.sub(name, value)
    if isinstance(value, dict):
        return {key: _name_rows(item, rows) for key, item in value.items()}
    if isinstance(value, list):
        return [_name_rows(item, rows) for item in value]
    return value


def _metric(row: EvidenceRow) -> dict:
    secondary = asdict(row.secondary)
    return {
        "ad_variant_id": row.ad_id,
        "scope": {"scope_id": row.scope_id},
        "spend_usd": row.spend_usd,
        "qualifying_outcomes": row.outcomes,
        "primary": {
            "name": row.primary.name,
            "value": row.primary.value,
            "unit": row.primary.unit,
            "status": row.primary.status,
        },
        "secondary": {key: secondary[key] for key in SECONDARY_FIELDS},
    }


def _recommendation(evidence: Evidence, item: CreativeRecommendation) -> dict | None:
    if item.ad_variant_id is not None and item.ad_variant_id not in evidence.ads:
        return None
    record = item.model_dump()
    if record["source_id"] not in evidence.source_ids:
        record["source_id"] = None
    return {key: value for key, value in record.items() if value is not None or key == "ad_variant_id"}


def _comparison(evidence: Evidence, allocation: Allocation, item: Comparison) -> dict | None:
    record = item.model_dump()
    if item.status == "analyzed":
        arms = [arm["arm_id"] for arm in evidence.ab_tests if arm["comparison_id"] == item.comparison_id]
        if not arms:
            return None
        record["arms"] = arms
    else:
        record["comparison_id"] = None
    if item.estimated_cost_usd is not None:
        record["available_for_test_usd"] = allocation.unallocated_usd
        record["fits_budget"] = item.estimated_cost_usd <= allocation.unallocated_usd + EPSILON
    for key in ("arms", "varied", "held_fixed"):
        record[key] = [text for text in record[key] if str(text).strip()]
    return {key: value for key, value in record.items() if value is not None or key == "comparison_id"}


def _references(evidence: Evidence, explanation: Explanation, funded: list[EvidenceRow]) -> list[dict]:
    """The model's citations that exist, plus the request itself and the records behind every funded row."""
    r = evidence.request
    details = {
        r.case_id: f"Budget ${r.budget_usd:g}, cutoff {r.as_of}, {r.secondary_metric} {r.secondary_operator} "
        f"{r.secondary_limit_pct:g}%."
    }
    for ref in explanation.evidence_refs:
        if ref.source_id in evidence.source_ids:
            details.setdefault(ref.source_id, ref.detail)
    for row in funded:
        name = f"{row.ad_id} in {row.scope_id}"
        for source in row.outcome_refs:
            details.setdefault(source, f"{name}: {row.outcomes} qualifying outcomes on ${row.spend_usd:g}.")
        for source in row.secondary_refs:
            rate = f"{row.secondary.name} {row.secondary.value}% ({row.secondary.counts})"
            details.setdefault(source, f"{name}: {rate}.")
        for source in row.cap_refs:
            details.setdefault(source, f"{name}: spend capped at ${row.cap_usd:g}.")
    return [{"source_id": source, "detail": detail} for source, detail in details.items()]


def _figure(value: float | None, unit: str) -> str:
    if value is None:
        return "n/a"
    return {"USD": f"${value:,.2f}", "percent": f"{value:g}%"}.get(unit, f"{value:g}")


def funding_sentence(evidence: Evidence, allocation: Allocation) -> str:
    """The funded amounts and the reason for any leftover, written by Python so they always match the plan."""
    left = allocation.unallocated_usd
    if not allocation.amounts:
        return f"Nothing is funded: {leftover_reason(allocation)}, so all ${left:g} stays unallocated."
    rows, parts = {row.row_id: row for row in evidence.rows}, []
    for row_id, amount in allocation.amounts.items():
        row = rows[row_id]
        facts = [f"{row.primary.name.replace('_', ' ')} {_figure(row.primary.value, row.primary.unit)}"]
        if row_id in allocation.projections:
            projection = allocation.projections[row_id]
            net = "" if projection.net_value_usd is None else f" and ${projection.net_value_usd:,.2f} net value"
            facts.append(f"projected {projection.outcomes} outcomes{net}")
        secondary = row.secondary
        facts.append(
            f"{secondary.name.replace('_', ' ')} {_figure(secondary.value, secondary.unit)} vs limit "
            f"{secondary.operator} {secondary.limit:g}"
        )
        parts.append(f"{row.ad_id} in {place(evidence, row.scope_id)} ${amount} ({', '.join(facts)})")
    rest = f" ${left:g} stays unallocated: {leftover_reason(allocation)}." if left else ""
    return f"Funded: {'; '.join(parts)}.{rest}"
