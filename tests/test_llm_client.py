"""Retries, fallbacks, caching, schema repair and key hygiene of the model client."""

import httpx2
import openai
import pytest
from conftest import FakeClient, completion
from pydantic import BaseModel

from campaign_agent.llm import DailyCapReached, InvalidModelOutput, KeyRejected, scrub
from campaign_agent.llm.client import rate_limit_wait
from campaign_agent.llm.messages import IMAGE_TOKENS, estimate_tokens, fold_system_prompt, parse_json
from campaign_agent.llm.settings import Endpoint

HELLO = [{"role": "user", "content": "hi"}]
FAKE_KEY = "AIza" + "x" * 35  # built at runtime so that no key-like literal sits in the repository


class Plan(BaseModel):
    ad: str
    usd: int


def api_error(cls, status, message, headers=None, **details):
    request = httpx2.Request("POST", "https://example.test/v1/chat/completions")
    response = httpx2.Response(
        status, headers=headers or {}, json={"error": {"message": message, **details}}, request=request
    )
    return cls(message, response=response, body=None)


def rate_limited(message="too many requests", **headers):
    return api_error(openai.RateLimitError, 429, message, headers)


def test_a_per_minute_429_waits_as_told_then_succeeds(make_llm, usage_rows):
    llm = make_llm(nvidia=FakeClient(rate_limited(**{"retry-after": "7"}), completion()))
    reply = llm.chat("planner", HELLO, case_id="case_1", purpose="plan")
    assert reply.json() == {"a": 1}
    assert 7.0 in llm.waits
    logged = usage_rows()[-1]
    assert (logged["attempts"], logged["retries"], logged["case_id"]) == (2, ["429"], "case_1")
    assert (logged["prompt_tokens"], logged["cost_usd"]) == (100, 0.0)


def test_google_and_unknown_429s_have_a_wait_and_daily_ones_do_not():
    google = api_error(openai.RateLimitError, 429, "quota", details=[{"@type": "RetryInfo", "retryDelay": "34s"}])
    assert rate_limit_wait(google) == 35
    assert rate_limit_wait(rate_limited()) == 15
    assert rate_limit_wait(rate_limited("quota exceeded: requests per day")) is None


def test_a_daily_cap_moves_to_the_fallback_and_stays_there(make_llm):
    primary = FakeClient(rate_limited("requests per day"))
    backup = FakeClient(completion(), completion('{"b": 2}'))
    llm = make_llm(nvidia=primary, gemini=backup)
    assert llm.chat("planner", HELLO).provider == "gemini"
    assert llm.chat("planner", [{"role": "user", "content": "next"}]).json() == {"b": 2}
    assert len(primary.requests) == 1


def test_every_model_capped_raises_daily_cap(make_llm):
    with pytest.raises(DailyCapReached):
        make_llm(nvidia=FakeClient(rate_limited("daily limit"))).chat("planner", HELLO)


def test_overload_is_retried_and_gives_up_after_the_retry_limit(make_llm):
    def overloaded():
        return api_error(openai.InternalServerError, 503, "high demand")

    assert make_llm(nvidia=FakeClient(overloaded(), completion())).chat("planner", HELLO).text
    with pytest.raises(RuntimeError, match="all providers failed"):
        make_llm(gemini=FakeClient(*[overloaded() for _ in range(4)])).chat("planner", HELLO)


def test_a_rejected_key_stops_at_once_and_is_not_shown(make_llm):
    client = FakeClient(api_error(openai.AuthenticationError, 401, f"bad key {FAKE_KEY}"))
    with pytest.raises(KeyRejected, match="NVIDIA_API_KEY") as error:
        make_llm(nvidia=client).chat("planner", HELLO)
    assert len(client.requests) == 1
    assert "AIza" not in str(error.value)


def test_a_rejected_json_schema_falls_back_to_json_object(make_llm):
    client = FakeClient(api_error(openai.BadRequestError, 400, "response_format not supported"), completion())
    make_llm(nvidia=client).chat("planner", HELLO, json_schema={"type": "object"})
    assert [request["response_format"]["type"] for request in client.requests] == ["json_schema", "json_object"]


def test_an_empty_reply_is_retried(make_llm):
    client = FakeClient(completion(""), completion())
    assert make_llm(nvidia=client).chat("planner", HELLO).text == '{"a": 1}'
    assert len(client.requests) == 2


def test_a_repeated_request_is_answered_from_the_cache(make_llm, usage_rows):
    client = FakeClient(completion())
    llm = make_llm(nvidia=client)
    first, second = llm.chat("planner", HELLO), llm.chat("planner", HELLO)
    assert (first.cached, second.cached, len(client.requests)) == (False, True, 1)
    assert [row["cached"] for row in usage_rows()] == [False, True]


def test_an_invalid_reply_is_repaired_once(make_llm):
    client = FakeClient(completion('{"ad": "ad_1"}'), completion('{"ad": "ad_1", "usd": 5}'))
    plan, _ = make_llm(nvidia=client).chat_json("planner", HELLO, Plan, purpose="plan")
    assert plan == Plan(ad="ad_1", usd=5)
    complaint = client.requests[1]["messages"][-1]["content"]
    assert "did not match" in complaint
    assert "usd" in complaint


def test_two_invalid_replies_fail_the_case_and_are_not_cached(make_llm, tmp_path):
    llm = make_llm(nvidia=FakeClient(completion("not json"), completion('{"ad": 1}')))
    with pytest.raises(InvalidModelOutput):
        llm.chat_json("planner", HELLO, Plan)
    assert not list((tmp_path / "llm").glob("*.json"))


def test_gemma_thinking_is_removed_from_the_answer_but_counted(make_llm):
    text = '<thought>Is it {"ok": false}? No.</thought>{"ok": true}'
    client = FakeClient(completion(text, prompt_tokens=7, completion_tokens=5, total_tokens=116))
    reply = make_llm(nvidia=client).chat("planner", HELLO)
    assert reply.json() == {"ok": True}
    assert reply.usage["reasoning_tokens"] == 104


def test_seed_is_sent_only_to_providers_that_accept_it(make_llm):
    google, nvidia = FakeClient(completion()), FakeClient(completion())
    make_llm(gemini=google).chat("planner", [{"role": "user", "content": "a"}])
    make_llm(nvidia=nvidia).chat("planner", [{"role": "user", "content": "b"}])
    assert "seed" not in google.requests[0]
    assert "seed" in nvidia.requests[0]


def test_gemma_gets_the_system_prompt_inside_the_first_user_message():
    image = {"type": "image_url", "image_url": {"url": "x"}}
    messages = [
        {"role": "system", "content": "Rules."},
        {"role": "user", "content": [{"type": "text", "text": "Q"}, image]},
    ]
    folded = fold_system_prompt(messages)
    assert [message["role"] for message in folded] == ["user"]
    assert folded[0]["content"][0] == {"type": "text", "text": "Rules."}
    assert estimate_tokens(messages) == len("Rules.Q") // 3 + IMAGE_TOKENS + 20
    assert messages[1]["content"][0]["text"] == "Q"  # the caller's messages are left alone


def test_json_is_found_inside_a_fence_or_surrounding_text():
    assert parse_json('Sure:\n{"x": [1, 2]}\nDone.') == {"x": [1, 2]}
    assert parse_json('```json\n{"x": 1}\n```') == {"x": 1}


def test_keys_never_appear_in_reprs_or_scrubbed_text():
    assert "AIza" not in repr(Endpoint("gemini", FAKE_KEY, {}, {}))
    assert "AIza" not in scrub(f"bad key {FAKE_KEY} in url")
    assert scrub("token abc123 failed", ["abc123"]) == "token [redacted-key] failed"


def test_a_missing_key_names_the_variable_to_set(make_llm):
    from campaign_agent.llm import LLM
    from campaign_agent.llm.settings import Settings

    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        LLM(Settings(endpoints=[Endpoint("gemini", "", {}, {})]))
