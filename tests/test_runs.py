"""A run that stops partway resumes from its saved cases instead of starting again."""

from types import SimpleNamespace

import pytest

from campaign_agent.llm import DailyCapReached
from campaign_agent.planning.planner import PlannedCase
from campaign_agent.runs import RunStore, run_cases

REQUESTS = [SimpleNamespace(case_id=f"case_{n}") for n in range(1, 6)]


@pytest.fixture
def store(tmp_path):
    return RunStore("run", root=tmp_path)


def planned(request):
    return PlannedCase({"case_id": request.case_id}, {"steps": []})


def run(plan, store):
    return run_cases(REQUESTS, plan, store, workers=1, log=lambda message: None)


def test_finished_cases_are_kept_and_the_rest_retried(store):
    def first(request):
        if request.case_id == "case_2":
            raise ValueError("bad reply")
        if request.case_id == "case_4":
            raise DailyCapReached("per day")
        return planned(request)

    result = run(first, store)
    assert result.stopped
    assert {"case_1", "case_3"} <= set(store.rows())
    assert not {"case_2", "case_4"} & set(store.rows())

    asked = []
    before = set(store.rows())
    result = run(lambda request: asked.append(request.case_id) or planned(request), store)
    assert set(asked) == {request.case_id for request in REQUESTS} - before
    assert len(store.rows()) == 5
    assert not result.stopped


def test_every_case_leaves_a_trace(store):
    run(planned, store)
    assert len(list(store.traces.glob("case_*.json"))) == 5


def test_a_line_cut_off_by_a_crash_is_ignored(store):
    store.save(planned(REQUESTS[0]))
    with (store.directory / "rows.jsonl").open("a", encoding="utf-8") as f:
        f.write('{"case_id": "case_2", "row": {"x"')
    assert set(store.rows()) == {"case_1"}
