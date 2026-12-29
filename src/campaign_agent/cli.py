"""campaign-agent: plan campaign budgets, evaluate the plans, and report what they cost.

campaign-agent check                   check the dataset and the settings, no model call
campaign-agent show case_465           evidence and budget split for one request, no model call
campaign-agent describe                read every creative once with the vision model
campaign-agent run                     plan every request and write output.csv (resumable)
campaign-agent run --cases case_01     plan selected requests only
campaign-agent evaluate                one verdict per case for an output.csv
campaign-agent usage --run-id full     tokens and cost of one or more runs
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from campaign_agent import __version__, output
from campaign_agent.config import load_env, paths
from campaign_agent.creatives.inspector import CreativeInspector
from campaign_agent.data.evidence import gather
from campaign_agent.data.request import load_requests
from campaign_agent.data.tools import Tools
from campaign_agent.evaluation import report, usage
from campaign_agent.llm import LLM, StopRun, scrub
from campaign_agent.llm.settings import Settings
from campaign_agent.llm.usage import read_jsonl
from campaign_agent.planning.allocation import allocate
from campaign_agent.planning.planner import Planner
from campaign_agent.planning.rendering import leftover_reason, place
from campaign_agent.planning.terms import Terms
from campaign_agent.runs import RunStore, run_cases


def _requests_file(args: argparse.Namespace) -> Path:
    if args.requests:
        return args.requests
    name = "sample_marketing_requests.csv" if args.samples else "marketing_requests.csv"
    return paths().dataset / name


def _media_files() -> list[str]:
    return Tools(as_of="").media_files()


def check(args: argparse.Namespace) -> int:
    """Prove that the data loads and show which models would be used. Never prints a key."""
    requests = load_requests(_requests_file(args), args.cases)
    rows = sum(len(gather(request).rows) for request in requests)
    print(f"dataset   {paths().dataset}")
    print(f"requests  {len(requests)}, with {rows} evidence rows computed")
    print(f"creatives {len(_media_files())} files")
    for endpoint in Settings().endpoints:
        key = "set" if endpoint.api_key else f"MISSING ({endpoint.provider.key_env})"
        models = ", ".join(f"{role}={model}" for role, model in endpoint.models.items())
        print(f"provider  {endpoint.name}: key {key}; {models}")
    return 0


def show(args: argparse.Namespace) -> int:
    """The Python half of a plan: evidence, eligibility and arithmetic, without the terms a model would read."""
    requests = load_requests(_requests_file(args), [args.case])
    if not requests:
        print(f"no request called {args.case}", file=sys.stderr)
        return 1
    request = requests[0]
    evidence = gather(request)
    allocation = allocate(evidence, Terms())
    if args.json:
        result = {
            "request": asdict(request),
            "rows": [
                {
                    **asdict(row),
                    "placement": place(evidence, row.scope_id),
                    "reason": row.not_qualified or allocation.not_funded.get(row.row_id),
                }
                for row in evidence.rows
            ],
            "amounts": allocation.amounts,
            "unallocated_usd": allocation.unallocated_usd,
            "unallocated_reason": leftover_reason(allocation) if allocation.unallocated_usd else None,
        }
        print(json.dumps(result, indent=2))
        return 0

    print(f"{request.case_id}: ${request.budget_usd:g} to spend, evidence up to {request.as_of}")
    print(f"goal   {request.objective}")
    print(f"limit  {request.secondary_metric} {request.secondary_operator} {request.secondary_limit_pct:g}%\n")
    table = [("ad", "placement", request.objective, request.secondary_metric, "cap", "decision")]
    for row in evidence.rows:
        amount = allocation.amounts.get(row.row_id)
        reason = row.not_qualified or allocation.not_funded.get(row.row_id)
        table.append(
            (
                row.ad_id,
                place(evidence, row.scope_id),
                "-" if row.primary.value is None else f"{row.primary.value:g}",
                "-" if row.secondary.value is None else f"{row.secondary.value:g}%",
                "-" if row.cap_usd is None else f"${row.cap_usd:g}",
                f"${amount}" if amount is not None else f"not funded: {reason}",
            )
        )
    widths = [max(len(line[column]) for line in table) for column in range(len(table[0]))]
    for line in table:
        print("  ".join(cell.ljust(width) for cell, width in zip(line, widths, strict=True)).rstrip())
    if allocation.unallocated_usd:
        print(f"\n${allocation.unallocated_usd:g} stays unallocated: {leftover_reason(allocation)}")
    print("\nRules and arithmetic only: only a model run reads the terms written in the client's question.")
    return 0


def describe(args: argparse.Namespace) -> int:
    media = _media_files()
    notes = CreativeInspector(LLM(run_id=args.run_id)).describe(media)
    print(f"{len(notes)}/{len(media)} creatives have notes")
    return 0 if len(notes) == len(media) else 1


def run(args: argparse.Namespace) -> int:
    requests = load_requests(_requests_file(args), args.cases)
    llm = LLM(run_id=args.run_id)
    media = _media_files()
    notes = CreativeInspector(llm).cached_notes(media)
    print(
        f"{len(notes)}/{len(media)} creatives have notes" + ("" if notes else "; run `campaign-agent describe` first")
    )
    store = RunStore(args.run_id)
    run_cases(requests, Planner(llm, notes).plan, store, args.workers)
    rows = store.rows()
    missing = [request.case_id for request in requests if request.case_id not in rows]
    if missing:
        print(f"{len(missing)} cases not done yet (for example {missing[:5]}); nothing written")
        return 1
    output.write([rows[request.case_id] for request in requests], args.out)
    print(f"wrote {args.out} ({len(requests)} rows)")
    return 0


def evaluate(args: argparse.Namespace) -> int:
    requests = load_requests(_requests_file(args), args.cases)
    llm = None if args.no_judge else LLM(run_id=args.run_id)
    worked = paths().dataset / "sample_output.csv" if args.samples else None
    result = report.evaluate(requests, args.output, llm, worked, args.batch)
    text = report.render(result, args.output.name, llm.model_for("judge") if llm else None)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8", newline="\n")
    counts = ", ".join(f"{verdict} {count}" for verdict, count in result.counts.most_common())
    print(f"wrote {args.out}: {counts}")
    return 0


def usage_report(args: argparse.Namespace) -> int:
    rows = [row for row in read_jsonl(paths().usage_log) if row.get("run_id") in args.run_id]
    if not rows:
        print(f"no calls logged for {args.run_id}", file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(usage.render(rows, args.run_id, args.count), encoding="utf-8", newline="\n")
    print(f"wrote {args.out}")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="campaign-agent", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    selection = argparse.ArgumentParser(add_help=False)
    selection.add_argument("--requests", type=Path, help="request CSV (default: the 500 scored requests)")
    selection.add_argument("--samples", action="store_true", help="use the 37 worked samples instead")
    selection.add_argument("--cases", nargs="+", help="only these case ids")

    command = commands.add_parser("check", parents=[selection], help="check the dataset and settings")
    command.set_defaults(action=check)

    command = commands.add_parser("show", help="evidence and budget split for one request, no model call")
    command.add_argument("case", help="a case id, such as case_465")
    command.add_argument("--requests", type=Path, help="request CSV (default: the 500 scored requests)")
    command.add_argument("--samples", action="store_true", help="look in the 37 worked samples instead")
    command.add_argument("--json", action="store_true", help="print the request, evidence and allocation as JSON")
    command.set_defaults(action=show)

    command = commands.add_parser("describe", help="read every creative once with the vision model")
    command.add_argument("--run-id", default="creatives")
    command.set_defaults(action=describe)

    command = commands.add_parser("run", parents=[selection], help="plan requests and write output.csv")
    command.add_argument("--out", type=Path, default=Path("output.csv"))
    command.add_argument("--run-id", default="full", help="the same id resumes a run")
    command.add_argument("--workers", type=int, default=3, help="cases in parallel; pacing keeps models under limits")
    command.set_defaults(action=run)

    command = commands.add_parser("evaluate", parents=[selection], help="one verdict per case")
    command.add_argument("--output", type=Path, default=Path("output.csv"))
    command.add_argument("--out", type=Path, default=Path("reports/evaluation.md"))
    command.add_argument("--run-id", default="evaluation")
    command.add_argument("--no-judge", action="store_true", help="rule checks only, no model call")
    command.add_argument("--batch", type=int, default=5, help="cases per judge call")
    command.set_defaults(action=evaluate)

    command = commands.add_parser("usage", help="tokens and cost of one or more runs")
    command.add_argument("--run-id", nargs="+", required=True)
    command.add_argument("--count", type=int, required=True, help="number of requests in the run")
    command.add_argument("--out", type=Path, default=Path("reports/usage.md"))
    command.set_defaults(action=usage_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")  # Windows consoles default to a legacy code page
    args = _parser().parse_args(argv)
    load_env()
    try:
        return args.action(args)
    except StopRun as error:
        print(f"stopped: {scrub(str(error))[:240]}. Finished work is kept; rerun to resume.", file=sys.stderr)
    except FileNotFoundError as error:
        print(f"file not found: {error.filename or error}. See 'Demo' in the README.", file=sys.stderr)
    except PermissionError as error:
        print(
            f"no permission to use {error.filename or error}. In Docker on Linux, run as yourself: "
            'docker compose run --rm --user "$(id -u):$(id -g)" agent ...',
            file=sys.stderr,
        )
    except RuntimeError as error:
        print(f"error: {scrub(str(error))}", file=sys.stderr)
    return 1
