"""What the model returns at each step. Field descriptions are part of the prompt."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

QUOTE = "the exact words that say so, copied from the QUESTION or an AD LIMITS line"


class SharedCap(BaseModel):
    max_usd: float = Field(description="the latest amount in effect by the cutoff")
    quote: str = Field(description=f"{QUOTE}, including the amount")


class UnitValue(BaseModel):
    ad_id: str
    value_usd: float = Field(description="signed value per qualifying outcome, before any incentive")
    quote: str = Field(description=f"{QUOTE}, including the amount")


class OneBooking(BaseModel):
    quote: str = Field(description=QUOTE)


class Exclusion(BaseModel):
    row_id: str
    reason: str = Field(description="the condition, and what in this ad's copy, image, video or CTA breaks it")
    quote: str = Field(description=f"{QUOTE}: the approval condition this ad breaks")


class Decision(BaseModel):
    """Step 1: how the money should be ranked and which terms bind it."""

    reasoning: str = Field(description="what the question asks for, which terms apply and why, in 2-5 sentences")
    shared_cap: SharedCap | None = Field(description="one spend cap that covers several ads together, or null")
    unit_values: list[UnitValue] = Field(description="signed value per outcome for an ad, only if the terms state one")
    one_booking: OneBooking | None = Field(
        description="set only if the terms allow a single whole booking and no split or partial block, else null"
    )
    exclusions: list[Exclusion] = Field(
        description="qualifying rows whose creative breaks a condition in force by the cutoff; usually empty"
    )
    ranking: Literal["objective", "per_dollar", "custom"] = Field(
        description="objective = best primary metric first; per_dollar = best result per dollar of observed spend; "
        "custom = the question asks for another order, given in custom_order"
    )
    custom_order: list[str] = Field(description="row ids, best first; only when ranking is custom, else empty")


class CreativeRecommendation(BaseModel):
    ad_variant_id: str | None = Field(description="ad to change or keep; null for a brand-new creative")
    element: str
    proposed_change: str
    reference: str | None = Field(description="timestamp window, image detail or exact copy line, or null")
    reason: str
    source_id: str | None = Field(description="segment, ad or report id that supports it, or null")


class Comparison(BaseModel):
    status: Literal["analyzed", "proposed"]
    comparison_id: str | None = Field(description="the completed comparison's id; null when proposed")
    arms: list[str] = Field(description="arm ids when analyzed; short arm names when proposed")
    varied: list[str]
    held_fixed: list[str]
    finding: str | None = Field(description="analyzed only: what the test showed, with both arms' numbers")
    decision_rule: str | None = Field(description="proposed only: the result that would change the plan")
    estimated_cost_usd: float | None = Field(description="both arms plus one-time fees, only if prices are given")
    fits_deadline: bool | None = Field(description="only if a date for the result is given")
    timing_note: str | None


class EvidenceRef(BaseModel):
    source_id: str
    detail: str


class Explanation(BaseModel):
    """Step 2: the write-up of the allocation that was made."""

    creative_recommendations: list[CreativeRecommendation]
    comparisons: list[Comparison]
    evidence_refs: list[EvidenceRef]
    rationale: str
