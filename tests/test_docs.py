"""Docs helpers fail closed on empty input and unknown packs."""

from __future__ import annotations

import pytest

from engine.docs import check_sample_docs, decision_rows, docs_ready, drop_relative_doc_links, source_pack


def test_relative_markdown_doc_links_are_dropped():
    text = drop_relative_doc_links("See [SAD](sad.md) and [spec](https://example.com/spec.md).")
    assert "sad.md" not in text
    assert text == "See SAD and [spec](https://example.com/spec.md)."


def test_docs_ready_empty_is_false():
    assert docs_ready([]) is False


def test_check_sample_docs_empty_dict_does_not_pass():
    results = check_sample_docs({})
    assert results
    assert any(row.get("failures") for row in results)


def test_write_docs_loads_canonical_packs():
    from engine.restate import write_docs

    for sample_id in ("northwind", "rebalance", "graduation", "support"):
        docs = write_docs(sample_id, confirmed=True)
        assert docs["prd"]


def test_check_sample_docs_missing_pack_does_not_raise():
    results = check_sample_docs("northwind")
    assert isinstance(results, list)


def test_unknown_pack_raises():
    with pytest.raises(KeyError, match="unknown sample"):
        source_pack("missing-pack")


def test_decision_rows_skip_blank_id_and_source():
    text = """
## Decisions
| ID | Decision | Rationale | Source |
| --- | --- | --- | --- |
| D1 | Ship | Why | policy.md |
|  | Missing id | Why | policy.md |
| D2 | Missing source | Why |  |
"""
    rows = decision_rows(text)
    assert [row["id"] for row in rows] == ["D1"]
    assert rows[0]["source"] == "policy.md"
