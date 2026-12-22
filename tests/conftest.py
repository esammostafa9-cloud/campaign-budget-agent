"""Shared fixtures. No test calls a real model: replies are scripted through FakeClient."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from campaign_agent.data.evidence import gather
from campaign_agent.data.request import Request, load_requests
from campaign_agent.llm import LLM
from campaign_agent.llm.settings import ROLES, Endpoint, Limits, Settings

DATASET = Path(__file__).resolve().parents[1] / "dataset"
UNPACED = Limits(rpm=1000)


def sample_ids():
    """Ids of the worked samples, or one placeholder when the dataset is absent (its tests are then skipped)."""
    path = DATASET / "sample_marketing_requests.csv"
    return [request.case_id for request in load_requests(path)] if path.exists() else ["no-dataset"]


def pytest_collection_modifyitems(items):
    """The dataset belongs to HackerRank and is not in this repository, so its tests skip when it is absent."""
    if (DATASET / "ads.sqlite").exists():
        return
    skip = pytest.mark.skip(reason="copy HackerRank's dataset/ into the repository root to run this test")
    for item in items:
        if "dataset" in item.keywords:
            item.add_marker(skip)


def completion(text='{"a": 1}', model="m", **usage):
    counts = {"prompt_tokens": 100, "completion_tokens": 20, **usage}
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        model=model,
        usage=SimpleNamespace(model_dump=lambda: counts),
    )


class FakeClient:
    """Stands in for openai.OpenAI: returns or raises the scripted outcomes in order and records each request."""

    def __init__(self, *outcomes):
        self.outcomes, self.requests = list(outcomes), []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **request):
        self.requests.append(request)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


@pytest.fixture
def make_llm(tmp_path):
    """An LLM on fake endpoints: make_llm(nvidia=client, gemini=client). `waits` records every sleep."""

    def make(model="main", limits=UNPACED, clock=None, **clients):
        endpoints = [
            Endpoint(name, "key", dict.fromkeys(ROLES, model), {model: limits}, base_url="https://example.test")
            for name in clients
        ]
        settings = Settings(
            endpoints=endpoints, max_retries=3, cache_dir=tmp_path / "llm", usage_log=tmp_path / "usage.jsonl"
        )
        waits = []
        llm = LLM(settings, clients=clients, run_id="test", sleep=waits.append, **({"clock": clock} if clock else {}))
        llm.waits = waits
        return llm

    return make


@pytest.fixture
def usage_rows(tmp_path):
    return lambda: [json.loads(line) for line in (tmp_path / "usage.jsonl").read_text().splitlines()]


@pytest.fixture(scope="session")
def requests_by_id():
    files = ("sample_marketing_requests.csv", "marketing_requests.csv")
    samples, scored = ({r.case_id: r for r in load_requests(DATASET / name)} for name in files)
    return SimpleNamespace(samples=samples, scored=scored)


@pytest.fixture
def evidence_for(requests_by_id):
    def load(case_id, samples=False):
        return gather((requests_by_id.samples if samples else requests_by_id.scored)[case_id])

    return load


def make_request(**fields):
    defaults = {
        "case_id": "case_1",
        "campaign_id": "campaign_1",
        "question": "Where should the next $100 go?",
        "as_of": "2026-06-10",
        "decision_deadline": "2026-06-12",
        "budget_usd": 100.0,
        "objective": "cost_per_outcome",
        "success_event": "order",
        "outcome_value_usd": None,
        "incentive_cost_usd": None,
        "secondary_metric": "return_rate",
        "secondary_operator": "<=",
        "secondary_limit_pct": 10.0,
    }
    return Request(**{**defaults, **fields})


class FakeTools:
    """An in-memory stand-in for the SQLite tools: ads x, y in scope_1 (and optionally more) with one delivery each."""

    def __init__(self, deliveries, scopes=None, limits=(), ab_tests=()):
        self._deliveries, self._limits, self._tests, self.calls = deliveries, list(limits), list(ab_tests), []
        caps = {"scope_1": None, **(scopes or {})}
        self._scopes = [
            {"scope_id": scope_id, "eligible": 1, "role": "client", "max_spend_usd": cap, "region": f"Market {n}"}
            for n, (scope_id, cap) in enumerate(caps.items(), 1)
        ]

    def brief(self, campaign_id):
        return "Sell more orders."

    def scopes(self, case_id):
        return self._scopes

    def campaign_ads(self, campaign_id):
        shared = {"campaign_id": campaign_id, "ad_source": "campaign", "cta": "Shop now", "media_path": None}
        return [{"ad_id": ad_id, "ad_copy": f"Copy of {ad_id}", **shared} for ad_id in ("ad_1", "ad_2", "ad_3")]

    def ads(self, ad_ids):
        return []

    def deliveries_in(self, scope_ids):
        shared = {"delivery_date": "2026-06-01", "impressions": 1000, "clicks": 50}
        return [
            {"delivery_id": f"delivery_{n}", "ad_id": ad_id, "scope_id": scope_id, "spend_usd": spend, **shared}
            for n, (ad_id, scope_id, spend, _, _) in enumerate(self._deliveries, 1)
        ]

    def deliveries(self, delivery_ids):
        return []

    def deliveries_of(self, ad_ids):
        return []

    def outcomes(self, delivery_ids):
        shared = {"event": "order", "settles_on": None}
        return [
            {"report_id": f"outcome-report_{n}", "delivery_id": f"delivery_{n}", "count": count, **shared}
            for n, (_, _, _, count, _) in enumerate(self._deliveries, 1)
        ]

    def secondary(self, delivery_ids, metric):
        return [
            {
                "report_id": f"secondary-report_{n}",
                "delivery_id": f"delivery_{n}",
                "numerator": rate,
                "denominator": None if rate is None else 100,
                "settles_on": "2026-07-01" if rate is None else None,
            }
            for n, (_, _, _, _, rate) in enumerate(self._deliveries, 1)
        ]

    def ad_limits(self, scope_ids):
        shared = {"scope_id": "scope_1", "remaining_capacity": None, "effective_on": "2026-06-05"}
        return [
            {"limit_id": f"ad-limit_{n}", "ad_id": ad_id, "max_spend_usd": cap, "reason": reason, **shared}
            for n, (ad_id, cap, reason) in enumerate(self._limits, 1)
        ]

    def ab_tests(self, delivery_ids):
        return self._tests

    def video_segments(self, delivery_ids):
        return []


TWO_ADS = [("ad_1", "scope_1", 50, 10, 5), ("ad_2", "scope_1", 50, 25, 5)]  # ad, scope, spend, orders, return %


def make_evidence(deliveries=TWO_ADS, scopes=None, limits=(), ab_tests=(), **request):
    return gather(make_request(**request), FakeTools(deliveries, scopes, limits, ab_tests))
