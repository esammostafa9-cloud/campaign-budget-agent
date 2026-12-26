"""The command line, end to end where no model is needed."""

import pytest
from conftest import DATASET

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


@pytest.mark.dataset
def test_show_works_for_every_request(capsys):
    for request in load_requests(DATASET / "marketing_requests.csv"):
        assert cli.main(["show", request.case_id]) == 0
        assert request.case_id in capsys.readouterr().out


@pytest.mark.parametrize("command", [["check"], ["evaluate", "--no-judge"]])
def test_a_missing_dataset_is_explained(command, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CAMPAIGN_DATASET_DIR", str(tmp_path / "nowhere"))
    assert cli.main(command) == 1
    assert "See 'Demo' in the README" in capsys.readouterr().err


def test_evaluate_suggests_running_the_agent_for_a_missing_output(tmp_path, capsys):
    requests = tmp_path / "requests.csv"
    requests.touch()
    output = tmp_path / "missing.csv"
    assert cli.main(["evaluate", "--requests", str(requests), "--no-judge", "--output", str(output)]) == 1
    printed = capsys.readouterr().err
    assert "missing.csv" in printed
    assert "campaign-agent run" in printed
    assert "README" not in printed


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
