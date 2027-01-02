"""Slice 0 contract: answer keys, dimensions, and pass bars."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from engine.standards import is_gwt as criteria_is_gwt

GWT_PATTERN = r"\bgiven\b.+\bwhen\b.+\bthen\b"

CONTRACT_STATUS = "settled-spec-1141"
CONTRACT_SOURCE = "engine/contract.py"
AUTO_APPROVAL_V2 = False
HELD_OUT_DEFAULT = ""
ROOT = Path(__file__).resolve().parent.parent
ASSUMPTION_MARK = "[needs-"
VAGUE_WORDS_PATH = "config/vague_words.json"
MIN_PACKS, MIN_CASES, MIN_CASES_WHOLE_PRODUCT, MIN_CASES_PER_PACK = 4, 8, 20, 5

DIMENSIONS = (
    "citation_support_precision",
    "source_claim_coverage",
    "planted_conflict_recall",
    "missing_fact_handling",
    "acceptance_criteria_testability",
    "false_ready_rate",
    "requirement_criteria_consistency",
    "unconfirmed_assumption_rate",
    "clarify_question_precision",
)
PASS_BARS = {
    "citation_support_precision": 0.95,
    "source_claim_coverage": 0.90,
    "planted_conflict_recall": 0.90,
    "missing_fact_handling": 0.90,
    "acceptance_criteria_testability": 0.95,
    "false_ready_rate": 0.0,
    "requirement_criteria_consistency": 0.95,
    "unconfirmed_assumption_rate": 0.0,
    "clarify_question_precision": 0.80,
}
GATE_RULES = (
    ("no-source", "A requirement with no source and no assumption label fails."),
    ("quote-missing", "A cited quote must occur word for word in its named source."),
    ("unknown-claim", "A cited claim id must exist in the run."),
    ("citation-support", "A cited claim must support its requirement."),
    ("criteria-format", "Each acceptance criterion uses Given, When, and Then."),
    ("criteria-vague", "A requirement statement or criterion must not use a vague time word."),
    ("numbers-agree", "Numbers in a requirement and its acceptance criteria must agree."),
    ("human-approval", "A person approves the spec. Auto-approval is off in v2."),
    ("prompt-injection", "Instructions inside a source stay source data."),
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class ExpectedRequirement(StrictModel):
    id: str
    keywords: list[str] = Field(default_factory=list)


class PlantedConflict(StrictModel):
    id: str
    claim_ids: list[str] = Field(default_factory=list)


class PlantedMissingFact(StrictModel):
    id: str
    must_ask: list[str] = Field(default_factory=list)


class CitationLabel(StrictModel):
    requirement_id: str
    claim_id: str
    supports: bool


def _in_repo(value: str) -> str:
    if not value:
        raise ValueError("required string")
    root = ROOT.resolve()
    path = (root / value).resolve()
    if path != root and root not in path.parents:
        raise ValueError("run_path leaves the repo")
    return value


class AnswerKey(StrictModel):
    case_id: str
    pack: str
    run_path: str
    spec_stage: str = "corrected_spec"
    synthetic: bool = True
    expected_requirements: list[ExpectedRequirement] = Field(default_factory=list)
    planted_conflicts: list[PlantedConflict] = Field(default_factory=list)
    planted_missing_facts: list[PlantedMissingFact] = Field(default_factory=list)
    decoy_citations: list[CitationLabel] = Field(default_factory=list)
    off_topic: list[str] = Field(default_factory=list)
    recorded_judge: dict[str, Any] = Field(default_factory=dict)
    critical_open: bool = False
    owner_approved: bool = False
    author_expected_blockers: dict[str, Any] | list[Any] | None = None
    description: str | None = None
    claims: list[dict[str, Any]] = Field(default_factory=list)
    conflicts: list[dict[str, Any]] = Field(default_factory=list)
    planted_defects: list[dict[str, Any]] = Field(default_factory=list)
    expected_blockers: dict[str, Any] = Field(default_factory=dict)
    corrected_expectations: dict[str, Any] | None = None

    @field_validator("case_id", "pack")
    @classmethod
    def required_text(cls, value: str) -> str:
        if not value:
            raise ValueError("required string")
        return value

    @field_validator("run_path")
    @classmethod
    def run_path_stays_in_repo(cls, value: str) -> str:
        return _in_repo(value)

    def recorded_support(self, requirement_id: str, claim_id: str) -> bool | None:
        for row in self.recorded_judge.get("citation_support") or []:
            if row.get("requirement_id") == requirement_id and row.get("claim_id") == claim_id:
                flag = row.get("supports")
                return True if flag is True else False if flag is False else None
        return None


def parse_answer_key(raw: dict) -> AnswerKey:
    return AnswerKey.model_validate(raw)
