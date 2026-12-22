"""The arithmetic behind every reported number. The model never computes any of these."""

from __future__ import annotations

import math
from dataclasses import dataclass

EPSILON = 1e-9


def tidy(value: float | None) -> int | float | None:
    """Whole numbers as ints, everything else rounded to cents."""
    if value is None:
        return None
    return int(value) if float(value).is_integer() else round(float(value), 2)


def primary_value(
    objective: str, spend: float, outcomes: int | None, value_usd: float | None, incentive_usd: float | None
) -> float | None:
    """The client's primary metric, or None when the records cannot support one."""
    if outcomes is None:
        return None
    if objective == "cost_per_outcome":
        return round(spend / outcomes, 2) if outcomes else None
    if objective == "max_confirmed_outcomes":
        return outcomes
    if objective == "net_value":
        if value_usd is None:
            return None
        return round(outcomes * value_usd - spend - outcomes * (incentive_usd or 0), 2)
    raise ValueError(f"unknown objective {objective}")


def meets_limit(value: float | None, operator: str, limit: float) -> bool | None:
    if value is None:
        return None
    return value <= limit + EPSILON if operator == "<=" else value >= limit - EPSILON


def projected_outcomes(price_usd: float, spend_usd: float, outcomes: int) -> int:
    """Whole outcomes a booking should bring at the historical outcomes per dollar, rounded down."""
    return math.floor(price_usd * outcomes / spend_usd + EPSILON) if spend_usd else 0


@dataclass(frozen=True)
class Primary:
    name: str
    value: int | float | None
    status: str

    @property
    def unit(self) -> str:
        return "count" if self.name == "max_confirmed_outcomes" else "USD"


@dataclass(frozen=True)
class Secondary:
    name: str
    value: float | None
    status: str
    operator: str
    limit: int | float
    meets_limit: bool | None
    numerator: int | None
    denominator: int | None
    settles_on: str | None
    unit: str = "percent"

    @property
    def counts(self) -> str | None:
        return f"{self.numerator}/{self.denominator}" if self.denominator else None
