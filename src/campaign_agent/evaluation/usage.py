"""usage_report.md: calls, tokens and cost per model, summed from the usage log."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass


@dataclass
class ModelUsage:
    calls: int = 0
    cache_hits: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    calls_without_cost: int = 0

    @property
    def tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def add(self, row: dict) -> None:
        if row.get("cached"):
            self.cache_hits += 1
            return
        self.calls += 1
        self.input_tokens += row.get("prompt_tokens") or 0
        self.output_tokens += (row.get("completion_tokens") or 0) + (row.get("reasoning_tokens") or 0)
        cost = row.get("cost_usd")
        self.cost_usd += cost or 0.0
        self.calls_without_cost += cost is None


def summarise(rows: list[dict]) -> dict[tuple[str, str], ModelUsage]:
    usage: dict[tuple[str, str], ModelUsage] = {}
    for row in rows:
        usage.setdefault((row["provider"], row["model"]), ModelUsage()).add(row)
    return usage


def render(rows: list[dict], run_ids: list[str], requests: int) -> str:
    usage, total = summarise(rows), ModelUsage()
    for row in rows:
        total.add(row)
    purposes = Counter(row.get("purpose") or "unspecified" for row in rows if not row.get("cached"))
    lines = [
        "# Token usage and cost",
        "",
        f"Runs: {', '.join(f'`{run_id}`' for run_id in run_ids)}. Requests: {requests}.",
        "",
        "Token counts are the values each provider returned. Output includes thinking tokens. Cache hits made no "
        "API call and are not counted in tokens or cost.",
        "",
        "| Provider | Model | Calls | Cache hits | Input tokens | Output tokens | Total tokens | Cost (USD) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
        *(_line(provider, f"`{model}`", used) for (provider, model), used in sorted(usage.items())),
        _line("**All**", "", total),
        "",
        f"- Tokens per request: {total.tokens / requests:,.0f}",
        f"- Calls per request: {total.calls / requests:.2f}",
        f"- Cost per request: ${total.cost_usd / requests:.6f}",
    ]
    if total.calls_without_cost:
        lines.append(f"- {total.calls_without_cost} calls returned no cost and are counted as $0.")
    lines += ["", "| Purpose | Calls |", "|---|---:|", *(f"| {p} | {n} |" for p, n in sorted(purposes.items()))]
    return "\n".join(lines) + "\n"


def _line(provider: str, model: str, used: ModelUsage) -> str:
    return (
        f"| {provider} | {model} | {used.calls} | {used.cache_hits} | {used.input_tokens:,} | "
        f"{used.output_tokens:,} | {used.tokens:,} | {used.cost_usd:.4f} |"
    )
