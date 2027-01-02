from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine.llm import FALLBACK_BASE_URL, FALLBACK_MODEL, load_llm_defaults
from engine.models import ModelConfigError, load_models

ROOT = Path(__file__).resolve().parents[1]


def _dump(tmp_path: Path, raw: object) -> Path:
    path = tmp_path / "models.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def _raw() -> dict:
    return json.loads((ROOT / "config" / "models.json").read_text(encoding="utf-8"))


def test_models_reject_unsafe_values(tmp_path: Path):
    cfg = load_models()
    assert cfg["writer"]["family"].casefold() != cfg["judge"]["family"].casefold()
    model, base_url = load_llm_defaults()
    assert model and base_url.startswith("http")
    assert load_llm_defaults(tmp_path / "missing.json") == (FALLBACK_MODEL, FALLBACK_BASE_URL)
    raw = _raw()
    raw["judge"]["family"] = raw["writer"]["family"].swapcase()
    with pytest.raises(ModelConfigError, match="families"):
        load_models(_dump(tmp_path, raw))
    raw = _raw()
    raw["judge"]["id"] = raw["writer"]["id"]
    raw["judge"]["family"] = "other-family"
    with pytest.raises(ModelConfigError, match="families"):
        load_models(_dump(tmp_path, raw))
    raw = _raw()
    raw["writer"]["tier"] = "paid"
    raw["owner_paid_approval"] = "false"
    with pytest.raises(ModelConfigError, match="approval"):
        load_models(_dump(tmp_path, raw))
    raw["owner_paid_approval"] = True
    load_models(_dump(tmp_path, raw))
    raw = _raw()
    raw["limits"] = dict(raw["limits"])
    raw["limits"]["run_tokens"] = -1
    with pytest.raises(ModelConfigError, match="negative"):
        load_models(_dump(tmp_path, raw))
    with pytest.raises(ModelConfigError, match="object"):
        load_models(_dump(tmp_path, []))
    raw = _raw()
    del raw["writer"]["provider"]
    with pytest.raises(ModelConfigError, match="provider"):
        load_models(_dump(tmp_path, raw))
