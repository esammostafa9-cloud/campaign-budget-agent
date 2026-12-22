"""One client request: a row of marketing_requests.csv."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path


def _optional(value: str | None) -> float | None:
    return float(value) if value not in (None, "") else None


@dataclass(frozen=True)
class Request:
    case_id: str
    campaign_id: str
    question: str
    as_of: str
    decision_deadline: str
    budget_usd: float
    objective: str
    success_event: str
    outcome_value_usd: float | None
    incentive_cost_usd: float | None
    secondary_metric: str
    secondary_operator: str
    secondary_limit_pct: float

    @classmethod
    def from_csv(cls, row: dict[str, str]) -> Request:
        return cls(
            case_id=row["case_id"],
            campaign_id=row["campaign_id"],
            question=row["question"],
            as_of=row["as_of"],
            decision_deadline=row["decision_deadline"],
            budget_usd=float(row["budget_usd"]),
            objective=row["objective"],
            success_event=row["success_event"],
            outcome_value_usd=_optional(row.get("outcome_value_usd")),
            incentive_cost_usd=_optional(row.get("incentive_cost_usd")),
            secondary_metric=row["secondary_metric"],
            secondary_operator=row["secondary_operator"],
            secondary_limit_pct=float(row["secondary_limit_pct"]),
        )


def load_requests(path: str | Path, only: list[str] | None = None) -> list[Request]:
    with open(path, encoding="utf-8", newline="") as f:
        requests = [Request.from_csv(row) for row in csv.DictReader(f)]
    if only:
        wanted = set(only)
        requests = [r for r in requests if r.case_id in wanted]
    return requests
