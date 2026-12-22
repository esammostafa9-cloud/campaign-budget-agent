"""The output.csv contract: exact header, compact one-line JSON cells, UTF-8, LF line endings."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

HEADER = [
    "case_id",
    "allocations_json",
    "unallocated_budget_usd",
    "decision_metrics_json",
    "creative_recommendations_json",
    "comparisons_json",
    "evidence_refs_json",
    "rationale",
]
JSON_COLUMNS = [column for column in HEADER if column.endswith("_json")]


def validate(row: dict) -> list[str]:
    errors = [f"missing {column}" for column in HEADER if column not in row]
    for column in JSON_COLUMNS:
        value = row.get(column)
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            errors.append(f"{column} must be an array of objects")
    if not isinstance(row.get("unallocated_budget_usd"), (int, float)):
        errors.append("unallocated_budget_usd must be a number")
    if not str(row.get("rationale") or "").strip():
        errors.append("the rationale is empty")
    return errors


def _cell(row: dict, column: str) -> str:
    value = row[column]
    if column in JSON_COLUMNS:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if column == "unallocated_budget_usd":
        return str(int(value)) if float(value).is_integer() else f"{value:.2f}"
    return " ".join(str(value).split())


def write(rows: list[dict], path: Path) -> None:
    for row in rows:
        errors = validate(row)
        if errors:
            raise ValueError(f"{row.get('case_id')}: {errors}")
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows([_cell(row, column) for column in HEADER] for row in rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(buffer.getvalue().encode("utf-8"))


def read(path: Path) -> tuple[list[str], dict[str, dict]]:
    """File-level problems, and the rows by case id with their JSON cells parsed."""
    raw = path.read_bytes()
    problems = ["CRLF line endings"] if b"\r\n" in raw else []
    reader = csv.reader(io.StringIO(raw.decode("utf-8"), newline=""))
    header = next(reader)
    if header != HEADER:
        problems.append("the header does not match the output contract")
    rows = {}
    for record in reader:
        row: dict = dict(zip(header, record, strict=True))
        for column in JSON_COLUMNS:
            row[column] = json.loads(row[column])
        row["unallocated_budget_usd"] = float(row["unallocated_budget_usd"])
        rows[row["case_id"]] = row
    return problems, rows
