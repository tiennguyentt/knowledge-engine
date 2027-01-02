"""Eval runner scores recorded cases and does not import story at module load."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from engine.eval_runner import load_case, score_case, score_citation, score_clarify_precision, score_consistency, score_testability
from engine.slice1 import load_bundled_run


def test_import_does_not_require_story():
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import engine.eval_runner, sys; assert 'engine.story' not in sys.modules",
        ],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])},
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr


def test_score_case_is_not_a_stub():
    report = score_case("insurance-recorded")
    assert report["dimensions"]
    assert "citation_support_precision" in report["dimensions"]


def test_invented_secondary_citation_scores_zero():
    case = load_case("insurance-recorded")
    run = load_bundled_run("insurance")
    spec = {
        "requirements": [
            {
                "id": "R1",
                "title": "FNOL",
                "statement": "Customers file the loss in the app.",
                "acceptance_criteria": ["Given a loss, when filed, then stored."],
                "source_claim_ids": ["W1"],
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
    result = score_citation(case, run, spec)
    assert result["score"] == 0.0


def test_clean_acceptance_criteria_pass_when_the_statement_is_vague():
    spec = {
        "requirements": [
            {
                "id": "R2",
                "statement": "Claims under 5,000,000 VND are auto-approved quickly.",
                "acceptance_criteria": [
                    "Given a claim under 5,000,000 VND with triage score above the threshold and no fraud flag, when triage completes, then the claim is approved without human review.",
                    "Given a lapsed policy, when the customer attempts FNOL, then submission is rejected with the lapse reason.",
                ],
                "source_claim_ids": ["W1"],
            }
        ]
    }
    result = score_testability(spec)
    assert result["total"] == 2
    assert result["good"] == 2


def test_vague_or_unformatted_criteria_still_fail_testability():
    spec = {
        "requirements": [
            {
                "id": "R1",
                "statement": "The refund is paid.",
                "acceptance_criteria": [
                    "Given a completed refund, when payout runs, then the money returns to the original payment method.",
                    "The refund is processed quickly.",
                    "Given a case, when it is handled, then the outcome is fine.",
                ],
                "source_claim_ids": ["W1"],
            }
        ]
    }
    result = score_testability(spec)
    assert result["total"] == 3
    assert result["good"] == 1


def test_empty_spec_consistency_is_zero():
    assert score_consistency({})["score"] == 0.0
    assert score_testability({"requirements": [{"id": "R1", "statement": "File the loss.", "acceptance_criteria": []}]})["good"] == 0


def test_second_source_citation_scores_zero():
    case = load_case("insurance-recorded")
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
            "acceptance_criteria": ["Given a loss, when filed, then stored."],
            "source_claim_ids": [claim["id"]],
        }]
    }
    assert score_citation(case, run, spec)["score"] == 0.0


def test_clarify_precision_is_computed():
    run = load_bundled_run("insurance")
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    result = score_clarify_precision(run, spec)
    assert "score" in result
    assert result["score"] != 0.0 or result["total"] == 0


def test_unknown_case_id_stays_in_cases_dir():
    try:
        load_case("../secret")
    except ValueError:
        return
    raise AssertionError("path escape must fail")


def test_cli_gated_exits_clean():
    proc = subprocess.run(
        [sys.executable, "-m", "engine.eval_runner", "--approval", "gated"],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    json.loads(proc.stdout)
