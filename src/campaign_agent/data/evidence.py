"""The evidence table for one request, with every number computed in Python.

One row per (ad, scope) that has deliveries by the cutoff. Deliveries of the same ad in the same scope are
pooled: spend, outcomes and the secondary metric's counts are summed before any rate is computed.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field, replace

from campaign_agent.data.metrics import Primary, Secondary, meets_limit, primary_value, tidy
from campaign_agent.data.request import Request
from campaign_agent.data.tools import Tools


@dataclass(frozen=True)
class EvidenceRow:
    row_id: str
    ad_id: str
    scope_id: str
    ad_source: str | None
    deliveries: list[str]
    dates: list[str]
    spend_usd: int | float
    impressions: int
    clicks: int
    funnel: dict[str, int]
    outcomes: int | None
    primary: Primary
    secondary: Secondary
    outcome_refs: list[str]
    secondary_refs: list[str]
    cap_usd: int | float | None
    cap_refs: list[str]
    not_fundable: str | None  # why this ad cannot be booked here, or None

    @property
    def key(self) -> tuple[str, str]:
        return self.ad_id, self.scope_id

    @property
    def number(self) -> int:
        return int(self.row_id[1:])

    @property
    def not_qualified(self) -> str | None:
        """Why this row may not receive money, or None when it qualifies."""
        if self.not_fundable:
            return self.not_fundable
        if self.primary.status != "confirmed" or self.primary.value is None:
            return f"primary result is {self.primary.status} at the cutoff"
        if self.secondary.meets_limit is False:
            return "misses the secondary limit"
        if self.secondary.meets_limit is None:
            return f"secondary result is {self.secondary.status} at the cutoff"
        return None


@dataclass
class Evidence:
    request: Request
    brief: str
    scopes: dict[str, dict]
    ads: dict[str, dict]
    limits: list[dict]
    ab_tests: list[dict]
    segments: list[dict]
    deliveries: dict[str, dict]
    outcome_reports: list[dict]
    secondary_reports: list[dict]
    rows: list[EvidenceRow] = field(default_factory=list)
    peer_deliveries: list[dict] = field(default_factory=list)  # other brands elsewhere: context, never fundable
    source_ids: set[str] = field(default_factory=set)
    trace: list[dict] = field(default_factory=list)

    def is_eligible(self, scope_id: str) -> bool:
        return (self.scopes.get(scope_id) or {}).get("eligible") == 1

    @property
    def eligible_rows(self) -> list[EvidenceRow]:
        return [row for row in self.rows if self.is_eligible(row.scope_id)]

    def row(self, ad_id: str, scope_id: str) -> EvidenceRow | None:
        return next((row for row in self.rows if row.key == (ad_id, scope_id)), None)

    def scope_cap(self, scope_id: str) -> float | None:
        return (self.scopes.get(scope_id) or {}).get("max_spend_usd")

    def ad_cap(self, ad_id: str, scope_id: str) -> tuple[float | None, str | None]:
        """The ad's own spend limit in this scope and the limit id that sets it."""
        for limit in self.limits:
            if (limit["ad_id"], limit["scope_id"]) == (ad_id, scope_id) and limit["max_spend_usd"] is not None:
                return limit["max_spend_usd"], limit["limit_id"]
        return None, None

    def cap(self, ad_id: str, scope_id: str) -> tuple[float | None, list[str]]:
        """The tightest spend cap for this ad in this scope, and the ids of the records that set one."""
        scope_cap = self.scope_cap(scope_id)
        ad_cap, limit_id = self.ad_cap(ad_id, scope_id)
        caps = [c for c in (scope_cap, ad_cap) if c is not None]
        refs = ([scope_id] if scope_cap is not None else []) + ([limit_id] if limit_id else [])
        return (min(caps) if caps else None), refs

    def not_fundable(self, ad_id: str, scope_id: str) -> str | None:
        ad = self.ads.get(ad_id)
        if scope_id not in self.scopes:
            return f"{scope_id} is not a scope of {self.request.case_id}"
        if ad is None:
            return f"{ad_id} is not a known ad"
        if not self.is_eligible(scope_id):
            return f"{scope_id} is not eligible"
        if ad["ad_source"] != "campaign" or ad["campaign_id"] != self.request.campaign_id:
            return f"{ad_id} is not one of this client's campaign ads"
        cap, _ = self.cap(ad_id, scope_id)
        if cap is not None and cap <= 0:
            return f"{ad_id} in {scope_id} has no spend capacity"
        return None

    def with_values(self, values: dict[str, tuple[float, float]]) -> Evidence:
        """The same evidence with net value recomputed from signed terms: ad id -> (value, incentive) per outcome."""

        def recompute(row: EvidenceRow) -> EvidenceRow:
            if row.ad_id not in values or not self.is_eligible(row.scope_id) or row.outcomes is None:
                return row
            value_usd, incentive_usd = values[row.ad_id]
            value = primary_value("net_value", float(row.spend_usd), row.outcomes, value_usd, incentive_usd)
            status = "confirmed" if row.primary.status == "unavailable" else row.primary.status
            return replace(row, primary=Primary("net_value", tidy(value), status))

        return replace(self, rows=[recompute(row) for row in self.rows])


@dataclass
class _Pool:
    """Running totals for one (ad, scope) pair."""

    deliveries: list[str] = field(default_factory=list)
    dates: list[str] = field(default_factory=list)
    spend: float = 0.0
    impressions: int = 0
    clicks: int = 0
    funnel: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    outcomes: int = 0
    outcome_missing: bool = False
    outcome_unsettled: bool = False
    outcome_refs: list[str] = field(default_factory=list)
    numerator: int = 0
    denominator: int = 0
    secondary_missing: bool = False
    secondary_settles: list[str] = field(default_factory=list)
    secondary_refs: list[str] = field(default_factory=list)

    def add_delivery(self, delivery: dict) -> None:
        self.deliveries.append(delivery["delivery_id"])
        self.dates.append(delivery["delivery_date"])
        self.spend += delivery["spend_usd"] or 0
        self.impressions += delivery["impressions"] or 0
        self.clicks += delivery["clicks"] or 0

    def add_outcomes(self, reports: list[dict], success_event: str, as_of: str) -> None:
        success = next((r for r in reports if r["event"] == success_event), None)
        if success is not None:
            self.outcome_refs.append(success["report_id"])
        if success is None or success["count"] is None:
            self.outcome_missing = True
        else:
            self.outcomes += success["count"]
            self.outcome_unsettled |= bool(success["settles_on"] and success["settles_on"] > as_of)
        for report in reports:
            if report["event"] != success_event and report["count"] is not None:
                self.funnel[report["event"]] += report["count"]

    def add_secondary(self, report: dict | None, as_of: str) -> None:
        if report is not None:
            self.secondary_refs.append(report["report_id"])
        if report is None or report["numerator"] is None or not report["denominator"]:
            self.secondary_missing = True
            if report is not None and report["settles_on"]:
                self.secondary_settles.append(report["settles_on"])
            return
        self.numerator += report["numerator"]
        self.denominator += report["denominator"]
        if report["settles_on"] and report["settles_on"] > as_of:
            self.secondary_settles.append(report["settles_on"])

    def qualifying_outcomes(self) -> int | None:
        return None if self.outcome_missing and self.outcomes == 0 else self.outcomes

    def primary(self, request: Request) -> Primary:
        value = primary_value(
            request.objective,
            self.spend,
            self.qualifying_outcomes(),
            request.outcome_value_usd,
            request.incentive_cost_usd,
        )
        if value is None:
            status = "unavailable"
        elif self.outcome_unsettled:
            status = "pending"
        else:
            status = "partial_window" if self.outcome_missing else "confirmed"
        return Primary(request.objective, tidy(value), status)

    def secondary(self, request: Request) -> Secondary:
        value = round(100 * self.numerator / self.denominator, 2) if self.denominator else None
        if value is not None and self.secondary_missing:
            status = "partial_window"
        elif self.secondary_settles:
            status = "pending"
        else:
            status = "confirmed" if value is not None else "unavailable"
        passes = meets_limit(value, request.secondary_operator, request.secondary_limit_pct)
        return Secondary(
            name=request.secondary_metric,
            value=value,
            status=status,
            operator=request.secondary_operator,
            limit=tidy(request.secondary_limit_pct) or 0,
            meets_limit=passes if status == "confirmed" else None,
            numerator=self.numerator if self.denominator else None,
            denominator=self.denominator or None,
            settles_on=max(self.secondary_settles, default=None),
        )


def _pool(evidence: Evidence, deliveries: list[dict]) -> _Pool:
    request, pool = evidence.request, _Pool()
    for delivery in deliveries:
        delivery_id = delivery["delivery_id"]
        pool.add_delivery(delivery)
        outcomes = [r for r in evidence.outcome_reports if r["delivery_id"] == delivery_id]
        pool.add_outcomes(outcomes, request.success_event, request.as_of)
        secondary = next((r for r in evidence.secondary_reports if r["delivery_id"] == delivery_id), None)
        pool.add_secondary(secondary, request.as_of)
    return pool


def _row(evidence: Evidence, row_id: str, ad_id: str, scope_id: str, pool: _Pool) -> EvidenceRow:
    cap, cap_refs = evidence.cap(ad_id, scope_id)
    return EvidenceRow(
        row_id=row_id,
        ad_id=ad_id,
        scope_id=scope_id,
        ad_source=evidence.ads.get(ad_id, {}).get("ad_source"),
        deliveries=pool.deliveries,
        dates=pool.dates,
        spend_usd=tidy(pool.spend) or 0,
        impressions=pool.impressions,
        clicks=pool.clicks,
        funnel=dict(pool.funnel),
        outcomes=pool.qualifying_outcomes(),
        primary=pool.primary(evidence.request),
        secondary=pool.secondary(evidence.request),
        outcome_refs=pool.outcome_refs,
        secondary_refs=pool.secondary_refs,
        cap_usd=tidy(cap),
        cap_refs=cap_refs,
        not_fundable=evidence.not_fundable(ad_id, scope_id),
    )


def _all_source_ids(evidence: Evidence) -> set[str]:
    reports = evidence.outcome_reports + evidence.secondary_reports
    return (
        {evidence.request.case_id, evidence.request.campaign_id}
        | set(evidence.scopes)
        | set(evidence.deliveries)
        | {d["delivery_id"] for d in evidence.peer_deliveries}
        | {r["report_id"] for d in evidence.peer_deliveries for r in d["outcomes"]}
        | set(evidence.ads)
        | {r["report_id"] for r in reports}
        | {limit["limit_id"] for limit in evidence.limits}
        | {arm[key] for arm in evidence.ab_tests for key in ("comparison_id", "arm_id")}
        | {segment["segment_report_id"] for segment in evidence.segments}
    )


def gather(request: Request, tools: Tools | None = None) -> Evidence:
    """Retrieve everything on record for this request by its cutoff, and compute the evidence table."""
    tools = tools or Tools(request.as_of)
    brief = tools.brief(request.campaign_id)
    scopes = {s["scope_id"]: s for s in tools.scopes(request.case_id)}
    deliveries = {d["delivery_id"]: d for d in tools.deliveries_in(list(scopes))}
    in_scope = list(deliveries)
    limits = tools.ad_limits(list(scopes))
    ab_tests = tools.ab_tests(in_scope) if in_scope else []
    segments = tools.video_segments(in_scope) if in_scope else []
    ad_ids = sorted({d["ad_id"] for d in deliveries.values()} | {limit["ad_id"] for limit in limits})
    ads = {a["ad_id"]: a for a in tools.campaign_ads(request.campaign_id) + tools.ads(ad_ids)}

    # An arm of a completed test may have run outside this request's scopes; its reports are needed too.
    other_arms = sorted({arm["delivery_id"] for arm in ab_tests} - set(deliveries))
    if other_arms:
        deliveries.update({d["delivery_id"]: d for d in tools.deliveries(other_arms)})
    delivery_ids = in_scope + other_arms

    evidence = Evidence(
        request=request,
        brief=brief,
        scopes=scopes,
        ads=ads,
        limits=limits,
        ab_tests=ab_tests,
        segments=segments,
        deliveries=deliveries,
        outcome_reports=tools.outcomes(delivery_ids) if delivery_ids else [],
        secondary_reports=tools.secondary(delivery_ids, request.secondary_metric) if delivery_ids else [],
        trace=tools.calls,
    )
    pairs: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for delivery in sorted(deliveries.values(), key=lambda d: d["delivery_id"]):
        pairs[delivery["scope_id"], delivery["ad_id"]].append(delivery)
    for number, ((scope_id, ad_id), group) in enumerate(sorted(pairs.items()), 1):
        evidence.rows.append(_row(evidence, f"R{number}", ad_id, scope_id, _pool(evidence, group)))
    evidence.peer_deliveries = _peer_deliveries(tools, evidence)
    evidence.source_ids = _all_source_ids(evidence)
    return evidence


def _peer_deliveries(tools: Tools, evidence: Evidence) -> list[dict]:
    """How the campaign's peer ads did in other placements. Clients ask about them, but they are not a benchmark."""
    peers = sorted(ad_id for ad_id, ad in evidence.ads.items() if ad["ad_source"] == "peer")
    found = [d for d in tools.deliveries_of(peers) if d["delivery_id"] not in evidence.deliveries] if peers else []
    reports: dict[str, list[dict]] = defaultdict(list)
    for report in tools.outcomes([d["delivery_id"] for d in found]) if found else []:
        reports[report["delivery_id"]].append(report)
    return [{**d, "outcomes": reports[d["delivery_id"]]} for d in found]


def delivery_result(evidence: Evidence, delivery_id: str) -> tuple[Primary, Secondary, int | None, list[str]] | None:
    """Metrics of a single delivery (one arm of a completed test): primary, secondary, outcomes, report ids."""
    delivery = evidence.deliveries.get(delivery_id)
    if delivery is None:
        return None
    pool = _pool(evidence, [delivery])
    refs = pool.outcome_refs + pool.secondary_refs
    return pool.primary(evidence.request), pool.secondary(evidence.request), pool.qualifying_outcomes(), refs
