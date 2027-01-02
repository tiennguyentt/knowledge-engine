from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine.llm import FALLBACK_BASE_URL, FALLBACK_MODEL, apply_env_pair, load_llm_defaults
from engine.models import ModelConfigError, load_models

ROOT = Path(__file__).resolve().parents[1]


def _dump(tmp_path: Path, raw: object) -> Path:
    path = tmp_path / "models.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def _raw() -> dict:
    return json.loads((ROOT / "config" / "models.json").read_text(encoding="utf-8"))


def test_models_reject_unsafe_values(tmp_path: Path, monkeypatch):
    cfg = load_models()
    assert cfg["writer"]["family"].casefold() != cfg["judge"]["family"].casefold()
    model, base_url = load_llm_defaults()
    assert model and base_url.startswith("http")
    assert load_llm_defaults(tmp_path / "missing.json") == (FALLBACK_MODEL, FALLBACK_BASE_URL)
    gemini = "https://generativelanguage.googleapis.com/v1beta"
    monkeypatch.delenv("KNOWLEDGE_ENGINE_MODEL", raising=False)
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    assert apply_env_pair("gemini-x", gemini) == ("gemini-x", gemini)
    monkeypatch.setenv("KNOWLEDGE_ENGINE_MODEL", "deepseek/deepseek-chat")
    assert apply_env_pair("gemini-x", gemini) == ("gemini-x", gemini)
    cases = []
    raw = _raw(); raw["judge"]["family"] = raw["writer"]["family"].swapcase(); cases.append((raw, "families"))
    raw = _raw(); raw["judge"]["id"] = raw["writer"]["id"]; raw["judge"]["family"] = "other-family"; cases.append((raw, "families"))
    raw = _raw(); raw["writer"]["tier"] = "paid"; raw["owner_paid_approval"] = "false"; cases.append((raw, "approval"))
    raw = _raw(); raw["limits"] = dict(raw["limits"]); raw["limits"]["run_tokens"] = -1; cases.append((raw, "negative"))
    raw = _raw(); del raw["writer"]["provider"]; cases.append((raw, "provider"))
    raw = _raw(); raw["limits"] = dict(raw["limits"]); raw["limits"]["run_tokens"] = float("nan"); cases.append((raw, "finite"))
    raw = _raw(); raw["writer"]["family"] = raw["writer"]["family"] + " "; cases.append((raw, "space"))
    for payload, match in cases:
        with pytest.raises(ModelConfigError, match=match):
            load_models(_dump(tmp_path, payload))
    with pytest.raises(ModelConfigError, match="object"):
        load_models(_dump(tmp_path, []))
    with pytest.raises(ModelConfigError, match="finite"):
        load_llm_defaults(_dump(tmp_path, cases[-2][0]))
    raw = _raw(); raw["writer"]["tier"] = "paid"; raw["owner_paid_approval"] = True
    load_models(_dump(tmp_path, raw))
