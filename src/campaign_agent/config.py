"""Where the agent reads its data and keeps its state.

Everything is relative to the working directory unless an environment variable says otherwise, so the
same package runs from a checkout, an installed wheel or a container.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from importlib import resources  # nosemgrep: python37-compatibility-importlib2 (needs 3.11)
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Paths:
    dataset: Path
    state: Path

    @property
    def creative_notes(self) -> Path:
        return self.state / "creatives"

    @property
    def replies(self) -> Path:
        return self.state / "llm"

    @property
    def runs(self) -> Path:
        return self.state / "runs"

    @property
    def usage_log(self) -> Path:
        return self.state / "usage.jsonl"


def paths() -> Paths:
    return Paths(
        dataset=Path(os.getenv("CAMPAIGN_DATASET_DIR", "dataset")).resolve(),
        state=Path(os.getenv("CAMPAIGN_STATE_DIR", ".cache")).resolve(),
    )


def load_env() -> None:
    """Read API keys and model settings from .env. Variables that are already set win."""
    load_dotenv(os.getenv("CAMPAIGN_ENV_FILE", ".env"))


def prompt(name: str) -> str:
    return (resources.files("campaign_agent") / "prompts" / f"{name}.md").read_text(encoding="utf-8")
