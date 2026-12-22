"""Per-model rate limits and the daily budget that survives a restart."""

import json
import time

import pytest

from campaign_agent.llm import DailyCapReached
from campaign_agent.llm.pacing import Pacer
from campaign_agent.llm.settings import Limits, endpoints_from_env
from campaign_agent.llm.usage import STAMP, UsageLog, last_daily_reset

GEMMA, FLASH = "gemma-4-31b-it", "gemini-3.8-flash"


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def pacer(tmp_path, clock):
    return Pacer(UsageLog(tmp_path / "usage.jsonl", "test"), clock.sleep, clock)


def test_tokens_and_requests_per_minute_are_respected(pacer, clock):
    limits = Limits(rpm=2, tpm=10_000)
    pacer.reserve("gemini", GEMMA, limits, 6000)
    pacer.reserve("gemini", GEMMA, limits, 6000)  # 12K tokens do not fit one minute
    assert clock.now >= 60
    at = clock.now
    pacer.reserve("gemini", GEMMA, limits, 100)
    assert clock.now == at
    pacer.reserve("gemini", GEMMA, limits, 100)  # a third request does not fit 2 per minute
    assert clock.now >= at + 60


def test_a_corrected_token_count_frees_room(pacer, clock):
    limits = Limits(rpm=10, tpm=10_000)
    pacer.reserve("gemini", GEMMA, limits, 9000).tokens = 1000
    pacer.reserve("gemini", GEMMA, limits, 8000)
    assert clock.now == 0


def test_each_model_has_its_own_minute_and_day(pacer, clock):
    pacer.reserve("gemini", GEMMA, Limits(rpm=1), 10)
    flash = Limits(rpm=10, rpd=2)
    pacer.reserve("gemini", FLASH, flash, 10)
    pacer.reserve("gemini", FLASH, flash, 10)
    assert clock.now == 0
    with pytest.raises(DailyCapReached):
        pacer.reserve("gemini", FLASH, flash, 10)


def test_the_daily_budget_survives_a_restart(tmp_path, clock):
    log = UsageLog(tmp_path / "usage.jsonl", "test")
    limits = Limits(rpm=10, rpd=1)
    Pacer(log, clock.sleep, clock).reserve("gemini", FLASH, limits, 10)
    with pytest.raises(DailyCapReached):
        Pacer(log, clock.sleep, clock).reserve("gemini", FLASH, limits, 10)


def test_requests_since_the_reset_count_attempts_and_skip_cache_hits(tmp_path):
    path = tmp_path / "usage.jsonl"
    row = {"provider": "gemini", "model_requested": FLASH, "cached": False, "attempts": 2}
    today = time.strftime(STAMP, time.gmtime(last_daily_reset() + 60))
    rows = [{**row, "ts": today}, {**row, "ts": today, "cached": True}, {**row, "ts": "2020-01-01T00:00:00Z"}]
    path.write_text("\n".join(map(json.dumps, rows)) + '\n{"cut off', encoding="utf-8")
    assert UsageLog(path, "test").requests_since_reset("gemini", FLASH) == 2


@pytest.mark.parametrize(
    ("now", "reset"),
    [
        (1797163200, "2026-12-13T08:00"),  # 12:00 UTC in winter: midnight PST is 08:00 UTC
        (1784030400, "2026-07-14T07:00"),  # 12:00 UTC in summer: midnight PDT is 07:00 UTC
    ],
)
def test_the_daily_reset_is_midnight_pacific(now, reset):
    assert time.strftime("%Y-%m-%dT%H:%M", time.gmtime(last_daily_reset(now))) == reset


def test_models_and_limits_come_from_the_environment(monkeypatch):
    for name in ("LLM_PROVIDER", "PLANNER_MODEL", "JUDGE_MODEL", "PLANNER_TPM", "PLANNER_RPM", "PLANNER_RPD"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VISION_MODEL", GEMMA)
    monkeypatch.setenv("VISION_RPM", "5")
    monkeypatch.setenv("FALLBACK_PROVIDERS", "nvidia")
    gemini, nvidia = endpoints_from_env()
    assert gemini.models == {"planner": GEMMA, "vision": GEMMA, "judge": "gemini-3.5-flash-lite"}
    assert gemini.limits_for(GEMMA).rpm == 5  # two roles on one model share the lower limit
    assert set(nvidia.models.values()) == {nvidia.provider.default_model}
