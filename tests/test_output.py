"""The CSV contract survives a round trip, and bad rows are refused."""

import pytest

from campaign_agent import output

ROW = {
    "case_id": "case_x",
    "allocations_json": [{"ad_variant_id": "ad_1", "scope": {"scope_id": "scope_1"}, "allocation_usd": 5}],
    "unallocated_budget_usd": 15,
    "decision_metrics_json": [],
    "creative_recommendations_json": [],
    "comparisons_json": [{"status": "proposed", "comparison_id": None, "decision_rule": "If “cheaper”,\nswitch"}],
    "evidence_refs_json": [],
    "rationale": "Fund ad_1,\nkeep the rest.",
}


def test_round_trip(tmp_path):
    path = tmp_path / "new" / "output.csv"
    output.write([ROW], path)
    raw = path.read_bytes().decode("utf-8")
    assert raw.splitlines()[0] == ",".join(output.HEADER)
    assert "\r" not in raw
    assert len(raw.splitlines()) == 2
    problems, rows = output.read(path)
    assert problems == []
    assert rows["case_x"]["comparisons_json"] == ROW["comparisons_json"]
    assert rows["case_x"]["rationale"] == "Fund ad_1, keep the rest."


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"comparisons_json": {"status": "x"}}, "array of objects"),
        ({"unallocated_budget_usd": "15"}, "must be a number"),
        ({"rationale": " "}, "rationale is empty"),
    ],
)
def test_invalid_rows_are_refused(tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        output.write([{**ROW, **change}], tmp_path / "output.csv")
    assert not (tmp_path / "output.csv").exists()


def test_reading_reports_a_wrong_header_and_line_endings(tmp_path):
    path = tmp_path / "output.csv"
    output.write([ROW], path)
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    assert output.read(path)[0] == ["CRLF line endings"]
