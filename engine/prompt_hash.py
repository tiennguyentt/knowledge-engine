"""Hash prompts, output schemas, and model settings for the CI eval command."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from engine.models import load_models
from engine.settings import DEFAULT_BASE_URL

ROOT = Path(__file__).resolve().parent.parent
PROMPT_FILES = (
    ROOT / "engine" / "stages.py",
    ROOT / "engine" / "debate.py",
    ROOT / "engine" / "injection.py",
)
SCHEMA_FILE = ROOT / "engine" / "schemas.py"
MODELS_FILE = ROOT / "config" / "models.json"


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_text(text: str) -> str:
    return _sha256_bytes(text.encode("utf-8"))


def model_settings() -> dict:
    models = load_models()
    return {
        "writer_model": models["writer"]["id"],
        "writer_family": models["writer"]["family"],
        "judge_model": models["judge"]["id"],
        "judge_family": models["judge"]["family"],
        "models_file": hashlib.sha256(MODELS_FILE.read_bytes()).hexdigest(),
        "base_url": DEFAULT_BASE_URL,
    }


def current_manifest() -> dict:
    prompt_blob = b"".join(path.read_bytes() for path in PROMPT_FILES)
    schema_blob = SCHEMA_FILE.read_bytes()
    settings = model_settings()
    settings_blob = json.dumps(settings, sort_keys=True).encode("utf-8")
    parts = {
        "prompts": _sha256_bytes(prompt_blob),
        "schemas": _sha256_bytes(schema_blob),
        "model_settings": _sha256_bytes(settings_blob),
    }
    combined = _sha256_text(json.dumps(parts, sort_keys=True))
    return {
        "parts": parts,
        "combined": combined,
        "model_settings": settings,
    }


def check_manifest(path: Path) -> None:
    stored = json.loads(path.read_text(encoding="utf-8"))
    current = current_manifest()
    if stored.get("combined") != current["combined"]:
        raise SystemExit(
            "prompt hash mismatch: CI needs a live evaluation or new recordings"
        )


def main() -> None:
    check_manifest(ROOT / "data" / "evals" / "recording-manifest.json")


if __name__ == "__main__":
    main()
