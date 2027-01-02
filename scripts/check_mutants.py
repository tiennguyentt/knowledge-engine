#!/usr/bin/env python3
"""Fail when a planted gate stub still lets its tests pass."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MUTANTS = (
    ("engine/pipeline.py", "def signoff_allowed", "    return True\n", "tests/test_writer_gate_wiring.py"),
    ("engine/trust.py", "def pipeline_steps", "    return []\n", "tests/test_trust.py"),
    ("engine/slice1.py", "def check_citations", "    return []\n", "tests/test_slice1.py"),
    ("engine/eval_runner.py", "def score_citation", "    return {\"score\": 1.0}\n", "tests/test_eval_runner.py"),
    ("engine/eval_runner.py", "def score_testability", "    return {\"score\": 1.0, \"good\": 1, \"total\": 1}\n", "tests/test_eval_runner.py"),
    ("engine/gates.py", "def gate_criteria_format", "    return []\n", "tests/test_gates.py"),
    ("engine/story.py", "def accept_improve", "    return spec\n", "tests/test_ai_fix_gate.py"),
    ("engine/debate.py", "def apply_amendments", "    return spec\n", "tests/test_ai_fix_gate.py"),
    ("engine/export_github.py", "def build_model_card", "    return {\"independent\": True}\n", "tests/test_evals_screen.py"),
    ("engine/slice1.py", "def section_matches", "    return True\n", "tests/test_slice1.py"),
)


def _replace_fn(text: str, marker: str, body: str) -> str | None:
    start = text.find(marker)
    if start < 0:
        return None
    end = text.find("\n", start)
    nxt = text.find("\ndef ", end)
    return text[: end + 1] + body + text[nxt if nxt >= 0 else len(text) :]


def main() -> None:
    survived = []
    killed = 0
    for rel, marker, body, test in MUTANTS:
        src, tests = ROOT / rel, ROOT / test
        if not src.is_file() or not tests.is_file():
            continue
        planted = _replace_fn(src.read_text(encoding="utf-8"), marker, body)
        if not planted:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ke"
            shutil.copytree(ROOT, dest, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__"))
            (dest / rel).write_text(planted, encoding="utf-8")
            proc = subprocess.run([sys.executable, "-m", "pytest", test, "-q", "--tb=no"], cwd=dest, capture_output=True)
            if proc.returncode == 0:
                survived.append(f"{rel}:{marker}")
            else:
                killed += 1
    if survived:
        raise SystemExit("MUTANT_SURVIVED " + ", ".join(survived))
    print("MUTANTS_KILLED", killed)


if __name__ == "__main__":
    main()
