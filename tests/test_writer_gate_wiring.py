"""Writer schema and sign-off guard must be on the live path."""

from __future__ import annotations

import inspect
import json
from pathlib import Path

import pytest

from engine.debate import apply_amendments
from engine.pipeline import signoff_allowed
from engine.prompt_hash import check_manifest, current_manifest
from engine.schemas import Amendment, AmendmentSet, DraftSpec, Requirement
from engine.stages import accept_writer_payload, build_wiki
from engine.writer_schema import validate_writer_output


def test_insurance_draft_fixture_is_rejected():
    spec = json.loads(Path("data/andigi/draft-spec.json").read_text(encoding="utf-8"))
    errors = validate_writer_output(spec)
    assert errors
    with pytest.raises(ValueError):
        accept_writer_payload(spec)


def test_build_wiki_routes_sources_through_delimit():
    assert "guarded_corpus" in inspect.getsource(build_wiki)


def test_signoff_blocked_on_gate_errors():
    run = {"stages": {"gate": {"errors": ["x"]}, "grade_round2": {"verdict": "SATISFIED"}}}
    assert signoff_allowed(run) is False
    for verdict in ("", "UNAPPROVED", "UNKNOWN", "FAILED", "DEFERRED"):
        assert signoff_allowed({"stages": {"grade_round2": {"verdict": verdict}}}) is False


def test_plain_amendment_with_empty_before_still_applies():
    spec = DraftSpec(feature_name="t", summary="s", out_of_scope=[], requirements=[Requirement(id="R1", title="t", statement="Keep this.", acceptance_criteria=["ac"], source_claim_ids=["W1"])])
    amendments = AmendmentSet(amendments=[Amendment(requirement_id="R1", finding_ids=["F1"], before="", after="Appended rule.", rationale="arbiter")], new_requirements=[], unresolved_human_decisions=[], summary="plain append")
    out = apply_amendments(spec, amendments)
    assert "Appended rule." not in out.requirements[0].statement
    assert out.requirements[0].source_claim_ids == ["W1"]


def test_ci_runs_prompt_hash_check():
    assert "python -m engine.prompt_hash" in Path(".github/workflows/ci.yml").read_text(encoding="utf-8")


def test_stored_manifest_matches_current_prompts():
    check_manifest(Path("data/evals/recording-manifest.json"))


def test_prompt_hash_fails_on_drift(tmp_path):
    path = tmp_path / "recording-manifest.json"
    data = current_manifest()
    data["combined"] = "0" * 64
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SystemExit, match="prompt hash mismatch"):
        check_manifest(path)


def test_app_calls_signoff_allowed():
    text = Path("app.py").read_text(encoding="utf-8")
    assert "signoff_allowed" in text
    assert "accept_writer_payload" in Path("engine/stages.py").read_text(encoding="utf-8")
