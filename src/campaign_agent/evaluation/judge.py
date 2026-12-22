"""An independent LLM judge. It uses a different model from the planner, so no model grades its own work."""

from __future__ import annotations

import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel

from campaign_agent.config import prompt
from campaign_agent.data.evidence import Evidence
from campaign_agent.evaluation.signed_terms import SignedTerms
from campaign_agent.llm import LLM, InvalidModelOutput, StopRun, scrub

MAX_ROWS = 16
MAX_REFS = 12
Mark = Literal["pass", "partial", "fail"]


class CaseVerdict(BaseModel):
    case_id: str
    reason: str
    evidence: Mark
    reasoning: Mark
    decision: Mark
    verdict: Literal["PASS", "PARTIAL", "FAIL"]


class Verdicts(BaseModel):
    cases: list[CaseVerdict]


@dataclass(frozen=True)
class JudgedCase:
    evidence: Evidence
    terms: SignedTerms
    row: dict
    notes: list[str]


def summarise(case: JudgedCase) -> str:
    """The request, the computed evidence including spend and counts, the terms in force, and the plan."""
    evidence, r = case.evidence, case.evidence.request
    lines = [
        f"### {r.case_id}",
        f"REQUEST: budget ${r.budget_usd:g}, cutoff {r.as_of}, objective {r.objective}, limit {r.secondary_metric} "
        f"{r.secondary_operator} {r.secondary_limit_pct:g}%. Question: {r.question}",
        "EVIDENCE (eligible scopes):",
    ]
    for row in evidence.eligible_rows[:MAX_ROWS]:
        scope = evidence.scopes[row.scope_id]
        lines.append(
            f"{row.ad_id} in {row.scope_id} ({scope.get('region')}): spend ${row.spend_usd}, outcomes {row.outcomes}, "
            f"{row.primary.name} {row.primary.value} {row.primary.status}; {row.secondary.name} {row.secondary.value}% "
            f"({row.secondary.counts}) {row.secondary.status}, meets limit: {row.secondary.meets_limit}; "
            f"cap for this ad {row.cap_usd}, scope cap {evidence.scope_cap(row.scope_id)}"
        )
    for limit in evidence.limits:
        lines.append(f"{limit['limit_id']} {limit['ad_id']} in {limit['scope_id']}: {limit['reason']}")
    if case.terms.shared_cap_usd is not None:
        lines.append(f"TERM: the two ads together may get at most ${case.terms.shared_cap_usd:g}")
    if case.terms.one_booking:
        lines.append("TERM: at most one whole booking, no partial block")
    lines += [f"NOTE: {note}" for note in case.notes]
    plan = {key: value for key, value in case.row.items() if key not in ("case_id", "decision_metrics_json")}
    plan["evidence_refs_json"] = plan["evidence_refs_json"][:MAX_REFS]
    lines.append(f"PLAN: {json.dumps(plan, ensure_ascii=False, separators=(',', ':'))}")
    return "\n".join(lines)


def judge(
    llm: LLM, cases: list[JudgedCase], batch_size: int = 5, workers: int = 4, log: Callable[[str], None] = print
) -> dict[str, CaseVerdict]:
    """A verdict per case. Cases the judge could not reach are left out."""

    def ask(batch: list[JudgedCase]) -> list[CaseVerdict]:
        text = prompt("judge") + "\n\n" + "\n\n".join(summarise(case) for case in batch)
        try:
            reply, _ = llm.chat_json(
                "judge", [{"role": "user", "content": text}], Verdicts, purpose="judge", max_tokens=2500
            )
        except StopRun as error:
            log(f"the judge stopped: {scrub(str(error))[:240]}")
            return []
        except (InvalidModelOutput, RuntimeError) as error:
            log(f"a judge batch failed: {scrub(str(error))[:160]}")
            return []
        return reply.cases

    batches = [cases[i : i + batch_size] for i in range(0, len(cases), batch_size)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return {verdict.case_id: verdict for verdicts in pool.map(ask, batches) for verdict in verdicts}
