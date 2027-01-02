"""Landing list skips recorded runs that lack stages.grade_round1."""

from __future__ import annotations

import json

from engine.pipeline import list_runs


def test_list_runs_requires_grade_round1():
    names = {path.name for path in list_runs()}
    assert "real-andigi-deepseek.json" in names
    assert "demo-andigi.json" in names
    assert "northwind-sample.json" not in names
    assert "support-sample.json" not in names


def test_listed_runs_have_grade_round1():
    for path in list_runs():
        data = json.loads(path.read_text(encoding="utf-8"))
        assert "grade_round1" in (data.get("stages") or {})
