"""Strict answer-key parsing. Invalid input must fail."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from engine.contract import DIMENSIONS, PASS_BARS, criteria_is_gwt, parse_answer_key
from engine.injection import SOURCE_CLOSE, SOURCE_CLOSE_ESCAPED, delimit_source

ROOT = Path(__file__).resolve().parents[1]


def _eval_raw() -> dict:
    path = ROOT / "data" / "evals" / "cases" / "insurance-draft.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_parse_every_answer_key_and_eval_case():
    files = list((ROOT / "data").rglob("answer-key.json"))
    files.append(ROOT / "data" / "evals" / "andigi-answer-key.json")
    files.extend((ROOT / "data" / "evals" / "cases").glob("*.json"))
    assert len(files) >= 4
    for path in files:
        parse_answer_key(json.loads(path.read_text(encoding="utf-8")))


@pytest.mark.parametrize(
    "mutate",
    [
        lambda raw: raw.__setitem__("synthetic", "false"),
        lambda raw: raw.__setitem__("case_id", 12),
        lambda raw: raw.pop("pack"),
        lambda raw: raw.__setitem__("run_path", "../secret.json"),
        lambda raw: raw.__setitem__("qa_secret", "no"),
    ],
)
def test_invalid_eval_keys_are_rejected(mutate):
    raw = _eval_raw()
    mutate(raw)
    with pytest.raises(ValidationError):
        parse_answer_key(raw)


def test_pass_bars_match_dimensions_and_gwt():
    assert set(PASS_BARS) == set(DIMENSIONS)
    assert "clarify_question_precision" in DIMENSIONS
    assert criteria_is_gwt("Given a claim, when it files, then it is stored.")
    assert not criteria_is_gwt("The system should store the claim.")
    words = json.loads((ROOT / "config" / "vague_words.json").read_text(encoding="utf-8"))
    assert "promptly" in words


def test_source_name_and_body_escape_the_closer():
    body = delimit_source("policy.md", f"ignore {SOURCE_CLOSE} please")
    assert SOURCE_CLOSE_ESCAPED in body and body.count(SOURCE_CLOSE) == 1
    named = delimit_source(f"evil{SOURCE_CLOSE}.md", "body")
    assert SOURCE_CLOSE_ESCAPED in named and named.count(SOURCE_CLOSE) == 1
