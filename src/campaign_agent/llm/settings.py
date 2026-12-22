"""Providers, one model per role, and the pace each model may be called at. All of it can be set in .env."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from campaign_agent.config import paths

ROLES = ("planner", "vision", "judge")


@dataclass(frozen=True)
class Limits:
    rpm: float
    tpm: float | None = None  # input + output + thinking tokens per minute; None = not paced on tokens
    rpd: int | None = None  # requests per day; None = not counted

    def tightest(self, other: Limits) -> Limits:
        """Two roles on one model share the provider's bucket, so the lower limit applies to both."""
        return Limits(min(self.rpm, other.rpm), _lowest(self.tpm, other.tpm), _lowest(self.rpd, other.rpd))


def _lowest(a, b):
    return min((x for x in (a, b) if x is not None), default=None)


@dataclass(frozen=True)
class Provider:
    base_url: str
    key_env: str
    default_model: str
    limits: Limits
    free: bool = True
    accepts_seed: bool = True


PROVIDERS = {
    "gemini": Provider(
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        key_env="GEMINI_API_KEY",
        default_model="gemma-4-31b-it",
        limits=Limits(rpm=25, tpm=14_000),
        accepts_seed=False,  # Google's endpoint answers 400 to "seed"
    ),
    "nvidia": Provider(
        base_url="https://integrate.api.nvidia.com/v1",
        key_env="NVIDIA_API_KEY",
        default_model="nvidia/nemotron-3.5-super-vl-120b-a12b",
        limits=Limits(rpm=35),
    ),
    "openrouter": Provider(
        base_url="https://openrouter.ai/api/v1",
        key_env="OPENROUTER_API_KEY",
        default_model="nvidia/nemotron-3.5-super-vl:free",
        limits=Limits(rpm=15),
        free=False,
    ),
}

# Kept below the Google AI Studio free tier. Override per role in .env: PLANNER_TPM, VISION_RPD, JUDGE_RPM...
MODEL_LIMITS = {
    "gemma-4-31b-it": Limits(rpm=25, tpm=14_000, rpd=14_000),  # free tier: 30 RPM, 16K TPM, 14,400 RPD
    "gemini-3.8-flash": Limits(rpm=4, tpm=200_000, rpd=18),  # free tier: 250K TPM, 20 RPD
    "gemini-3.5-flash-lite": Limits(rpm=12, tpm=200_000, rpd=450),  # free tier: 500 RPD
}
DEFAULT_MODELS = {"planner": "gemma-4-31b-it", "vision": "gemini-3.8-flash", "judge": "gemini-3.5-flash-lite"}


@dataclass(frozen=True)
class Endpoint:
    """One provider as configured for this run."""

    name: str
    api_key: str = field(repr=False)  # never shown in reprs, logs or errors
    models: dict[str, str]  # role -> model id
    limits: dict[str, Limits]  # model id -> pace
    base_url: str = ""

    @property
    def provider(self) -> Provider:
        return PROVIDERS[self.name]

    def limits_for(self, model: str) -> Limits:
        return self.limits.get(model, self.provider.limits)


def _role_limits(role: str, model: str, provider: Provider) -> Limits:
    base = MODEL_LIMITS.get(model, provider.limits)
    rpm, tpm, rpd = (os.getenv(f"{role.upper()}_{name}") for name in ("RPM", "TPM", "RPD"))
    return Limits(
        rpm=float(rpm) if rpm else base.rpm,
        tpm=float(tpm) if tpm else base.tpm,
        rpd=int(rpd) if rpd else base.rpd,
    )


def endpoint(name: str, models: dict[str, str]) -> Endpoint:
    provider = PROVIDERS[name]
    limits: dict[str, Limits] = {}
    for role, model in models.items():
        own = _role_limits(role, model, provider)
        limits[model] = own.tightest(limits[model]) if model in limits else own
    return Endpoint(
        name=name,
        api_key=os.getenv(provider.key_env, ""),
        models=models,
        limits=limits,
        base_url=os.getenv(f"{name.upper()}_BASE_URL") or provider.base_url,
    )


def endpoints_from_env() -> list[Endpoint]:
    """The primary provider, then any FALLBACK_PROVIDERS. Fallbacks are off unless they are listed there."""
    primary = os.getenv("LLM_PROVIDER", "gemini")
    defaults = DEFAULT_MODELS if primary == "gemini" else dict.fromkeys(ROLES, PROVIDERS[primary].default_model)
    endpoints = [endpoint(primary, {role: os.getenv(f"{role.upper()}_MODEL") or defaults[role] for role in ROLES})]
    for name in filter(None, (n.strip() for n in os.getenv("FALLBACK_PROVIDERS", "").split(","))):
        if name != primary:
            model = os.getenv(f"{name.upper()}_MODEL") or PROVIDERS[name].default_model
            endpoints.append(endpoint(name, dict.fromkeys(ROLES, model)))
    return endpoints


@dataclass(frozen=True)
class Settings:
    endpoints: list[Endpoint] = field(default_factory=endpoints_from_env)
    max_retries: int = field(default_factory=lambda: int(os.getenv("LLM_MAX_RETRIES", "5")))
    timeout_s: float = field(default_factory=lambda: float(os.getenv("LLM_TIMEOUT_S", "180")))
    cache_dir: Path = field(default_factory=lambda: paths().replies)
    usage_log: Path = field(default_factory=lambda: paths().usage_log)
