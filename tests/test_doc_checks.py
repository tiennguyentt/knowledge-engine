"""Document checks reject blank and duplicate decision IDs."""

from __future__ import annotations

from pathlib import Path

import pytest

from engine.doc_checks import check_doc, check_doc_set, check_restate_card, source_text


def _prd(decision_rows: str) -> str:
    return f"""# PRD

| Field | Value |
| --- | --- |
| Status | Draft |
| Parent document | None |

## Change history

| Date | Change |
| --- | --- |
| 2026-01-01 | Draft |

## Decisions

| ID | Decision | Options | Chosen | Why | Who | Source | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
{decision_rows}
"""


def test_blank_decision_id_fails():
    result = check_doc("prd", {"prd": _prd('|  | Pick | a / b | a | why | PM | Open question for engineer | proposed |')})
    assert any("blank decision ID" in item for item in result["failures"])


def test_duplicate_decision_id_fails():
    rows = (
        "| D1 | Pick | a / b | a | why | PM | Open question for engineer | proposed |\n"
        "| D1 | Other | a / b | b | why | PM | Open question for engineer | proposed |"
    )
    result = check_doc("prd", {"prd": _prd(rows)})
    assert any("duplicate decision ID" in item for item in result["failures"])


def test_open_question_without_quote_is_allowed():
    result = check_doc(
        "prd",
        {"prd": _prd("| D1 | Pick | a / b | a | why | PM | Open question for engineer | proposed |")},
    )
    assert not any("no source quote" in item for item in result["failures"])


def test_missing_doc_key_raises():
    with pytest.raises(KeyError, match="missing doc keys"):
        check_doc_set({"prd": "# PRD"})


def test_missing_pack_dir_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError, match="pack dir missing"):
        check_doc_set(
            {name: "# " + name for name in ("prd", "sad", "hld", "lld", "tasks")},
            pack=tmp_path / "no-pack",
        )


def test_restate_card_is_checked():
    text = Path("data/docset/generated/insurance/restate.md").read_text()
    assert check_restate_card(text) == []
    assert check_restate_card("no heading") != []


def test_source_text_stays_inside_the_pack():
    assert source_text("../secret.md") is None
