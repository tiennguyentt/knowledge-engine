"""Spec stage walk. Approval stays blocked while a critical issue is open."""

from __future__ import annotations

from engine.stage_model import ReviewState, apply_event, walk_ready_with_critical


def test_critical_issue_blocks_every_ready_stage():
    assert walk_ready_with_critical() == []


def test_approve_spec_from_draft():
    nxt = apply_event(ReviewState(), "approve_spec")
    assert nxt.stage.value == "spec_approved"
