"""Writer and judge model ids. config/models.json is the only store."""

from __future__ import annotations

import json
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "models.json"
KNOWN_PROVIDERS = ("openrouter", "gemini", "github-models")


class ModelConfigError(ValueError):
    pass


def _as_paid_approval(value: object) -> bool:
    return value is True


def _check_provider(role: str, spec: dict, providers: dict) -> None:
    provider = spec.get("provider") or "openrouter"
    if provider not in KNOWN_PROVIDERS:
        raise ModelConfigError(f"{role} provider must be openrouter, gemini, or github-models")
    if providers and provider not in providers:
        raise ModelConfigError(f"config/models.json is missing provider {provider}")


def _check_limits(limits: dict) -> None:
    for name, value in limits.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ModelConfigError(f"limit {name} must be a number")
        if value < 0:
            raise ModelConfigError(f"limit {name} must not be negative")


def load_models(path: Path | None = None) -> dict:
    raw = json.loads((path or CONFIG_PATH).read_text(encoding="utf-8"))
    writer = raw.get("writer") or {}
    judge = raw.get("judge") or {}
    providers = raw.get("providers") or {}
    if not writer.get("id") or not judge.get("id"):
        raise ModelConfigError("config/models.json must store writer and judge ids")
    if not writer.get("family") or not judge.get("family"):
        raise ModelConfigError("config/models.json must store writer and judge families")
    if str(writer["family"]).casefold() == str(judge["family"]).casefold():
        raise ModelConfigError("writer and judge must use different model families")
    _check_provider("writer", writer, providers)
    _check_provider("judge", judge, providers)
    if writer.get("tier") != "free" or judge.get("tier") != "free":
        if not _as_paid_approval(raw.get("owner_paid_approval")):
            raise ModelConfigError("paid models need the owner's approval")
    _check_limits(dict(raw.get("limits") or {}))
    return raw


def writer_model_id(path: Path | None = None) -> str:
    return load_models(path)["writer"]["id"]
