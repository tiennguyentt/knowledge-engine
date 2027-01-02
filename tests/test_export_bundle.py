"""Export zip stays Draft until approval and keeps restate artifacts."""

from __future__ import annotations

import io
import json
import zipfile

from engine.export_github import github_bundle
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
