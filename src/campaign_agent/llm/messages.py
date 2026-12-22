"""Building requests and reading replies: the provider quirks live here."""

from __future__ import annotations

import base64
import json
import re

IMAGE_TOKENS = 300  # rough cost of one 512 px image, for pacing only
_THOUGHT = re.compile(r"<thought>.*?</thought>", re.DOTALL)


def image_part(jpeg: bytes) -> dict:
    data = base64.b64encode(jpeg).decode()
    return {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{data}"}}


def fold_system_prompt(messages: list[dict]) -> list[dict]:
    """Gemma on the Gemini API may reject system messages: put their text at the top of the first user message."""
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    rest = [dict(m) for m in messages if m["role"] != "system"]
    if not system:
        return rest
    first = next((m for m in rest if m["role"] == "user"), None)
    if first is None:
        return [{"role": "user", "content": system}, *rest]
    if isinstance(first["content"], str):
        first["content"] = f"{system}\n\n{first['content']}"
    else:
        first["content"] = [{"type": "text", "text": system}, *first["content"]]
    return rest


def estimate_tokens(messages: list[dict]) -> int:
    """Rough input size for pacing. Gemma counts about three characters per token on this data."""
    characters = images = 0
    for message in messages:
        content = message["content"]
        for part in content if isinstance(content, list) else [{"type": "text", "text": content}]:
            if part["type"] == "image_url":
                images += 1
            else:
                characters += len(part["text"])
    return characters // 3 + images * IMAGE_TOKENS + 20


def strip_thoughts(text: str) -> str:
    """Drop Gemma's <thought>...</thought> blocks. The answer is what follows them."""
    return _THOUGHT.sub("", text).strip()


def parse_json(text: str):
    """The JSON in a reply, tolerating a code fence or text around one object."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise
        return json.loads(text[start : end + 1])


def response_formats(schema: dict | None) -> list[dict | None]:
    """What to ask for, best first. An endpoint that rejects one is asked with the next."""
    if schema is None:
        return [None]
    strict = {"type": "json_schema", "json_schema": {"name": "result", "strict": True, "schema": schema}}
    return [strict, {"type": "json_object"}, None]
