"""The usage log: one JSON line per model call, with the token counts the provider returned."""

from __future__ import annotations

import calendar
import json
import threading
import time
from pathlib import Path

STAMP = "%Y-%m-%dT%H:%M:%SZ"


def last_daily_reset(now: float | None = None) -> float:
    """Epoch seconds of the last midnight in US Pacific time, when Google's daily quotas reset.

    Daylight time runs from the second Sunday of March to the first Sunday of November. It is worked out here
    because Windows ships no time zone database.
    """
    now = time.time() if now is None else now
    year = time.gmtime(now).tm_year

    def sunday(month: int, nth: int) -> int:
        return 1 + (6 - calendar.weekday(year, month, 1)) % 7 + 7 * (nth - 1)

    dst_start = calendar.timegm((year, 3, sunday(3, 2), 10, 0, 0))  # 02:00 PST
    dst_end = calendar.timegm((year, 11, sunday(11, 1), 9, 0, 0))  # 02:00 PDT
    offset = 7 * 3600 if dst_start <= now < dst_end else 8 * 3600
    local = now - offset
    return local - local % 86400 + offset


def token_counts(usage: object, free: bool) -> dict:
    """Token counts from a provider's usage object. Gemma's thinking appears only in total_tokens."""
    counts: dict = {}
    if usage is not None:
        counts = usage.model_dump() if hasattr(usage, "model_dump") else dict(usage)  # type: ignore[call-overload]
    prompt, completion = counts.get("prompt_tokens") or 0, counts.get("completion_tokens") or 0
    cost = counts.get("cost")
    return {
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "reasoning_tokens": max((counts.get("total_tokens") or 0) - prompt - completion, 0),
        "cost_usd": 0.0 if cost is None and free else cost,
    }


class UsageLog:
    def __init__(self, path: Path, run_id: str):
        self.path, self.run_id = path, run_id
        self._lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, **fields) -> None:
        line = json.dumps({"ts": time.strftime(STAMP, time.gmtime()), "run_id": self.run_id, **fields})
        with self._lock, self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(line + "\n")

    def read(self) -> list[dict]:
        return read_jsonl(self.path)

    def requests_since_reset(self, provider: str, model: str) -> int:
        """Requests this model already made today, so a restart does not overspend the daily quota."""
        since = time.strftime(STAMP, time.gmtime(last_daily_reset()))
        return sum(
            row.get("attempts") or 1
            for row in self.read()
            if not row.get("cached")
            and (row.get("provider"), row.get("model_requested")) == (provider, model)
            and row.get("ts", "") >= since
        )


def read_jsonl(path: Path) -> list[dict]:
    """All complete lines. A line cut off by a crash is skipped."""
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows
