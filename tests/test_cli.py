"""The command line, end to end where no model is needed."""

import json

import pytest
from conftest import DATASET, make_evidence

from campaign_agent import cli, output
from campaign_agent.data.request import load_requests


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("CAMPAIGN_DATASET_DIR", str(DATASET))
    monkeypatch.setenv("CAMPAIGN_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv("CAMPAIGN_ENV_FILE", str(tmp_path / "no.env"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)


@pytest.mark.dataset
def test_check_reports_the_dataset_and_a_missing_key(capsys):
    assert cli.main(["check", "--samples"]) == 0
    printed = capsys.readouterr().out
    assert "requests  37" in printed
    assert "MISSING (GEMINI_API_KEY)" in printed


@pytest.mark.dataset
def test_run_without_a_key_explains_what_to_do(capsys):
    assert cli.main(["run", "--samples"]) == 1
    assert "copy .env.example to .env" in capsys.readouterr().err


@pytest.mark.dataset
def test_the_worked_plans_can_be_checked_without_a_model(tmp_path, capsys):
    _, rows = output.read(DATASET / "sample_output.csv")
    assert len(rows) == 37
    command = ["evaluate", "--samples", "--no-judge", "--output", str(DATASET / "sample_output.csv")]
    assert cli.main([*command, "--out", str(tmp_path / "reports" / "samples.md")]) == 0
    report = (tmp_path / "reports" / "samples.md").read_text(encoding="utf-8")
    assert "Verdicts: PASS (checks only) 37." in report
    assert "exact allocations 37/37" in report


@pytest.mark.dataset
def test_show_explains_one_request_without_a_model(capsys):
    assert cli.main(["show", "case_465"]) == 0
    printed = capsys.readouterr().out
    lines = {line.split()[0]: line for line in printed.splitlines() if line.startswith("ad_")}
    assert "not funded: misses the secondary limit" in lines["ad_154"]
    assert lines["ad_37"].endswith("$57")
    assert lines["ad_38"].endswith("$88")
    assert "$10 stays unallocated" in printed
    assert "only a model run reads" in printed


def test_show_json_connects_evidence_to_amounts_without_a_dataset(monkeypatch, capsys):
    evidence = make_evidence(scopes={"scope_1": 60}, limits=[("ad_2", 40, "Current clearance.")])
    monkeypatch.setattr(cli, "load_requests", lambda path, cases: [evidence.request])
    monkeypatch.setattr(cli, "gather", lambda request: evidence)

    assert cli.main(["show", "case_1", "--json"]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    data = json.loads(captured.out)
    assert data["request"]["case_id"] == "case_1"
    assert {row["row_id"]: row["ad_id"] for row in data["rows"]} == {"R1": "ad_1", "R2": "ad_2"}
    assert data["amounts"] == {"R2": 40, "R1": 20}
    assert data["unallocated_usd"] == 40
    assert sum(data["amounts"].values()) + data["unallocated_usd"] == data["request"]["budget_usd"]


@pytest.mark.dataset
def test_show_json_matches_the_worked_case(capsys):
    assert cli.main(["show", "case_465", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["request"]["case_id"] == "case_465"
    funded = {(row["ad_id"], data["amounts"].get(row["row_id"])) for row in data["rows"]}
    assert ("ad_37", 57) in funded
    assert ("ad_38", 88) in funded
    assert any(row["ad_id"] == "ad_154" and row["reason"] == "misses the secondary limit" for row in data["rows"])
    assert data["unallocated_usd"] == 10


@pytest.mark.dataset
def test_show_works_for_every_request(capsys):
    for request in load_requests(DATASET / "marketing_requests.csv"):
        assert cli.main(["show", request.case_id]) == 0
        assert request.case_id in capsys.readouterr().out


def test_a_missing_dataset_is_explained(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CAMPAIGN_DATASET_DIR", str(tmp_path / "nowhere"))
    assert cli.main(["check"]) == 1
    assert "README" in capsys.readouterr().err


@pytest.mark.parametrize("command", [["evaluate", "--samples", "--no-judge"], ["run", "--samples"]])
def test_a_folder_that_cannot_be_written_is_explained(command, monkeypatch, capsys):
    def refuse(*_):
        raise PermissionError(13, "Permission denied", "samples.md")

    monkeypatch.setattr(cli, "load_requests", refuse)
    assert cli.main(command) == 1
    printed = capsys.readouterr().err
    assert "samples.md" in printed
    assert '--user "$(id -u):$(id -g)"' in printed


def test_usage_needs_logged_calls(capsys):
    assert cli.main(["usage", "--run-id", "none", "--count", "1"]) == 1
    assert "no calls logged" in capsys.readouterr().err
