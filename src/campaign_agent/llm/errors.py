"""Errors a caller is expected to handle, and removal of API keys from any text that may be shown."""

from __future__ import annotations

import re
from collections.abc import Iterable

_KEY_SHAPED = re.compile(
    r"AIza[0-9A-Za-z_-]{30,}|nvapi-[0-9A-Za-z_-]{20,}|sk-or-[0-9A-Za-z_-]{20,}|sk-[0-9A-Za-z_-]{20,}"
)


class InvalidModelOutput(RuntimeError):
    """The reply still did not match the schema after one repair. The case fails; a rerun tries it again."""


class StopRun(RuntimeError):
    """No further call can succeed until someone acts, so the whole run stops. Finished work is kept."""


class DailyCapReached(StopRun):
    """A model's free daily quota is used up. Rerun after the reset."""


class KeyRejected(StopRun):
    """The provider refused the API key: it is wrong, expired or revoked. Set a new one and rerun."""


class Retryable(Exception):
    """The reply was unusable (for example empty) and the same request may be sent again."""


def scrub(text: str, keys: Iterable[str] = ()) -> str:
    """Remove the given keys, and anything key-shaped, from text before it is shown or logged."""
    for key in keys:
        if key:
            text = text.replace(key, "[redacted-key]")
    return _KEY_SHAPED.sub("[redacted-key]", text)
