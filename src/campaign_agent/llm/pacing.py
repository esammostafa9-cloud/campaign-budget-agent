"""Rate limiting: a sliding 60-second window per model, plus a daily request budget that survives restarts."""

from __future__ import annotations

import json
import threading
import time
from collections import deque
from collections.abc import Callable

from campaign_agent.llm.errors import DailyCapReached
from campaign_agent.llm.settings import Limits
from campaign_agent.llm.usage import UsageLog, last_daily_reset

WINDOW_S = 60.0


class Slot:
    """One reserved call: when it started and how many tokens it is expected to use (corrected afterwards)."""

    __slots__ = ("started", "tokens")

    def __init__(self, started: float, tokens: int):
        self.started, self.tokens = started, tokens


class Pacer:
    def __init__(self, log: UsageLog, sleep: Callable[[float], None], clock: Callable[[], float]):
        self._log, self._sleep, self._clock = log, sleep, clock
        self._lock = threading.Lock()
        self._windows: dict[tuple[str, str], deque[Slot]] = {}
        self._used_today: dict[tuple[str, str], int] = {}

    def reserve(self, provider: str, model: str, limits: Limits, tokens: int) -> Slot:
        """Wait until one more call of about this many tokens fits the model's limits, then reserve it."""
        while True:
            with self._lock:
                self._check_daily_budget(provider, model, limits)
                now = self._clock()
                window = self._windows.setdefault((provider, model), deque())
                while window and window[0].started <= now - WINDOW_S:
                    window.popleft()
                wait = _wait(window, now, limits, tokens)
                if wait <= 0:
                    slot = Slot(now, tokens)
                    window.append(slot)
                    self._count(provider, model, limits)
                    return slot
            self._sleep(wait + 0.05)

    def _check_daily_budget(self, provider: str, model: str, limits: Limits) -> None:
        if limits.rpd is None:
            return
        key = (provider, model)
        if key not in self._used_today:
            logged = self._log.requests_since_reset(provider, model)
            self._used_today[key] = max(logged, self._read_counter().get(model, 0))
        if self._used_today[key] >= limits.rpd:
            raise DailyCapReached(
                f"{model}: {self._used_today[key]} of our {limits.rpd} requests/day used since the last reset "
                "(midnight Pacific time)"
            )

    def _count(self, provider: str, model: str, limits: Limits) -> None:
        """Count every attempt, failed ones included, because Google does."""
        if limits.rpd is None:
            return
        self._used_today[provider, model] += 1
        counter = self._read_counter()
        counter[model] = max(self._used_today[provider, model], counter.get(model, 0))
        self._counter_path().write_text(json.dumps(counter), encoding="utf-8")

    def _counter_path(self):
        day = time.strftime("%Y%m%dT%H", time.gmtime(last_daily_reset()))
        return self._log.path.parent / f"requests-{day}.json"

    def _read_counter(self) -> dict[str, int]:
        try:
            return json.loads(self._counter_path().read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}


def _wait(window: deque[Slot], now: float, limits: Limits, tokens: int) -> float:
    """Seconds until the oldest calls have left the window and this one fits."""
    wait = window[0].started + WINDOW_S - now if len(window) >= limits.rpm else 0.0
    if limits.tpm and window:
        over = sum(slot.tokens for slot in window) + tokens - limits.tpm
        for slot in window:
            if over <= 0:
                break
            over -= slot.tokens
            wait = max(wait, slot.started + WINDOW_S - now)
    return wait
