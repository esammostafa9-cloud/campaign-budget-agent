"""evaluation.md: one verdict per case for an output.csv."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from campaign_agent import output
from campaign_agent.data.evidence import gather
from campaign_agent.data.request import Request
from campaign_agent.evaluation.checks import check_case, ranking_notes
from campaign_agent.evaluation.judge import CaseVerdict, JudgedCase, judge
from campaign_agent.evaluation.signed_terms import read_terms, with_signed_values
from campaign_agent.llm import LLM

CHECKS_ONLY = "PASS (checks only)"


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    verdict: str
    steps: str
    reason: str
    worked: str | None = None  # agreement with the worked plan, samples only


@dataclass(frozen=True)
class Report:
    results: list[CaseResult]
    file_problems: list[str]

    @property
    def counts(self) -> Counter[str]:
        return Counter(result.verdict for result in self.results)


def funded(row: dict) -> dict[tuple[str, str], int]:
    return {(i["ad_variant_id"], i["scope"]["scope_id"]): i["allocation_usd"] for i in row["allocations_json"]}


def _agreement(row: dict, worked: dict) -> str:
    ours, theirs = funded(row), funded(worked)
    if ours == theirs:
        return "exact"
    return "same ads and scopes" if set(ours) == set(theirs) else "differs"


def _result(case_id: str, errors: list[str], verdict: CaseVerdict | None, worked: str | None) -> CaseResult:
    if errors:
        return CaseResult(case_id, "FAIL", "deterministic checks", "; ".join(errors[:3]), worked)
    if verdict is None:
        return CaseResult(case_id, CHECKS_ONLY, "deterministic checks", "All rule checks pass.", worked)
    steps = f"evidence {verdict.evidence}, reasoning {verdict.reasoning}, decision {verdict.decision}"
    return CaseResult(case_id, verdict.verdict, steps, verdict.reason, worked)


def evaluate(
    requests: list[Request],
    output_path: Path,
    llm: LLM | None,
    worked_path: Path | None = None,
    batch_size: int = 5,
    log: Callable[[str], None] = print,
) -> Report:
    """Check every row, then ask the judge about the rows that pass. Without a model, only the checks run."""
    problems, rows = output.read(output_path)
    worked = output.read(worked_path)[1] if worked_path else {}
    expected = {request.case_id for request in requests}
    if extra := set(rows) - expected:
        problems.append(f"{len(extra)} rows are not in the request file")

    errors: dict[str, list[str]] = {}
    to_judge: list[JudgedCase] = []
    for request in requests:
        row = rows.get(request.case_id)
        if row is None:
            errors[request.case_id] = ["no output row"]
            continue
        evidence = gather(request)
        terms = read_terms(evidence)
        evidence = with_signed_values(evidence, terms)
        errors[request.case_id] = check_case(evidence, terms, row)
        if not errors[request.case_id]:
            to_judge.append(JudgedCase(evidence, terms, row, ranking_notes(evidence, terms, row)))
    log(f"{len(to_judge)} of {len(requests)} cases pass every rule check")

    verdicts = judge(llm, to_judge, batch_size, log=log) if llm else {}
    results = []
    for request in requests:
        case_id = request.case_id
        agreement = _agreement(rows[case_id], worked[case_id]) if case_id in worked and case_id in rows else None
        results.append(_result(case_id, errors[case_id], verdicts.get(case_id), agreement))
    return Report(results, problems)


def render(report: Report, name: str, judge_model: str | None) -> str:
    counts = ", ".join(f"{verdict} {count}" for verdict, count in report.counts.most_common())
    files = "; ".join(report.file_problems) or "header exact, UTF-8, LF, JSON arrays of objects"
    method = (
        "Each row is checked in Python against the dataset: eligibility, caps, signed booking terms, whole dollars, "
        "the exact budget, the secondary limit, the cutoff date of every cited source, and every reported metric. "
    )
    method += (
        f"An independent LLM judge (`{judge_model}`) then rates evidence, reasoning and decision. Any failed check "
        "makes the verdict FAIL."
        if judge_model
        else "No LLM judge was used."
    )
    lines = [
        f"# Evaluation: {name}",
        "",
        f"Cases: {len(report.results)}. Verdicts: {counts}.",
        "",
        f"File: {files}.",
        "",
        method,
        "",
    ]
    compared = Counter(result.worked for result in report.results if result.worked)
    if compared:
        total = sum(compared.values())
        same = compared["exact"] + compared["same ads and scopes"]
        lines += [
            f"Agreement with the worked plans: exact allocations {compared['exact']}/{total}, same ads and scopes "
            f"{same}/{total}.",
            "",
        ]
    lines += [f"| case_id | verdict | steps | reason |{' worked plan |' if compared else ''}"]
    lines += [f"|---|---|---|---|{'---|' if compared else ''}"]
    for result in report.results:
        reason = " ".join(result.reason.split()).replace("|", "/")
        extra = f" {result.worked or ''} |" if compared else ""
        lines.append(f"| {result.case_id} | {result.verdict} | {result.steps} | {reason} |{extra}")
    return "\n".join(lines) + "\n"
