"""First load of the recorded app does not import the OpenAI client."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_prompt_hash_does_not_import_the_openai_client():
    text = (ROOT / "engine" / "prompt_hash.py").read_text(encoding="utf-8")
    assert "engine.llm" not in text
    assert "openai" not in text


def test_pipeline_list_runs_does_not_load_openai():
    code = "import engine.pipeline, sys; raise SystemExit(0 if 'openai' not in sys.modules else 1)"
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_app_defers_llm_evals_and_export():
    text = (ROOT / "app.py").read_text(encoding="utf-8")
    head, _, _rest = text.partition("st.set_page_config")
    assert "from engine.llm import" not in head
    assert "from engine.evals_view import" not in head
    assert "from engine.export_github import" not in head
    assert "from engine.chat import" not in head
    assert "timemachine" not in head
    assert "from engine.settings import" in head
