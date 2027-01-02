"""Writer and judge config rejects unsafe values."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine.llm import FALLBACK_BASE_URL, FALLBACK_MODEL, load_llm_defaults
from engine.models import ModelConfigError, load_models

ROOT = Path(__file__).resolve().parents[1]


def _dump(tmp_path: Path, raw: dict) -> Path:
    path = tmp_path / "models.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def _raw() -> dict:
    return json.loads((ROOT / "config" / "models.json").read_text(encoding="utf-8"))


def test_shipped_models_and_llm_defaults(tmp_path: Path):
    cfg = load_models()
    assert cfg["writer"]["family"].casefold() != cfg["judge"]["family"].casefold()
    model, base_url = load_llm_defaults()
    assert model and base_url.startswith("http")
    missing_model, missing_url = load_llm_defaults(tmp_path / "missing.json")
    assert (missing_model, missing_url) == (FALLBACK_MODEL, FALLBACK_BASE_URL)


def test_family_check_is_case_insensitive(tmp_path: Path):
    raw = _raw()
    raw["judge"]["family"] = raw["writer"]["family"].swapcase()
    with pytest.raises(ModelConfigError, match="families"):
        load_models(_dump(tmp_path, raw))


def test_false_string_is_not_paid_approval(tmp_path: Path):
    raw = _raw()
    raw["writer"]["tier"] = "paid"
    raw["owner_paid_approval"] = "false"
    with pytest.raises(ModelConfigError, match="approval"):
        load_models(_dump(tmp_path, raw))
    raw["owner_paid_approval"] = True
    load_models(_dump(tmp_path, raw))


def test_negative_limits_are_rejected(tmp_path: Path):
    raw = _raw()
    raw["limits"] = dict(raw["limits"])
    raw["limits"]["run_tokens"] = -1
    with pytest.raises(ModelConfigError, match="negative"):
        load_models(_dump(tmp_path, raw))
