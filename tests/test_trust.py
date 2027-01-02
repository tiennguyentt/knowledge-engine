"""Trust helpers fail closed."""

from __future__ import annotations

from engine.slice1 import load_bundled_run
from engine.trust import gate_score, pipeline_steps, verdict_label


def test_empty_spec_fails_gate_score():
    run = load_bundled_run("insurance")
    result = gate_score(run, {})
    assert result["passed"] is False
    assert result["value"] == 0.0


def test_verdict_is_not_approved_with_blockers():
    bars = [{"passed": False, "id": "citations"}]
    assert verdict_label(True, bars, ["blocker"] * 19) != "Approved"


def test_pipeline_steps_do_not_mark_approval_while_blocked():
    run = load_bundled_run("insurance")
    spec = {"requirements": []}
    steps = {row["id"]: row for row in pipeline_steps(run, spec, approved=True)}
    assert steps["approval"]["result"] != "Approved"
    assert steps["approval"]["state"] != "Approved"
    assert steps["checks"]["state"] != "Checks passed"
    assert steps["checks"]["result"] != "Pass"
