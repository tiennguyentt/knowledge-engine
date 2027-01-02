"""Quality gates must fire on real disagreements."""

from __future__ import annotations

from pathlib import Path

from engine.gates import gate_numbers_agree, run_gates
from engine.slice1 import load_bundled_run, quote_in_source


def test_run_gates_returns_hits_on_the_insurance_draft():
    run = load_bundled_run("insurance")
    spec = (run.get("stages") or {}).get("draft_spec") or (run.get("stages") or {}).get("corrected_spec")
    hits = run_gates(run, spec)
    assert hits, "run_gates returned nothing"


def test_numbers_agree_checks_assumption_labelled_statements():
    spec = {
        "requirements": [
            {
                "id": "R-A",
                "statement": "Keep records for 5 days. [needs-compliance-input]",
                "acceptance_criteria": ["Given a record, when it ages, then it is deleted after 2 days."],
                "source_claim_ids": [],
            }
        ]
    }
    hits = gate_numbers_agree(spec)
    blob = " ".join(h.message for h in hits)
    assert "R-A" in blob


def test_numbers_agree_catches_unit_and_count_mismatches():
    spec = {
        "requirements": [
            {
                "id": "R1",
                "statement": "Keep records for 5 days.",
                "acceptance_criteria": ["Given a record, when it ages, then it is deleted after 2 days."],
                "source_claim_ids": ["W1"],
            },
            {
                "id": "R2",
                "statement": "Success is 80%.",
                "acceptance_criteria": ["Given a batch, when scored, then success is 50%."],
                "source_claim_ids": ["W2"],
            },
            {
                "id": "R3",
                "statement": "Pay out in 48 hours.",
                "acceptance_criteria": ["Given approval, when payout runs, then money arrives in 48 days."],
                "source_claim_ids": ["W3"],
            },
        ]
    }
    hits = gate_numbers_agree(spec)
    blob = " ".join(h.message for h in hits)
    assert "R1" in blob and "R2" in blob and "R3" in blob


def test_ceo_line_22_quote_matches():
    text = Path("data/andigi/transcript-01-founder-direction.md").read_text(encoding="utf-8")
    quote = "Forty-eight hours from approval to money in the customer's account."
    assert quote_in_source(quote, text, speaker="CEO", locator="CEO, line 22")
