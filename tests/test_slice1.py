"""Recorded samples load. Quotes and citations stay grounded."""

from __future__ import annotations

from engine.debate import apply_amendments
from engine.schemas import Amendment, AmendmentSet, DraftSpec, Requirement
from engine.slice1 import (
    bundled_run_list,
    check_citations,
    load_bundled_run,
    load_sources,
    normalize_ws,
    quote_cite_ok,
    quote_in_source,
    quote_line_span,
)


def test_bundled_run_list_has_six_existing_samples():
    rows = bundled_run_list()
    ids = {row["id"] for row in rows}
    assert ids >= {"northwind", "rebalance", "graduation", "insurance", "insurance-scripted", "support"}
    for row in rows:
        assert row["path"].is_file()
        run = load_bundled_run(row["id"])
        assert run
        assert load_sources(run) != {}


def test_whitespace_normalized_quote_matches():
    source = "Customers file the loss in the app.\nPhotos, a description, the incident date."
    quote = "Customers file the loss in the app.  Photos, a description, the incident date."
    assert quote_in_source(quote, source)


def test_quote_matches_list_item_and_table_cell():
    assert normalize_ws("- Customers file the loss in the app.") == "Customers file the loss in the app."
    assert normalize_ws("* Photos, a description, the incident date.") == "Photos, a description, the incident date."
    assert normalize_ws("1. Keep the 48-hour policy.") == "Keep the 48-hour policy."
    assert normalize_ws("| Photos | a description | the incident date |") == "Photos a description the incident date"
    listed = "- Customers file the loss in the app.\n* Photos, a description, the incident date.\n1. Keep the 48-hour policy."
    assert quote_in_source("Customers file the loss in the app.", listed)
    assert quote_in_source("Photos, a description, the incident date.", listed)
    assert quote_in_source("Keep the 48-hour policy.", listed)
    table = "| Photos | a description | the incident date |"
    assert quote_in_source("Photos a description the incident date", table)


def test_quote_check_rejects_the_wrong_section():
    run = load_bundled_run("northwind")
    sources = load_sources(run)
    policy = sources["runbook-enforcement-policy.md"]
    transcript = sources["transcript-01-kickoff.md"]
    whole = "A risk ops reviewer approves every suspension before it takes effect."
    assert quote_in_source(whole, policy, speaker="", locator="Section 3.1") is True
    assert quote_in_source("approves every suspension", policy, speaker="", locator="Section 3.1") is False
    assert quote_in_source(whole, policy, speaker="", locator="Section 1.1") is False
    assert quote_in_source(whole, policy, speaker="", locator="Section 9.9") is False
    auto = "A case with a risk score of 0.88 or higher is suspended automatically by the agent. No human is in that path."
    assert quote_in_source(auto, transcript, speaker="Product Lead", locator="Section 9.9") is False
    assert quote_in_source(auto, transcript, speaker="Product Lead", locator="Product Lead") is True


def test_wrapped_quote_cites_line_16_not_line_1():
    lines = [f"line {i}" for i in range(1, 16)]
    lines.append("The payout window starts here")
    lines.append("and finishes on the next line.")
    source = "\n".join(lines)
    quote = "The payout window starts here and finishes on the next line."
    assert quote_line_span(quote, source)[0] == 16
    assert quote_cite_ok(quote, source, "16")
    assert not quote_cite_ok(quote, source, "1")
    assert quote_in_source(quote, source, locator="line 16")
    assert not quote_in_source(quote, source, locator="line 1")


def test_invented_secondary_citation_is_flagged():
    run = load_bundled_run("insurance")
    spec = {
        "requirements": [
            {
                "id": "R1",
                "title": "FNOL",
                "statement": "Customers file the loss in the app.",
                "acceptance_criteria": ["Given a loss, when filed, then stored."],
                "source_claim_ids": [],
                "citations": [
                    {
                        "claim_id": "W-FAKE",
                        "source_file": "policy-claims-handling.md",
                        "quote": "Invented secondary quote that is not in any source.",
                    }
                ],
            }
        ]
    }
    hits = check_citations(run, spec)
    assert any("invented" in (hit.get("message") or "").lower() or hit.get("kind") == "citation-support" for hit in hits)


def test_second_source_quote_is_checked():
    run = load_bundled_run("insurance")
    wiki = ((run.get("stages") or {}).get("wiki") or {})
    claim = (wiki.get("claims") or [{}])[0]
    claim.setdefault("sources", [{}])
    claim["sources"].append({"source_file": "policy-claims-handling.md", "quote": "Invented second-source quote."})
    spec = {
        "requirements": [{
            "id": "R1",
            "title": "FNOL",
            "statement": "Customers file the loss in the app.",
            "source_claim_ids": [claim["id"]],
        }]
    }
    hits = check_citations(run, spec)
    assert any(hit.get("kind") == "quote-missing" and "Invented second-source" in (hit.get("quote") or "") for hit in hits)


def test_extra_citation_reusing_claim_id_is_checked():
    run = load_bundled_run("insurance")
    spec = {
        "requirements": [{
            "id": "R1",
            "title": "FNOL",
            "statement": "Customers file the loss in the app.",
            "source_claim_ids": ["W3"],
            "citations": [{
                "claim_id": "W3",
                "source_file": "policy-claims-handling.md",
                "quote": "Invented extra citation on a real claim id.",
            }],
        }]
    }
    hits = check_citations(run, spec)
    assert any("Invented extra citation" in (hit.get("quote") or "") for hit in hits)


def test_wrapped_quote_later_line_and_wrong_speaker_fail():
    lines = ["title"] + [f"pad {i}" for i in range(2, 8)]
    lines.append("Customers file the loss in the app.")
    lines.append("Photos, a description, the incident date.")
    source = "\n".join(lines)
    quote = "Customers file the loss in the app. Photos, a description, the incident date."
    assert quote_in_source(quote, source, locator="line 8")
    assert quote_in_source(quote, source, locator="line 9")
    assert not quote_in_source(quote, source, locator="line 1")
    ceo = "**CEO:** Forty-eight hours from approval to money in the customer's account.\n"
    assert quote_in_source(
        "Forty-eight hours from approval to money in the customer's account.",
        ceo,
        speaker="CEO",
        locator="CEO, line 1",
    )
    assert not quote_in_source(
        "Forty-eight hours from approval to money in the customer's account.",
        ceo,
        speaker="CEO",
        locator="CTO, line 1",
    )


def _sourced_spec(statement: str) -> DraftSpec:
    return DraftSpec(
        feature_name="t",
        summary="s",
        out_of_scope=[],
        requirements=[
            Requirement(
                id="R1",
                title="FNOL",
                statement=statement,
                acceptance_criteria=["ac"],
                source_claim_ids=["W1"],
            )
        ],
    )


def test_unsourced_amendment_does_not_replace_a_sourced_requirement():
    original = "Customers file the loss in the app."
    invented = "The agent invented a 7-day hold."
    whole = AmendmentSet(
        amendments=[
            Amendment(
                requirement_id="R1",
                finding_ids=["F1"],
                before=original,
                after=invented,
                rationale="offline",
            )
        ],
        new_requirements=[],
        unresolved_human_decisions=[],
        summary="unsourced swap",
    )
    out = apply_amendments(_sourced_spec(original), whole)
    assert out.requirements[0].statement == original
    assert invented not in out.requirements[0].statement
    assert out.requirements[0].source_claim_ids == ["W1"]
    fragment = AmendmentSet(
        amendments=[
            Amendment(
                requirement_id="R1",
                finding_ids=["F1"],
                before="Customers file the loss",
                after=invented,
                rationale="offline",
            )
        ],
        new_requirements=[],
        unresolved_human_decisions=[],
        summary="unsourced fragment",
    )
    partial = apply_amendments(_sourced_spec(original), fragment)
    assert invented not in partial.requirements[0].statement
    assert partial.requirements[0].source_claim_ids == ["W1"]
