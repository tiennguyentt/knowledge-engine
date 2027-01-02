"""Dashboard tiles and rails do not lie about scores, questions, or approval."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from engine.dashboard import decide_steps, rail_steps, score_tiles
from engine.slice1 import approval_blockers, load_bundled_run, open_questions


def _state(run: dict, **extra) -> dict:
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    state = {"run": run, "spec": spec, "answers": {}, "deferred": {}}
    state.update(extra)
    return state


def test_import_does_not_require_story():
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import engine.dashboard, sys; assert 'engine.story' not in sys.modules",
        ],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])},
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr


def test_score_tiles_are_not_empty():
    run = load_bundled_run("insurance")
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    tiles = score_tiles("insurance", run, spec)
    assert tiles
    assert any(tile["id"] != "readiness" for tile in tiles)


def test_score_tiles_mark_below_bar():
    run = load_bundled_run("insurance")
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    tiles = score_tiles("insurance", run, spec)
    under = [
        tile
        for tile in tiles
        if tile.get("threshold") is not None and float(tile["revised"]) < float(tile["threshold"])
    ]
    assert under, "recorded insurance tiles should include a score below its bar"
    assert all(tile["below"] is True for tile in under)


def test_deferred_question_is_not_answered():
    run = load_bundled_run("insurance")
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    questions = open_questions(run, spec)
    assert questions
    deferred = {question["id"]: {"owner": "ops", "due": "2027-01-10"} for question in questions}
    steps = {row["id"]: row for row in decide_steps(_state(run, deferred=deferred), approved=False)}
    assert steps["questions"]["state"] != "Answered"
    assert "deferred" in steps["questions"]["state"].lower()


def test_defer_answer_is_not_answered():
    run = load_bundled_run("insurance")
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    questions = open_questions(run, spec)
    answers = {question["id"]: "Defer" for question in questions}
    steps = {row["id"]: row for row in decide_steps(_state(run, answers=answers), approved=False)}
    assert steps["questions"]["state"] != "Answered"
    assert "deferred" in steps["questions"]["state"].lower()


def test_invalid_answer_is_not_answered():
    run = load_bundled_run("insurance")
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    questions = open_questions(run, spec)
    answers = {question["id"]: "not-an-option" for question in questions}
    steps = {row["id"]: row for row in decide_steps(_state(run, answers=answers), approved=False)}
    assert steps["questions"]["state"] != "Answered"
    assert "invalid" in steps["questions"]["state"].lower()


def test_approved_flag_does_not_override_blockers():
    run = load_bundled_run("insurance")
    state = _state(run)
    blockers = approval_blockers(state)
    assert len(blockers) >= 1
    rail = {row["id"]: row for row in rail_steps(state, approved=True)}
    assert rail["Approve"]["status"] != "Approved"
    assert rail["Plan"]["status"] == "Locked"
    decide = {row["id"]: row for row in decide_steps(state, approved=True)}
    assert decide["approve"]["state"] != "Approved"
    assert decide["approve"]["status"] != "Approved"
