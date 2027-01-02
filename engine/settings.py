"""Process settings that do not import a model client."""

from __future__ import annotations

import json
import os
from pathlib import Path

FALLBACK_MODEL = "deepseek/deepseek-chat"
FALLBACK_BASE_URL = "https://openrouter.ai/api/v1"
MODELS_CONFIG = Path(__file__).resolve().parent.parent / "config" / "models.json"
REQUEST_TIMEOUT = 120.0
SUGGESTED_MODELS = [
    "deepseek/deepseek-chat", "google/gemini-2.0-flash-001",
    "qwen/qwen-2.5-72b-instruct", "meta-llama/llama-3.3-70b-instruct",
    "nvidia/nemotron-3-super-120b-a12b:free",
    "nvidia/nemotron-3-nano-30b-a3b:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
]


def _load_dotenv() -> None:
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


def load_llm_defaults(config_path: Path | None = None) -> tuple[str, str]:
    path = config_path if config_path is not None else MODELS_CONFIG
    if not path.is_file():
        return FALLBACK_MODEL, FALLBACK_BASE_URL
    raw = json.loads(path.read_text(encoding="utf-8"))
    writer = raw.get("writer") or {}
    providers = raw.get("providers") or {}
    model = writer.get("id") or FALLBACK_MODEL
    provider = writer.get("provider") or "openrouter"
    spec = providers.get(provider) or {}
    base_url = spec.get("base_url") or spec.get("url") or FALLBACK_BASE_URL
    return model, base_url


_load_dotenv()
DEFAULT_MODEL, DEFAULT_BASE_URL = load_llm_defaults()
DEFAULT_MODEL = os.getenv("KNOWLEDGE_ENGINE_MODEL", DEFAULT_MODEL)
DEFAULT_BASE_URL = os.getenv("LLM_BASE_URL", DEFAULT_BASE_URL)
