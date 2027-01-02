"""Landing list skips recorded runs that lack stages.grade_round1."""

from __future__ import annotations

import json
from pathlib import Path

import engine.pipeline as pipeline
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


def test_list_runs_skips_junk_files(tmp_path, monkeypatch):
    runs = tmp_path / "runs"
    runs.mkdir()
    good = json.loads(Path("data/runs/demo-andigi.json").read_text(encoding="utf-8"))
    (runs / "ok.json").write_text(json.dumps(good), encoding="utf-8")
    (runs / "latin.json").write_bytes("caf\xe9".encode("latin-1"))
    (runs / "dir.json").mkdir()
    (runs / "broken.json").write_text("{", encoding="utf-8")
    locked = runs / "locked.json"
    locked.write_text(json.dumps(good), encoding="utf-8")
    monkeypatch.setattr(pipeline, "RUNS_DIR", runs)
    real_read = Path.read_text

    def read_text(self, encoding=None, errors=None):
        if self.name == "locked.json":
            raise OSError("permission denied")
        return real_read(self, encoding=encoding, errors=errors)

    monkeypatch.setattr(Path, "read_text", read_text)
    names = {path.name for path in pipeline.list_runs()}
    assert names == {"ok.json"}
