"""Gate 4 rejects an improvement copied from another case."""

from __future__ import annotations

from copy import deepcopy

from engine.chat import accept_improve, propose_improve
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


def test_unknown_requirement_id_raises():
    run = load_bundled_run("insurance")
    spec = deepcopy(run["stages"]["corrected_spec"])
    try:
        propose_improve(run, spec, "R-MISSING")
    except KeyError as exc:
        assert "R-MISSING" in str(exc)
    else:
        raise AssertionError("unknown requirement id must raise")
