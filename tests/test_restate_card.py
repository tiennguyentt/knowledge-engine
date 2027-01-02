"""Restate card and write_docs confirm."""

from __future__ import annotations

import pytest

from engine.restate import restate_markdown, restatement, write_count, write_docs, reset_writes
from engine.slice1 import load_bundled_run


def test_write_docs_waits_for_confirm():
    reset_writes()
    with pytest.raises(PermissionError, match="confirm"):
        write_docs("insurance")
    assert write_count() == 0
    write_docs("insurance", confirmed=True)
    assert write_count() == 1


def test_restate_card_has_decisions_table():
    run = load_bundled_run("insurance")
    card = restatement(run, "insurance")
    text = restate_markdown(card)
    assert "## Decisions" in text
    assert "| ID | Decision | Rationale | Source |" in text
