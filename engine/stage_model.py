"""Spec stages as a state machine. Approval is blocked while a critical issue is open."""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum


class Stage(str, Enum):
    DRAFT = "draft"
    CLARIFY = "clarify"
    SPEC_APPROVED = "spec_approved"
    PLAN_APPROVED = "plan_approved"
    TASKS_APPROVED = "tasks_approved"
    EXPORTED = "exported"


READY_STAGES = {
    Stage.SPEC_APPROVED,
    Stage.PLAN_APPROVED,
    Stage.TASKS_APPROVED,
    Stage.EXPORTED,
}

EVENTS = (
    "open_clarify",
    "approve_spec",
    "approve_plan",
    "approve_tasks",
    "export",
    "edit",
    "source_change",
)


@dataclass(frozen=True)
class ReviewState:
    stage: Stage = Stage.DRAFT
    critical_open: bool = False
    failed_check: bool = False
    deferred_open: bool = False
    model_score: int = 0


class ApprovalBlocked(RuntimeError):
    pass


def blockers(state: ReviewState) -> list[str]:
    items = []
    if state.critical_open:
        items.append("A critical issue is open.")
    if state.failed_check:
        items.append("A code check failed.")
    if state.deferred_open:
        items.append("A question is deferred.")
    return items


def can_approve(state: ReviewState) -> bool:
    return not blockers(state)


def apply_event(state: ReviewState, event: str) -> ReviewState:
    if event not in EVENTS:
        raise ValueError(event)
    if event in {"edit", "source_change"}:
        return replace(state, stage=Stage.DRAFT)
    if event == "open_clarify":
        if state.stage == Stage.DRAFT:
            return replace(state, stage=Stage.CLARIFY)
        return state
    if event == "approve_spec":
        if state.stage not in {Stage.DRAFT, Stage.CLARIFY}:
            return state
        if not can_approve(state):
            raise ApprovalBlocked("; ".join(blockers(state)))
        return replace(state, stage=Stage.SPEC_APPROVED)
    if event == "approve_plan":
        if state.stage != Stage.SPEC_APPROVED:
            return state
        if not can_approve(state):
            raise ApprovalBlocked("; ".join(blockers(state)))
        return replace(state, stage=Stage.PLAN_APPROVED)
    if event == "approve_tasks":
        if state.stage != Stage.PLAN_APPROVED:
            return state
        if not can_approve(state):
            raise ApprovalBlocked("; ".join(blockers(state)))
        return replace(state, stage=Stage.TASKS_APPROVED)
    if event == "export":
        if state.stage == Stage.TASKS_APPROVED:
            return replace(state, stage=Stage.EXPORTED)
        return state
    return state


def walk_ready_with_critical() -> list[ReviewState]:
    """Return ready states reachable while a critical issue stays open."""
    start = ReviewState(critical_open=True, failed_check=False, deferred_open=False, model_score=99)
    found: list[ReviewState] = []
    queue = [start]
    seen = {start}
    while queue:
        state = queue.pop(0)
        if state.stage in READY_STAGES and state.critical_open:
            found.append(state)
            continue
        for event in EVENTS:
            try:
                nxt = apply_event(state, event)
            except ApprovalBlocked:
                continue
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return found
