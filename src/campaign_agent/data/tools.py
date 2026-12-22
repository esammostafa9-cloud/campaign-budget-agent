"""The agent's read-only data tools.

Every tool takes the request's cutoff from the `Tools` instance and returns only records reported on or
before it, so no caller can forget the filter. Ad limits must also be in effect by then. When a report was
re-published, the latest snapshot on or before the cutoff wins. `Tools.calls` is the retrieval trace.
"""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Callable, Hashable, Iterable
from pathlib import Path

from campaign_agent.config import paths

Row = dict

_connections = threading.local()  # one read-only connection per thread and database


def _connection(database: Path) -> sqlite3.Connection:
    cache: dict[Path, sqlite3.Connection] = _connections.__dict__.setdefault("cache", {})
    if database not in cache:
        connection = sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True)
        connection.row_factory = sqlite3.Row
        cache[database] = connection
    return cache[database]


def _marks(values: list) -> str:
    """Placeholders for an SQL IN list. Values are always bound, never formatted into the query."""
    return ",".join("?" * len(values)) or "NULL"


def _latest(rows: Iterable[Row], key: Callable[[Row], Hashable]) -> list[Row]:
    best: dict[Hashable, Row] = {}
    for row in sorted(rows, key=lambda r: (r["reported_on"] or "", r.get("report_id") or r.get("limit_id") or "")):
        best[key(row)] = row
    return list(best.values())


def media_paths(ad: Row) -> list[str]:
    """The ad's creative files, relative to the dataset folder. A carousel lists one image per line."""
    return (ad["media_path"] or "").splitlines()


class Tools:
    def __init__(self, as_of: str, dataset: Path | None = None):
        self.as_of = as_of
        self.dataset = dataset or paths().dataset
        self.calls: list[dict] = []

    def _query(self, database: str, sql: str, args: Iterable = ()) -> list[Row]:
        cursor = _connection(self.dataset / f"{database}.sqlite").execute(sql, tuple(args))
        return [dict(row) for row in cursor]

    def _log(self, tool: str, args: dict, rows: list[Row], id_key: str | None = None) -> list[Row]:
        ids = [row[id_key] for row in rows][:60] if id_key else None
        self.calls.append({"tool": tool, "args": args, "returned": len(rows), "ids": ids})
        return rows

    def brief(self, campaign_id: str) -> str:
        for path in sorted((self.dataset / "campaign_briefs").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            if f"`{campaign_id}`" in text:
                self._log("brief", {"campaign_id": campaign_id}, [{"file": path.name}], "file")
                return text
        self._log("brief", {"campaign_id": campaign_id}, [])
        return ""

    def scopes(self, case_id: str) -> list[Row]:
        rows = self._query("case_scopes", "select * from case_scopes where case_id=? order by scope_id", [case_id])
        return self._log("scopes", {"case_id": case_id}, rows, "scope_id")

    def campaign_ads(self, campaign_id: str) -> list[Row]:
        rows = self._query("ads", "select * from ads where campaign_id=?", [campaign_id])
        return self._log("ads", {"campaign_id": campaign_id}, rows, "ad_id")

    def ads(self, ad_ids: list[str]) -> list[Row]:
        rows = self._query("ads", f"select * from ads where ad_id in ({_marks(ad_ids)})", ad_ids)
        return self._log("ads", {"ad_ids": ad_ids}, rows, "ad_id")

    def deliveries_in(self, scope_ids: list[str]) -> list[Row]:
        sql = (
            f"select * from delivery_report where scope_id in ({_marks(scope_ids)}) "
            "and delivery_date <= ? order by delivery_id"
        )
        rows = self._query("delivery_report", sql, [*scope_ids, self.as_of])
        return self._log("deliveries", {"scope_ids": scope_ids}, rows, "delivery_id")

    def deliveries(self, delivery_ids: list[str]) -> list[Row]:
        sql = f"select * from delivery_report where delivery_id in ({_marks(delivery_ids)}) and delivery_date <= ?"
        rows = self._query("delivery_report", sql, [*delivery_ids, self.as_of])
        return self._log("deliveries", {"delivery_ids": delivery_ids}, rows, "delivery_id")

    def deliveries_of(self, ad_ids: list[str]) -> list[Row]:
        """Every delivery of these ads, in any placement."""
        sql = (
            f"select * from delivery_report where ad_id in ({_marks(ad_ids)}) "
            "and delivery_date <= ? order by delivery_id"
        )
        rows = self._query("delivery_report", sql, [*ad_ids, self.as_of])
        return self._log("deliveries", {"ad_ids": ad_ids}, rows, "delivery_id")

    def outcomes(self, delivery_ids: list[str]) -> list[Row]:
        sql = f"select * from outcome_reports where delivery_id in ({_marks(delivery_ids)}) and reported_on <= ?"
        rows = self._query("outcome_reports", sql, [*delivery_ids, self.as_of])
        rows = _latest(rows, lambda r: (r["delivery_id"], r["event"]))
        return self._log("outcomes", {"delivery_ids": delivery_ids}, rows, "report_id")

    def secondary(self, delivery_ids: list[str], metric: str) -> list[Row]:
        sql = (
            f"select * from secondary_reports where delivery_id in ({_marks(delivery_ids)}) "
            "and metric=? and reported_on <= ?"
        )
        rows = self._query("secondary_reports", sql, [*delivery_ids, metric, self.as_of])
        rows = _latest(rows, lambda r: r["delivery_id"])
        return self._log("secondary", {"delivery_ids": delivery_ids, "metric": metric}, rows, "report_id")

    def ad_limits(self, scope_ids: list[str]) -> list[Row]:
        sql = (
            f"select * from ad_limits where scope_id in ({_marks(scope_ids)}) and reported_on <= ? "
            "and (effective_on is null or effective_on <= ?)"
        )
        rows = self._query("ad_limits", sql, [*scope_ids, self.as_of, self.as_of])
        rows = _latest(rows, lambda r: (r["scope_id"], r["ad_id"]))
        return self._log("ad_limits", {"scope_ids": scope_ids}, rows, "limit_id")

    def ab_tests(self, delivery_ids: list[str]) -> list[Row]:
        sql = f"select distinct comparison_id from ab_tests where delivery_id in ({_marks(delivery_ids)})"
        ids = [row["comparison_id"] for row in self._query("ab_tests", sql, delivery_ids)]
        sql = (
            f"select * from ab_tests where comparison_id in ({_marks(ids)}) and reported_on <= ? "
            "order by comparison_id, arm_id"
        )
        rows = self._query("ab_tests", sql, [*ids, self.as_of]) if ids else []
        return self._log("ab_tests", {"delivery_ids": delivery_ids}, rows, "comparison_id")

    def video_segments(self, delivery_ids: list[str]) -> list[Row]:
        sql = (
            f"select * from video_segment_metrics where delivery_id in ({_marks(delivery_ids)}) "
            "and reported_on <= ? order by delivery_id, segment_start_ms"
        )
        rows = self._query("video_segment_metrics", sql, [*delivery_ids, self.as_of])
        return self._log("video_segments", {"delivery_ids": delivery_ids}, rows, "segment_report_id")

    def media_files(self) -> list[str]:
        """Every creative in the catalog whose file exists, relative to the dataset folder."""
        ads = self._query("ads", "select distinct media_path from ads")
        return sorted({path for ad in ads for path in media_paths(ad) if (self.dataset / path).is_file()})
