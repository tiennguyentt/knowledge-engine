"""Eval split, held-out path, and detection scoring."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine.eval_split import judge_detection, load_eval_split
from engine.held_out import HeldOutPathError, load_held_out
from engine.review_panel import panel_from_file


def test_frozen_split_loads():
    split = load_eval_split()
    assert split["quality_cases"]
    assert not set(split["quality_cases"]) & set(split["detection_cases"])


def test_judge_detection_requires_false_ready():
    defects = [{"key": "conflict:C1"}]
    with pytest.raises(ValueError, match="false_ready"):
        judge_detection(defects, {"conflict:C1"}, None)
    result = judge_detection(defects, {"conflict:C1"}, 0.0)
    assert result["passed"] is True


def test_held_out_rejects_a_path_inside_the_repo(tmp_path: Path):
    with pytest.raises(HeldOutPathError):
        load_held_out(str(Path("data").resolve()))
    empty = load_held_out("")
    assert empty["configured"] is False
    outside = tmp_path / "held"
    (outside / "cases").mkdir(parents=True)
    (outside / "index.json").write_text('{"cases": ["../secret"]}', encoding="utf-8")
    with pytest.raises(HeldOutPathError, match="case"):
        load_held_out(str(outside))


def test_review_panel_reads_the_recorded_sample():
    panel = panel_from_file()
    assert panel["seats"]
    assert panel["recall"]["planted"] >= 0
