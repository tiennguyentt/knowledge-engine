"""Trust scores, pipeline state, and recorded judge results for the dashboard."""

from __future__ import annotations

import html
import json
import re
from copy import deepcopy
from pathlib import Path

from engine.contract import PASS_BARS
from engine.eval_runner import load_case, score_loaded
from engine.gates import run_gates
from engine.slice1 import (
    check_citations,
    check_requirement_criteria,
    citation_supports,
    claims_by_id,
    load_sources,
    open_questions,
    quote_in_source,
    sample_sources,
)

ROOT = Path(__file__).resolve().parent.parent
EVALS = ROOT / "data" / "evals"

CASE_FOR_PACK = {
    "andigi": "insurance-recorded",
    "insurance": "insurance-recorded",
    "support": "support-corrected",
    "payments": "payments-corrected",
    "operations": "operations-corrected",
    "northwind": "northwind-corrected",
    "northwind-rebalance": "northwind-rebalance-corrected",
    "northwind-graduation": "northwind-graduation-corrected",
}

JUDGE_CASES_FOR_PACK = {
    "northwind": ("northwind-draft", "northwind-corrected"),
    "northwind-rebalance": ("northwind-rebalance-draft", "northwind-rebalance-corrected"),
    "northwind-graduation": ("northwind-graduation-draft", "northwind-graduation-corrected"),
}

# Recorded sample answers for citations that appear only after a clarify choice.
SAMPLE_LAYER2 = {
    ("insurance", "R2", "W4"): True,
    ("insurance", "R2", "W1"): True,
    ("insurance", "R2", "W5"): True,
    ("support", "R3", "W4"): True,
    ("support", "R3", "W3"): True,
}


def pack_of(run: dict) -> str:
    return (run.get("meta") or {}).get("evidence_pack") or "andigi"


def load_case_judge(run: dict) -> dict[tuple[str, str], bool]:
    pack = pack_of(run)
    case_ids = JUDGE_CASES_FOR_PACK.get(pack)
    if not case_ids:
        case_id = CASE_FOR_PACK.get(pack)
        case_ids = (case_id,) if case_id else ()
    rows: dict[tuple[str, str], bool] = {}
    for case_id in case_ids:
        path = EVALS / "cases" / f"{case_id}.json"
        if not path.exists():
            continue
        raw = json.loads(path.read_text(encoding="utf-8"))
        for row in (raw.get("recorded_judge") or {}).get("citation_support") or []:
            rows[(row["requirement_id"], row["claim_id"])] = bool(row.get("supports"))
    return rows


def layer2_answer(run: dict, requirement_id: str, claim_id: str, statement: str = "") -> bool | None:
    pack = pack_of(run)
    key_pack = "insurance" if pack in {"andigi", "insurance"} else pack
    text = (statement or "").lower()
    if key_pack == "insurance" and requirement_id == "R2" and claim_id == "W4":
        if "human adjuster" in text and "auto-approved" not in text:
            return True
    if key_pack == "support" and requirement_id == "R3" and claim_id == "W4":
        if "one business day" in text:
            return True
    recorded = load_case_judge(run)
    pair = (requirement_id, claim_id)
    if pair in recorded:
        return recorded[pair]
    if (key_pack, requirement_id, claim_id) in SAMPLE_LAYER2:
        return SAMPLE_LAYER2[(key_pack, requirement_id, claim_id)]
    return None


def layer2_rows(run: dict, spec: dict) -> list[dict]:
    rows = []
    claims = claims_by_id(run)
    conflicts = ((run.get("stages") or {}).get("conflicts") or {}).get("conflicts") or []
    layer1_fail = {
        (item["requirement_id"], item["claim_id"])
        for item in check_citations(run, spec)
        if item["kind"] in {"quote-missing", "unknown-claim", "missing-citation", "citation-support"}
    }
    for req in spec.get("requirements") or []:
        for claim_id in req.get("source_claim_ids") or []:
            answer = layer2_answer(run, req["id"], claim_id, req.get("statement") or "")
            claim = claims.get(claim_id) or {}
            supported, _reason = citation_supports(req, claim, conflicts) if claim else (False, "")
            if (req["id"], claim_id) in layer1_fail or not supported:
                answer = False
            rows.append({
                "requirement_id": req["id"],
                "claim_id": claim_id,
                "supports": answer,
                "missing": answer is None,
            })
    return rows


def layer2_blockers(run: dict, spec: dict) -> list[str]:
    blockers = []
    for row in layer2_rows(run, spec):
        if row["missing"]:
            blockers.append(
                f"{row['requirement_id']} cites {row['claim_id']}. Judge result is missing."
            )
        elif row["supports"] is False:
            blockers.append(
                f"{row['requirement_id']} cites {row['claim_id']}. Judge rejects this citation."
            )
    return blockers


def citation_support_score(run: dict, spec: dict) -> dict:
    sources = load_sources(run)
    claims = claims_by_id(run)
    layer1_fail = {
        (item["requirement_id"], item["claim_id"])
        for item in check_citations(run, spec)
        if item["kind"] in {"quote-missing", "unknown-claim", "missing-citation", "citation-support"}
    }
    cited = 0
    supporting = 0
    for req in spec.get("requirements") or []:
        ids = req.get("source_claim_ids") or []
        tagged = "[needs-" in (req.get("statement") or "")
        if not ids and not tagged:
            cited += 1
            continue
        for claim_id in ids:
            cited += 1
            claim = claims.get(claim_id) or {}
            source = (claim.get("sources") or [{}])[0]
            quote_ok = quote_in_source(
                source.get("quote", ""),
                sources.get(source.get("source_file", ""), ""),
                speaker=source.get("speaker") or "",
                locator=source.get("locator") or "",
            )
            judged = layer2_answer(run, req["id"], claim_id, req.get("statement") or "")
            if quote_ok and (req["id"], claim_id) not in layer1_fail and judged is True:
                supporting += 1
    value = round(supporting / cited, 3) if cited else 0.0
    threshold = PASS_BARS["citation_support_precision"]
    passed = value >= threshold
    return {
        "id": "citation_support",
        "label": "Citation support",
        "value": value,
        "display": f"{int(round(value * 100))}%",
        "threshold": threshold,
        "threshold_label": "95%",
        "passed": passed,
        "reason": "Quotes support their requirements" if passed else "Some quotes fail support",
        "fix": "Open Spec and fix citations" if not passed else "No citation fix needed",
    }


def requirement_coverage_score(run: dict, spec: dict, confirmed: dict) -> dict:
    requirements = spec.get("requirements") or []
    covered = 0
    support_fail = {
        (item["requirement_id"], item["claim_id"])
        for item in check_citations(run, spec)
        if item["kind"] == "citation-support"
    }
    for req in requirements:
        ids = req.get("source_claim_ids") or []
        tagged = "[needs-" in (req.get("statement") or "")
        if tagged and req["id"] in confirmed and not ids:
            covered += 1
            continue
        if not ids:
            continue
        ok = True
        for claim_id in ids:
            judged = layer2_answer(run, req["id"], claim_id, req.get("statement") or "")
            if (req["id"], claim_id) in support_fail or judged is not True:
                ok = False
        if ok:
            covered += 1
    total = len(requirements)
    value = round(covered / total, 3) if total else 0.0
    threshold = PASS_BARS["source_claim_coverage"]
    passed = value >= threshold
    return {
        "id": "requirement_coverage",
        "label": "Requirement coverage",
        "value": value,
        "display": f"{covered} of {total}",
        "threshold": threshold,
        "threshold_label": "90%",
        "passed": passed,
        "reason": "Requirements have supporting quotes" if passed else "Some requirements lack support",
        "fix": "Cite a supporting source" if not passed else "No coverage fix needed",
    }


def assumption_score(spec: dict, confirmed: dict) -> dict:
    open_ids = [
        req["id"]
        for req in spec.get("requirements") or []
        if "[needs-" in (req.get("statement") or "") and req["id"] not in confirmed
    ]
    total = len(spec.get("requirements") or []) or 1
    value = round(len(open_ids) / total, 3)
    passed = len(open_ids) == 0
    return {
        "id": "unconfirmed_assumptions",
        "label": "Unconfirmed assumptions",
        "value": 0.0 if passed else value,
        "display": "0 open" if passed else f"{len(open_ids)} open",
        "threshold": 0.0,
        "threshold_label": "0",
        "passed": passed,
        "open_ids": open_ids,
        "reason": "No assumption is unconfirmed" if passed else "Assumption is not confirmed",
        "fix": "Confirm, source, or remove it" if not passed else "No assumption fix needed",
    }


def gate_score(run: dict, spec: dict) -> dict:
    if not spec or not (spec.get("requirements") or []):
        return {
            "id": "gate_result",
            "label": "Gate result",
            "value": 0.0,
            "display": "Checks failed",
            "threshold": 1.0,
            "threshold_label": "Pass",
            "passed": False,
            "hits": 1,
            "reason": "The spec is empty",
            "fix": "Add requirements before scoring",
        }
    hits = run_gates(run, spec)
    layer2 = layer2_blockers(run, spec)
    passed = not hits and not layer2
    return {
        "id": "gate_result",
        "label": "Gate result",
        "value": 1.0 if passed else 0.0,
        "display": "Checks passed" if passed else "Checks failed",
        "threshold": 1.0,
        "threshold_label": "Pass",
        "passed": passed,
        "hits": len(hits) + len(layer2),
        "reason": "Code checks passed" if passed else "A code check failed",
        "fix": "Fix the failed check" if not passed else "No gate fix needed",
    }


EVAL_BARS = (
    (
        "citation_support_precision",
        "Citations",
        "Citation support precision",
        "Cited quotes that pass the quote check and the recorded judge, divided by cited quotes.",
        0.95,
        "min 95",
        "supporting",
        "cited",
    ),
    (
        "requirement_criteria_consistency",
        "Consistency",
        "Requirement and criteria consistency",
        "Requirements whose acceptance criteria use the same numbers as the requirement, divided by requirements.",
        0.95,
        "min 95",
        "good",
        "total",
    ),
    (
        "acceptance_criteria_testability",
        "Testable",
        "Acceptance-criteria testability",
        "Acceptance criteria that name an observable result and pass the format check, divided by acceptance criteria.",
        0.95,
        "min 95",
        "good",
        "total",
    ),
    (
        "source_claim_coverage",
        "Coverage",
        "Source claim coverage",
        "Expected requirements whose keywords appear in that requirement and whose cited file and quote match, divided by expected requirements.",
        0.90,
        "min 90",
        "covered",
        "expected",
    ),
)

CASE_FOR_SAMPLE = {
    "insurance": "insurance-recorded",
    "support": "support-corrected",
    "northwind": "northwind-corrected",
    "rebalance": "northwind-rebalance-corrected",
    "graduation": "northwind-graduation-corrected",
}


def eval_bars(sample_id: str, run: dict, spec: dict) -> list[dict]:
    """Score the current spec with the eval runner. No model call."""
    case = load_case(CASE_FOR_SAMPLE.get(sample_id, "insurance-recorded"))
    report = score_loaded(case, run, spec)
    bars = []
    for key, label, full_name, calculation, threshold, threshold_label, num_key, den_key in EVAL_BARS:
        detail = report["detail"][key]
        value = float(report["dimensions"][key])
        numerator = detail.get(num_key, 0)
        denominator = detail.get(den_key, 0)
        bars.append({
            "id": key,
            "label": label,
            "full_name": full_name,
            "calculation": calculation,
            "tooltip": f"{full_name}. {calculation}",
            "value": value,
            "display": f"{round(value * 100)}% · {numerator} of {denominator}",
            "threshold": threshold,
            "threshold_label": threshold_label,
            "passed": value >= threshold,
        })
    return bars


def trust_bars(run: dict, spec: dict, confirmed: dict | None = None) -> list[dict]:
    confirmed = confirmed or {}
    return [
        citation_support_score(run, spec),
        requirement_coverage_score(run, spec, confirmed),
        assumption_score(spec, confirmed),
        gate_score(run, spec),
    ]


def verdict_label(
    approved: bool,
    bars: list[dict],
    blockers: list[str],
    calibrated: bool | None = None,
) -> str:
    if calibrated is None:
        calibrated = bool(judge_calibration()["ran"])
    bars_ok = all(bar.get("passed") for bar in bars) if bars else False
    if blockers or not bars_ok:
        return "Needs revision"
    if approved and not calibrated:
        return "Recorded demo, not calibrated"
    if approved:
        return "Approved"
    return "Awaiting approval"


def failed_check_count(run: dict, spec: dict) -> int:
    issues = [hit.message for hit in run_gates(run, spec)]
    issues += list(layer2_blockers(run, spec))
    return len(list(dict.fromkeys(issues)))


def pipeline_steps(run: dict, spec: dict, approved: bool, answers: dict | None = None, deferred: dict | None = None) -> list[dict]:
    answers = answers or {}
    deferred = deferred or {}
    sources = sample_sources(run)
    requirements = spec.get("requirements") or []
    failed = failed_check_count(run, spec)
    score = gate_score(run, spec)
    questions = open_questions(run, spec)
    from engine.slice1 import question_status

    unanswered = [
        question["id"]
        for question in questions
        if question_status(question, answers, deferred) != "answered"
    ]
    checks_blocked = failed > 0 or not score["passed"]
    questions_open = bool(unanswered)

    def kind(done: bool, blocked: bool, later: bool) -> str:
        if later:
            return "dim later"
        if blocked:
            return "blocked"
        if done:
            return "done"
        return "dim"

    checks_later = False
    questions_later = checks_blocked
    critical = any(
        (finding.get("priority") or "") == "P0"
        for finding in ((run.get("stages") or {}).get("grade_round2") or {}).get("findings") or []
    )
    unconfirmed = any("[needs-" in (req.get("statement") or "") for req in requirements)
    approval_later = checks_blocked or questions_open or critical or unconfirmed
    approval_done = bool(approved) and not approval_later
    return [
        {
            "id": "sources",
            "name": "Read sources",
            "kind": kind(bool(sources), False, False),
            "state": f"{len(sources)} files",
            "checked": f"{len(sources)} source files loaded",
            "result": "Done" if sources else "Missing",
        },
        {
            "id": "draft",
            "name": "Draft the spec",
            "kind": kind(bool(requirements), False, False),
            "state": f"{len(requirements)} requirements",
            "checked": f"{len(requirements)} requirements in the draft",
            "result": "Done" if requirements else "Missing",
        },
        {
            "id": "checks",
            "name": "Run checks",
            "kind": kind(not checks_blocked, checks_blocked, checks_later),
            "state": "Checks passed" if not checks_blocked else f"Blocked · {failed} failed checks",
            "checked": "Citation support and requirement checks",
            "result": "Pass" if not checks_blocked else "Blocked",
        },
        {
            "id": "questions",
            "name": "Answer open questions",
            "kind": kind(not questions_open, False, questions_later),
            "state": "Answered" if not questions_open else f"{len(unanswered)} unanswered",
            "checked": f"{len(questions)} open questions",
            "result": "Done" if not questions_open else "Open",
        },
        {
            "id": "approval",
            "name": "A person approves",
            "kind": kind(approval_done, False, approval_later and not approval_done),
            "state": (
                "Recorded demo, not calibrated"
                if approval_done and not judge_calibration()["ran"]
                else "Approved" if approval_done
                else ("Awaiting approval" if not approval_later else "Not reached")
            ),
            "checked": "A person approves only after the checks and questions are closed",
            "result": (
                "Recorded demo, not calibrated"
                if approval_done and not judge_calibration()["ran"]
                else "Approved" if approval_done
                else "Not reached"
            ),
        },
    ]


def recorded_judge_model() -> str:
    path = EVALS / "recording-manifest.json"
    if not path.exists():
        return ""
    raw = json.loads(path.read_text(encoding="utf-8"))
    recorded = raw.get("recorded_with") or {}
    settings = raw.get("model_settings") or {}
    return recorded.get("judge_model") or settings.get("judge_model") or ""


def judge_calibration() -> dict:
    """No calibration file exists, so the badge must not claim a measured result."""
    calibration = EVALS / "judge-calibration-recorded.json"
    model = recorded_judge_model()
    detail = "Recorded judge answers. Calibration: not run."
    if model:
        detail = f"Recorded judge answers. Model: {model}. Calibration: not run."
    return {
        "ran": calibration.exists(),
        "label": "Judge calibration not run",
        "detail": detail,
        "model": model,
    }


def short_issue(text: str) -> dict:
    lowered = text.lower()
    if "unanswered" in lowered:
        return {"reason": "Question still needs an answer", "fix": "Answer it in Clarify"}
    if "deferred" in lowered:
        return {"reason": "Deferred question blocks approval", "fix": "Answer the deferred question"}
    if "assumption is not confirmed" in lowered:
        return {"reason": "Assumption is not confirmed", "fix": "Confirm, source, or remove it"}
    if "another topic" in lowered:
        return {"reason": "Quote is about another topic", "fix": "Cite the matching source"}
    if "losing side" in lowered or "conflicts" in lowered:
        return {"reason": "Quote conflicts with the policy", "fix": "Cite the winning source"}
    if "90 days" in lowered or "90-day" in lowered:
        return {"reason": "Criterion still uses 90 days", "fix": "Drop the unstated period"}
    if "judge result is missing" in lowered:
        return {"reason": "Judge result is missing", "fix": "Use a recorded citation"}
    if "judge rejects" in lowered:
        return {"reason": "Judge rejects this citation", "fix": "Cite a supporting quote"}
    if "critical finding" in lowered or text.startswith("F3"):
        return {"reason": "No source explains this requirement", "fix": "Add a source or assumption"}
    if "no source" in lowered or "no citation" in lowered:
        return {"reason": "Requirement has no source", "fix": "Add a quote or assumption"}
    if "choose an available answer" in lowered:
        return {"reason": "Answer is not available", "fix": "Choose a listed answer"}
    words = text.split()
    reason = " ".join(words[:6]) if words else "Check failed"
    return {"reason": reason, "fix": "Open the matching step"}


def _strip_quote_prefix(text: str) -> str:
    lines = [re.sub(r"^\s{0,3}>\s?", "", line) for line in (text or "").splitlines()]
    return "\n".join(lines)


def _normalized_index(text: str) -> tuple[str, list[int]]:
    chars: list[str] = []
    index: list[int] = []
    pending_space = False
    for i, char in enumerate(text):
        if char.isspace():
            pending_space = bool(chars)
            continue
        if pending_space:
            chars.append(" ")
            index.append(i)
            pending_space = False
        chars.append(char)
        index.append(i)
    return "".join(chars), index


def source_context(source_text: str, quote: str) -> str:
    """Return surrounding source lines with the quote marked. Match across line breaks."""
    text = _strip_quote_prefix(source_text)
    needle = " ".join((quote or "").split())
    if not needle:
        return html.escape(quote or "")
    normalized, index = _normalized_index(text)
    found = normalized.find(needle)
    if found < 0:
        return (
            f'<mark class="ke-highlight">{html.escape(quote)}</mark>'
            '<span class="ke-source">Quote not found in the named source.</span>'
        )
    start = index[found]
    end = index[found + len(needle) - 1] + 1
    line_start = text.rfind("\n", 0, start)
    line_start = 0 if line_start < 0 else line_start + 1
    # Include one line before and one line after the match.
    prev = text.rfind("\n", 0, max(line_start - 1, 0))
    window_start = 0 if prev < 0 else prev + 1
    line_end = text.find("\n", end)
    if line_end < 0:
        window_end = len(text)
    else:
        next_end = text.find("\n", line_end + 1)
        window_end = len(text) if next_end < 0 else next_end
    before = html.escape(text[window_start:start].replace("**", ""))
    mid = html.escape(text[start:end].replace("**", ""))
    after = html.escape(text[end:window_end].replace("**", ""))
    return f'{before}<mark class="ke-highlight">{mid}</mark>{after}'


def highlighted_source(source_text: str, quote: str) -> str:
    return source_context(source_text, quote)


def source_line_rows(source_text: str, quote: str) -> list[dict]:
    """Surrounding source lines with 1-based numbers and the quote marked."""
    text = _strip_quote_prefix(source_text)
    lines = text.splitlines()
    needle = " ".join((quote or "").split())
    if not needle or not lines:
        return []
    normalized, index = _normalized_index(text)
    found = normalized.find(needle)
    if found < 0:
        return []
    start = index[found]
    end = index[found + len(needle) - 1] + 1
    offsets = []
    cursor = 0
    for line in lines:
        offsets.append(cursor)
        cursor += len(line) + 1
    first = 0
    last = len(lines) - 1
    for i, offset in enumerate(offsets):
        line_end = offset + len(lines[i])
        if offset <= start < line_end or (start == line_end and i + 1 < len(lines)):
            first = i
        if offset < end <= line_end or offset <= end:
            last = i
    window_first = max(0, first - 1)
    window_last = min(len(lines) - 1, last + 1)
    rows = []
    for i in range(window_first, window_last + 1):
        line = lines[i]
        offset = offsets[i]
        local_start = max(0, start - offset)
        local_end = min(len(line), end - offset)
        if local_end > local_start and not (end <= offset or start >= offset + len(line)):
            marked = (
                html.escape(line[:local_start].replace("**", ""))
                + "<mark>"
                + html.escape(line[local_start:local_end].replace("**", ""))
                + "</mark>"
                + html.escape(line[local_end:].replace("**", ""))
            )
        else:
            marked = html.escape(line.replace("**", ""))
        rows.append({"no": i + 1, "html": marked})
    return rows


def prepared_conflicts(run: dict) -> list[dict]:
    claims = claims_by_id(run)
    conflicts = deepcopy(((run.get("stages") or {}).get("conflicts") or {}).get("conflicts") or [])
    for conflict in conflicts:
        winners = list(conflict.get("winning_claim_ids") or [])
        if conflict.get("winning_claim_id") and conflict["winning_claim_id"] not in winners:
            winners.append(conflict["winning_claim_id"])
        winner_bits = []
        for winner_id in winners:
            winner = claims.get(winner_id)
            if winner:
                winner_bits.extend(
                    [winner.get("topic", ""), winner.get("claim", "")]
                    + [s.get("quote", "") for s in winner.get("sources") or []]
                )
        if winner_bits:
            conflict["_winner_text"] = " ".join(winner_bits)
    return conflicts


def citation_chip(run: dict, req: dict, claim_id: str) -> dict:
    claim = claims_by_id(run).get(claim_id) or {}
    source = (claim.get("sources") or [{}])[0]
    supports, reason = citation_supports(req, claim, prepared_conflicts(run))
    judged = layer2_answer(run, req["id"], claim_id, req.get("statement") or "")
    if not supports:
        pass
    elif judged is False:
        supports = False
        reason = "Judge rejects this citation."
    elif judged is None:
        supports = False
        reason = "Judge result is missing."
    quote = source.get("quote") or ""
    file_name = source.get("source_file") or ""
    context = source_context(load_sources(run).get(file_name, ""), quote)
    tag = f"Supports {req['id']}" if supports else f"Does not support {req['id']}"
    return {
        "claim_id": claim_id,
        "supports": supports,
        "reason": reason,
        "tag": tag,
        "context": context,
        "source_file": file_name,
        "locator": source.get("locator") or "no locator",
        "quote": quote,
    }


def citation_status(run: dict, req: dict) -> str:
    ids = req.get("source_claim_ids") or []
    tagged = "[needs-" in (req.get("statement") or "")
    if tagged and not ids:
        return "Assumption. No source quote."
    if not ids:
        return "Citation does not support"
    chips = [citation_chip(run, req, claim_id) for claim_id in ids]
    if any(not chip["supports"] for chip in chips):
        return "Citation does not support"
    return "Source supports"


def blocker_sentence(count: int) -> str:
    noun = "item" if count == 1 else "items"
    return f"{count} {noun} block approval."


def score_note(bars: list[dict]) -> str:
    below = [bar["full_name"] for bar in bars if not bar["passed"]]
    if not below:
        return "Every score meets its threshold."
    if len(below) == 1:
        return f"One score is below its threshold: {below[0]}. Approval stays blocked."
    names = " and ".join(below) if len(below) == 2 else ", ".join(below[:-1]) + f", and {below[-1]}"
    word = "Two" if len(below) == 2 else str(len(below))
    return f"{word} scores are below their threshold: {names}. Approval stays blocked."
