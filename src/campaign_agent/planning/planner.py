"""One request from evidence to a checked output row: decide, allocate, explain.

1. Decide: the model reads the question and the evidence. It returns the terms that bind the money, with
   quotes, and how to rank the rows.
2. Allocate: Python checks the quotes, applies the terms, ranks, and splits the budget.
3. Explain: the model sees the final allocation and writes the rationale, creative advice and tests.

Because the text is written after the amounts are fixed, it has no earlier draft to contradict them.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

from campaign_agent.config import prompt
from campaign_agent.data.evidence import Evidence, gather
from campaign_agent.data.request import Request
from campaign_agent.llm import LLM, Reply
from campaign_agent.planning.allocation import Allocation, allocate, rank
from campaign_agent.planning.grounding import unsupported_claims
from campaign_agent.planning.rendering import decision_view, explanation_view
from campaign_agent.planning.row import build_row
from campaign_agent.planning.schemas import Decision, Explanation
from campaign_agent.planning.terms import Terms, verify_terms
from campaign_agent.planning.verification import check_row

DECISION_TOKENS = 2000
EXPLANATION_TOKENS = 3500


class UnsafePlan(RuntimeError):
    """The finished row breaks a hard rule. It is never written."""


@dataclass
class PlannedCase:
    row: dict
    trace: dict


@dataclass
class _Steps:
    """The model steps of one case, for its trace."""

    items: list[dict] = field(default_factory=list)

    def add(self, name: str, reply: Reply, output: dict, **extra) -> None:
        meta = {"model": reply.model, "cached": reply.cached, "usage": reply.usage}
        self.items.append({"step": name, **meta, "output": output, **extra})


class Planner:
    def __init__(self, llm: LLM, creative_notes: dict[str, dict] | None = None):
        self._llm = llm
        self._notes = creative_notes or {}

    def plan(self, request: Request) -> PlannedCase:
        started, steps = time.time(), _Steps()
        evidence = gather(request)
        terms = self._decide(evidence, steps)
        incentive = request.incentive_cost_usd or 0.0
        if terms.unit_values:
            evidence = evidence.with_values({ad: (value, incentive) for ad, value in terms.unit_values.items()})
        allocation = allocate(evidence, terms)
        explanation = self._explain(evidence, terms, allocation, steps)
        row = build_row(evidence, allocation, explanation)
        errors = check_row(evidence, row)
        if errors:
            raise UnsafePlan("; ".join(errors))
        trace = {
            "case_id": request.case_id,
            "as_of": request.as_of,
            "tool_calls": evidence.trace,
            "ranked_rows": [row.row_id for row in rank(evidence, terms)],
            "terms": asdict(terms),
            "allocation": asdict(allocation),
            "steps": steps.items,
            "seconds": round(time.time() - started, 1),
        }
        return PlannedCase(row, trace)

    def _decide(self, evidence: Evidence, steps: _Steps) -> Terms:
        case_id = evidence.request.case_id
        messages = _conversation(prompt("decide"), decision_view(evidence, self._notes))
        decision, reply = self._llm.chat_json(
            "planner", messages, Decision, case_id=case_id, purpose="decide", max_tokens=DECISION_TOKENS
        )
        terms, problems = verify_terms(evidence, decision)
        steps.add("decide", reply, decision.model_dump(), problems=problems)
        if problems:
            feedback = "These parts of your decision do not match the evidence:"
            decision, reply = self._llm.chat_json(
                "planner",
                _with_feedback(messages, reply, feedback, problems),
                Decision,
                case_id=case_id,
                purpose="decide-repair",
                max_tokens=DECISION_TOKENS,
            )
            terms, problems = verify_terms(evidence, decision)
            steps.add("decide-repair", reply, decision.model_dump(), ignored=problems)
        return terms

    def _explain(self, evidence: Evidence, terms: Terms, allocation: Allocation, steps: _Steps) -> Explanation:
        case_id = evidence.request.case_id
        context = explanation_view(evidence, self._notes, terms, allocation)
        messages = _conversation(prompt("explain"), context)
        explanation, reply = self._llm.chat_json(
            "planner", messages, Explanation, case_id=case_id, purpose="explain", max_tokens=EXPLANATION_TOKENS
        )
        claims = unsupported_claims(explanation, context)
        steps.add("explain", reply, explanation.model_dump(), unsupported=claims)
        if claims:
            feedback = "These figures or ids are not in the evidence. Remove them or quote the right ones:"
            explanation, reply = self._llm.chat_json(
                "planner",
                _with_feedback(messages, reply, feedback, claims),
                Explanation,
                case_id=case_id,
                purpose="explain-repair",
                max_tokens=EXPLANATION_TOKENS,
            )
            remaining = unsupported_claims(explanation, context)
            steps.add("explain-repair", reply, explanation.model_dump(), unsupported=remaining)
        return explanation


def _conversation(system: str, context: str) -> list[dict]:
    return [{"role": "system", "content": system}, {"role": "user", "content": context}]


def _with_feedback(messages: list[dict], reply: Reply, problem: str, details: list[str]) -> list[dict]:
    listed = "\n".join(f"- {detail}" for detail in details)
    return [
        *messages,
        {"role": "assistant", "content": reply.text[:6000]},
        {"role": "user", "content": f"{problem}\n{listed}\nReturn the full corrected JSON object."},
    ]
