"""Export zip stays Draft until approval and keeps restate artifacts."""

from __future__ import annotations

import io
import json
import zipfile

from pathlib import Path

from engine.export_github import github_bundle, render_export
from engine.slice1 import load_bundled_run


def test_export_before_approval_is_not_empty():
    run = load_bundled_run("insurance")
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    payload = github_bundle(spec, run, [], [], None, None, None)
    assert payload, "blocking export must not return empty bytes before approval"


def test_export_includes_restate_deferred_and_answers():
    run = load_bundled_run("insurance")
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    payload = github_bundle(
        spec,
        run,
        [],
        [],
        None,
        None,
        None,
        restate="# Restate card\n",
        deferred={"Q1": {"owner": "ops", "due": "2027-01-10"}},
        answers={"Q2": "Keep human review"},
    )
    names = zipfile.ZipFile(io.BytesIO(payload)).namelist()
    assert "restate.md" in names
    assert "deferred.json" in names
    assert "answers.json" in names
    data = zipfile.ZipFile(io.BytesIO(payload))
    assert json.loads(data.read("deferred.json"))["Q1"]["owner"] == "ops"
    assert json.loads(data.read("manifest.json"))["approval_state"] == "Draft"


def test_app_render_export_is_gated():
    text = Path("engine/export_github.py").read_text(encoding="utf-8")
    assert "signoff_allowed" in text
    assert "Export GitHub bundle is blocked until approval" in text
    assert "render_export" in Path("app.py").read_text(encoding="utf-8")


class _St:
    def __init__(self):
        self.warning_text = ""
        self.downloaded = False

    def warning(self, text):
        self.warning_text = text

    def download_button(self, *args, **kwargs):
        self.downloaded = True


def test_render_export_blocks_unapproved_run():
    run = load_bundled_run("insurance")
    run.setdefault("stages", {})["grade_round2"] = {"verdict": "NEEDS_REVISION"}
    st_mod = _St()
    render_export(st_mod, run)
    assert st_mod.downloaded is False
    assert "blocked" in st_mod.warning_text.lower()
