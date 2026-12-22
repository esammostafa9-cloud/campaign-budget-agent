"""The command line, end to end where no model is needed."""

import pytest
from conftest import DATASET

from campaign_agent import cli, output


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


def test_a_missing_dataset_is_explained(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CAMPAIGN_DATASET_DIR", str(tmp_path / "nowhere"))
    assert cli.main(["check"]) == 1
    assert "README" in capsys.readouterr().err


def test_usage_needs_logged_calls(capsys):
    assert cli.main(["usage", "--run-id", "none", "--count", "1"]) == 1
    assert "no calls logged" in capsys.readouterr().err
