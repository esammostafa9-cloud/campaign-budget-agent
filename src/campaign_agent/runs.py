"""Resumable runs.

Each finished case is written to disk at once. Running the same command again skips finished cases and retries
failed ones, so a rate limit, an outage or Ctrl+C costs at most the cases in flight.
"""

from __future__ import annotations

import json
import os
import threading
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

from campaign_agent.config import paths
from campaign_agent.data.request import Request
from campaign_agent.llm import StopRun, scrub
from campaign_agent.llm.usage import read_jsonl
from campaign_agent.planning.planner import PlannedCase


class RunStore:
    def __init__(self, run_id: str, root: Path | None = None):
        self.directory = (root or paths().runs) / run_id
        self.traces = self.directory / "traces"
        self.traces.mkdir(parents=True, exist_ok=True)
        self._rows, self._failures = self.directory / "rows.jsonl", self.directory / "failures.jsonl"
        self._lock = threading.Lock()

    def rows(self) -> dict[str, dict]:
        return {record["case_id"]: record["row"] for record in read_jsonl(self._rows)}

    def save(self, case: PlannedCase) -> None:
        case_id = case.row["case_id"]
        trace = json.dumps({"row": case.row, **case.trace}, ensure_ascii=False, indent=1)
        (self.traces / f"{case_id}.json").write_text(trace, encoding="utf-8")
        self._append(self._rows, {"case_id": case_id, "row": case.row})

    def fail(self, case_id: str, error: str) -> None:
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self._append(self._failures, {"case_id": case_id, "error": error[:500], "ts": stamp})

    def _append(self, path: Path, record: dict) -> None:
        with self._lock, path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())


@dataclass
class RunResult:
    done: int = 0
    failed: int = 0
    stopped: bool = False


def run_cases(
    requests: list[Request],
    plan: Callable[[Request], PlannedCase],
    store: RunStore,
    workers: int = 3,
    log: Callable[[str], None] = print,
) -> RunResult:
    """Plan every unfinished case. A quota, a bad key or Ctrl+C stops the run cleanly; other errors fail one case."""
    finished = store.rows()
    todo = [request for request in requests if request.case_id not in finished]
    log(f"{len(requests) - len(todo)} of {len(requests)} cases already done; {len(todo)} to go, {workers} workers")
    result, started = RunResult(), time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures: dict[Future[PlannedCase], str] = {pool.submit(plan, r): r.case_id for r in todo}
        try:
            for future in as_completed(futures):
                case_id = futures[future]
                try:
                    store.save(future.result())
                except StopRun as error:
                    result.stopped = True
                    log(f"stopped at {case_id}: {scrub(str(error))[:240]}")
                    break
                except Exception as error:  # one bad case must not stop the run
                    message = scrub(f"{type(error).__name__}: {error}")
                    store.fail(case_id, message)
                    result.failed += 1
                    log(f"[{result.done + result.failed}/{len(todo)}] {case_id} FAILED: {message[:200]}")
                    continue
                result.done += 1
                pace = (time.time() - started) / result.done
                log(f"[{result.done + result.failed}/{len(todo)}] {case_id} done ({pace:.0f}s per case)")
        except KeyboardInterrupt:
            result.stopped = True
            log("interrupted")
        if result.stopped:
            for future in futures:
                future.cancel()
            log("run the same command again to resume")
    return result
