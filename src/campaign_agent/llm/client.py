"""Every model call in the project goes through `LLM.chat`.

- Each role (planner, vision, judge) has one model. It moves to another only if a fallback provider is set.
- Each model has its own rate-limit bucket. A 429 waits as told; a used-up daily quota stops that model cleanly.
- Every reply is cached on disk, so a rerun resumes without repeating finished calls.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeVar

import openai
from pydantic import BaseModel, ValidationError

from campaign_agent.llm import messages as msg
from campaign_agent.llm.errors import DailyCapReached, InvalidModelOutput, KeyRejected, Retryable, scrub
from campaign_agent.llm.pacing import Pacer, Slot
from campaign_agent.llm.settings import PROVIDERS, Endpoint, Settings
from campaign_agent.llm.usage import UsageLog, token_counts

Model = TypeVar("Model", bound=BaseModel)
OUTPUT_ESTIMATE = 1500  # typical answer plus thinking, reserved until the real count is known
MAX_WAIT_S = 120.0
TRANSIENT = (openai.APIConnectionError, openai.InternalServerError, Retryable)  # timeouts are connection errors


@dataclass(frozen=True)
class Reply:
    text: str
    model: str
    provider: str
    usage: dict
    cached: bool = False
    cache_path: Path | None = None

    def json(self):
        return msg.parse_json(self.text)


@dataclass(frozen=True)
class _Call:
    """What a call is for. Goes to the usage log."""

    role: str
    case_id: str
    purpose: str


class LLM:
    def __init__(
        self,
        settings: Settings | None = None,
        clients: dict[str, Any] | None = None,
        run_id: str = "dev",
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.settings = settings or Settings()
        self.endpoints = [e for e in self.settings.endpoints if e.api_key or (clients and e.name in clients)]
        if not self.endpoints:
            names = ", ".join(PROVIDERS[e.name].key_env for e in self.settings.endpoints)
            raise RuntimeError(f"no API key set ({names}): copy .env.example to .env and add one")
        self._clients = clients or {e.name: self._connect(e) for e in self.endpoints}
        self._sleep = sleep
        self._log = UsageLog(self.settings.usage_log, run_id)
        self.pacer = Pacer(self._log, sleep, clock)
        self._capped: set[tuple[str, str]] = set()
        self.settings.cache_dir.mkdir(parents=True, exist_ok=True)

    def _connect(self, endpoint: Endpoint) -> openai.OpenAI:
        return openai.OpenAI(
            api_key=endpoint.api_key, base_url=endpoint.base_url, max_retries=0, timeout=self.settings.timeout_s
        )

    def model_for(self, role: str) -> str:
        return self.endpoints[0].models[role]

    def chat(
        self,
        role: str,
        messages: list[dict],
        *,
        case_id: str = "",
        purpose: str = "",
        json_schema: dict | None = None,
        max_tokens: int = 4000,
    ) -> Reply:
        """One reply, from the cache if this exact request was answered before."""
        call = _Call(role, case_id, purpose)
        params = {"messages": messages, "max_tokens": max_tokens, "json_schema": json_schema}
        chain = [(e.name, e.models[role]) for e in self.endpoints]
        key = hashlib.sha256(json.dumps([params, chain], sort_keys=True).encode()).hexdigest()
        path = self.settings.cache_dir / f"{key}.json"
        if path.exists():
            hit: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
            self._log_call(call, hit["provider"], hit["model"], hit["model"], cached=True)
            return Reply(**hit, cached=True, cache_path=path)

        reply = self._first_answer(call, params)
        stored: dict[str, Any] = {
            "text": reply.text,
            "model": reply.model,
            "provider": reply.provider,
            "usage": reply.usage,
        }
        path.write_text(json.dumps(stored), encoding="utf-8")
        return Reply(**stored, cache_path=path)

    def chat_json(
        self,
        role: str,
        messages: list[dict],
        schema: type[Model],
        *,
        case_id: str = "",
        purpose: str = "",
        max_tokens: int = 4000,
    ) -> tuple[Model, Reply]:
        """A reply that matches the schema. An invalid one is sent back once with the validation error."""
        json_schema = schema.model_json_schema()

        def ask(conversation: list[dict], why: str) -> Reply:
            return self.chat(
                role, conversation, case_id=case_id, purpose=why, json_schema=json_schema, max_tokens=max_tokens
            )

        reply = ask(messages, purpose)
        try:
            return schema.model_validate(reply.json()), reply
        except (json.JSONDecodeError, ValidationError) as error:
            complaint = (
                f"Your reply did not match the required JSON schema.\nError:\n{str(error)[:1500]}\n"
                f"Return only the corrected JSON object, no other text. Schema:\n{json.dumps(json_schema)}"
            )
        conversation = [
            *messages,
            {"role": "assistant", "content": reply.text[:8000]},
            {"role": "user", "content": complaint},
        ]
        repaired = ask(conversation, f"{purpose}-schema")
        try:
            return schema.model_validate(repaired.json()), repaired
        except (json.JSONDecodeError, ValidationError) as error:
            for bad in (reply, repaired):  # so that a rerun asks again instead of replaying them
                if bad.cache_path:
                    bad.cache_path.unlink(missing_ok=True)
            raise InvalidModelOutput(f"{purpose or role}: invalid after repair: {str(error)[:300]}") from error

    def _first_answer(self, call: _Call, params: dict) -> Reply:
        """Ask each endpoint in turn until one answers."""
        errors, keys, rejected = [], [e.api_key for e in self.endpoints], []
        for endpoint in self.endpoints:
            model = endpoint.models[call.role]
            if (endpoint.name, model) in self._capped:
                errors.append(f"{endpoint.name}/{model}: daily cap reached earlier in this run")
                continue
            try:
                return self._ask(endpoint, model, params, call)
            except DailyCapReached as error:
                self._capped.add((endpoint.name, model))
                errors.append(f"{endpoint.name}/{model}: daily cap ({scrub(str(error), keys)})")
            except (openai.AuthenticationError, openai.PermissionDeniedError):
                rejected.append(endpoint.provider.key_env)
                errors.append(f"{endpoint.name}: the provider rejected {endpoint.provider.key_env}")
            except (openai.APIError, Retryable) as error:
                # Scrub before cutting, so that a key split by the cut cannot slip through as a fragment.
                errors.append(f"{endpoint.name}: {type(error).__name__}: {scrub(str(error), keys)[:200]}")
        detail = "; ".join(errors)
        if len(rejected) == len(self.endpoints):
            raise KeyRejected(f"{detail}. The key is wrong, expired or revoked: put a new one in .env")
        if all((e.name, e.models[call.role]) in self._capped for e in self.endpoints):
            raise DailyCapReached(detail)
        raise RuntimeError(f"all providers failed: {detail}")

    def _ask(self, endpoint: Endpoint, model: str, params: dict, call: _Call) -> Reply:
        """Send one request to one model, retrying what is worth retrying."""
        messages = msg.fold_system_prompt(params["messages"]) if "gemma" in model.lower() else params["messages"]
        request = {"model": model, "messages": messages, "max_tokens": params["max_tokens"], "temperature": 0.0}
        if endpoint.provider.accepts_seed:
            request["seed"] = 7
        if endpoint.name == "openrouter":
            request["extra_body"] = {"usage": {"include": True}}
        estimate = msg.estimate_tokens(messages) + min(params["max_tokens"], OUTPUT_ESTIMATE)
        formats = msg.response_formats(params["json_schema"])
        attempt, retries = 0, list[str]()
        while True:
            attempt += 1
            slot = self.pacer.reserve(endpoint.name, model, endpoint.limits_for(model), estimate)
            started = time.time()
            wanted = {"response_format": formats[0]} if formats[0] else {}
            try:
                response = self._clients[endpoint.name].chat.completions.create(**request, **wanted)
                text = _answer(response)
            except openai.BadRequestError:
                if len(formats) == 1:
                    raise
                formats.pop(0)  # this endpoint does not support that response format: ask with the next one
                attempt -= 1
                continue
            except (openai.APIError, Retryable) as error:
                retries.append(str(getattr(error, "status_code", None) or type(error).__name__))
                self._wait_before_retry(error, attempt, slot)
                continue
            usage = token_counts(getattr(response, "usage", None), endpoint.provider.free)
            if usage["prompt_tokens"]:
                slot.tokens = usage["prompt_tokens"] + usage["completion_tokens"] + usage["reasoning_tokens"]
            served = response.model or model
            fields: dict[str, Any] = {"attempts": attempt, "latency_s": round(time.time() - started, 2), **usage}
            if retries:
                fields["retries"] = retries
            self._log_call(call, endpoint.name, model, served, **fields)
            return Reply(text, served, endpoint.name, usage)

    def _wait_before_retry(self, error: Exception, attempt: int, slot: Slot) -> None:
        """Sleep and return if the request is worth repeating; raise if it is not."""
        status = getattr(error, "status_code", None)
        if isinstance(error, openai.RateLimitError):
            wait = rate_limit_wait(error)
            if wait is None:
                raise DailyCapReached(_error_text(error)) from error
        else:
            if not (isinstance(error, TRANSIENT) or status in (408, 409)):
                raise error
            if not isinstance(error, Retryable) and status not in (408, 409):
                slot.tokens = 0  # overloaded or unreachable: the request was not processed, so free its tokens
            wait = min(MAX_WAIT_S / 2, 2.0**attempt) + random.uniform(0, 1)  # noqa: S311 - jitter, not security
        if attempt > self.settings.max_retries:
            raise error
        self._sleep(wait)

    def _log_call(self, call: _Call, provider: str, requested: str, served: str, cached: bool = False, **fields):
        self._log.write(
            case_id=call.case_id,
            purpose=call.purpose,
            role=call.role,
            provider=provider,
            model_requested=requested,
            model=served,
            cached=cached,
            **fields,
        )


def _answer(response: Any) -> str:
    text = msg.strip_thoughts((response.choices[0].message.content or "") if response.choices else "")
    if not text:
        raise Retryable("model returned no content")
    return text


def _error_text(error: openai.APIStatusError) -> str:
    try:
        return json.dumps(error.response.json())[:500]
    except ValueError:
        return str(error)[:500]


def rate_limit_wait(error: openai.RateLimitError) -> float | None:
    """Seconds to wait before retrying a 429, or None when it is the daily quota that is used up."""
    text = _error_text(error).lower()
    if any(phrase in text for phrase in ("per-day", "per day", "perday", "daily")):
        return None
    headers = error.response.headers
    google = re.search(r'retrydelay"?\s*[:=]\s*"?(\d+(?:\.\d+)?)s', text)  # "retryDelay": "34s"
    try:
        if headers.get("retry-after"):
            return min(MAX_WAIT_S, float(headers["retry-after"]))
        if google:
            return min(MAX_WAIT_S, float(google.group(1)) + 1)
        if headers.get("x-ratelimit-reset"):
            return max(1.0, min(MAX_WAIT_S, float(headers["x-ratelimit-reset"]) / 1000 - time.time()))
    except ValueError:
        pass
    return 15.0
