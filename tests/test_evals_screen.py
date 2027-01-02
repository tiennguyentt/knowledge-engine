"""Evals view names Fail, survives missing runs, and does not invent independence."""

from __future__ import annotations

from engine.evals_view import _status, evals_view
from engine.model_card import build_model_card, family_of


def test_failing_gate_reads_fail_not_below_bar():
    assert _status(0.1, 0.95, "min") == "Fail"
    assert "Below bar" not in evals_view({"cases": [{"case_id": "x", "dimensions": {"citation_support_precision": 0.1}}], "development_set_average": {"citation_support_precision": 0.1, "source_claim_coverage": 1, "planted_conflict_recall": 1, "missing_fact_handling": 1, "acceptance_criteria_testability": 1, "false_ready_rate": 0, "requirement_criteria_consistency": 1, "unconfirmed_assumption_rate": 0}})["rows"][0]["status"]


def test_gate3_is_not_proven_without_human_labels():
    view = evals_view()
    row = next(item for item in view["rows"] if item["id"] == "judge_calibration")
    assert row["status"] == "Not proven"
    assert row["value"] is None
    blob = " ".join([row.get("label") or "", row.get("reason") or "", str(row.get("value"))])
    assert "20 of 20" not in blob
    assert "Judge tested" not in blob


def test_evals_view_missing_run_does_not_crash():
    view = evals_view({"cases": [], "missing_runs": ["no-such-run.json"]})
    assert view["decision"] in {"Not run", "Revise", "Approve"}


def test_missing_writer_family_is_not_independent():
    assert family_of("") == ""
    card = build_model_card({"id": "", "family": ""}, {"id": "openai/gpt-4.1", "family": "openai"}, "Your key", 0, "Not proven", "Draft")
    assert card["independent"] is False
    assert card["blocks_approval"] is True


def test_missing_judge_family_is_not_independent():
    card = build_model_card({"id": "google/gemini", "family": "google"}, {"id": "", "family": ""}, "Your key", 0, "Not proven", "Draft")
    assert card["independent"] is False
    assert card["blocks_approval"] is True


def test_evals_view_lists_live_gate_labels():
    labels = {row["label"] for row in evals_view({"cases": [], "missing_runs": True})["rows"]}
    assert "Independent writer and judge" in labels
    assert "AI fixes cannot break the spec" in labels
    assert "Live runs give the same result" in labels
