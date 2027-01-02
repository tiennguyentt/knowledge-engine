"""Gate 4 rejects an improvement copied from another case."""

from __future__ import annotations

from copy import deepcopy

from engine.chat import accept_improve, propose_improve
from engine.debate import apply_amendments
from engine.schemas import Amendment, AmendmentSet, DraftSpec, Requirement
from engine.slice1 import content_hash, load_bundled_run


def test_accept_improve_rejects_northwind_sentence_in_insurance():
    run = load_bundled_run("insurance")
    spec = deepcopy(run["stages"]["corrected_spec"])
    target = next(item for item in spec["requirements"] if item["id"] == "R1")
    before = target["statement"]
    after = deepcopy(spec)
    next(item for item in after["requirements"] if item["id"] == "R1")["statement"] = (
        before + " The risk engine scores each driver case."
    )
    result = accept_improve(
        run,
        spec,
        {"spec_hash": content_hash(spec), "after": after, "requirement_id": "R1"},
    )
    kept = next(item for item in spec["requirements"] if item["id"] == "R1")["statement"]
    assert result["applied"] is False
    assert any("another case" in item.lower() for item in result.get("gates") or [])
    assert "risk engine" not in kept
    assert kept == before


def test_empty_proposal_does_not_erase_requirements():
    run = load_bundled_run("insurance")
    spec = deepcopy(run["stages"]["corrected_spec"])
    count = len(spec["requirements"])
    result = accept_improve(run, spec, {"spec_hash": content_hash(spec), "after": {"requirements": []}})
    assert result["applied"] is False
    assert len(spec["requirements"]) == count


def test_unsourced_improve_keeps_sourced_text():
    run = load_bundled_run("insurance")
    spec = deepcopy(run["stages"]["corrected_spec"])
    after = deepcopy(spec)
    target = next(item for item in after["requirements"] if item["id"] == "R1")
    before = target["statement"]
    target["statement"] = before + " The claim id is stored with the notice."
    result = accept_improve(run, spec, {"spec_hash": content_hash(spec), "after": after, "requirement_id": "R1"})
    kept = next(item for item in spec["requirements"] if item["id"] == "R1")
    assert result["applied"] is False
    assert kept["statement"] == before
    assert kept.get("source_claim_ids")


def test_apply_amendments_rewrites_an_unsourced_requirement():
    spec = DraftSpec(
        feature_name="t",
        summary="s",
        out_of_scope=[],
        requirements=[Requirement(id="R1", title="t", statement="Keep this.", acceptance_criteria=["ac"], source_claim_ids=[])],
    )
    out = apply_amendments(
        spec,
        AmendmentSet(
            amendments=[Amendment(requirement_id="R1", finding_ids=["F1"], before="Keep this.", after="Keep this. New rule.", rationale="ok")],
            new_requirements=[],
            unresolved_human_decisions=[],
            summary="apply",
        ),
    )
    assert "New rule." in out.requirements[0].statement


def test_unknown_requirement_id_raises():
    run = load_bundled_run("insurance")
    spec = deepcopy(run["stages"]["corrected_spec"])
    try:
        propose_improve(run, spec, "R-MISSING")
    except KeyError as exc:
        assert "R-MISSING" in str(exc)
    else:
        raise AssertionError("unknown requirement id must raise")
