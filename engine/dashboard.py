"""Dashboard numbers and blocker rows. Scores come from the eval runner."""

from __future__ import annotations

import re
from engine.docs import sample_id_for
from engine.eval_runner import score_case
from engine.gates import run_gates
from engine.slice1 import (
    approval_blockers,
    check_citations,
    check_requirement_criteria,
    claims_by_id,
    current_spec,
    load_sources,
    open_questions,
    question_status,
    sample_sources,
)
from engine.trust import (
    citation_chip,
    eval_bars,
    failed_check_count,
    layer2_blockers,
    source_line_rows,
)

DRAFT_CASE = {
    "insurance": "insurance-draft",
    "support": "support-draft",
    "northwind": "northwind-draft",
    "rebalance": "northwind-rebalance-draft",
    "graduation": "northwind-graduation-draft",
}

TILES = (
    ("citation_support_precision", "Citations", "min 95", 0.95),
    ("requirement_criteria_consistency", "Consistency", "min 95", 0.95),
    ("acceptance_criteria_testability", "Testable", "min 95", 0.95),
    ("source_claim_coverage", "Coverage", "min 90", 0.90),
)


def _pct(value: float) -> int:
    return int(round(float(value) * 100))


def score_tiles(sample_id: str, run: dict, spec: dict, view: str = "after") -> list[dict]:
    """Five tiles. Readiness is the recorded grade. The other four are eval-runner scores."""
    draft_report = score_case(DRAFT_CASE.get(sample_id, "insurance-draft"))
    revised_bars = {bar["id"]: bar for bar in eval_bars(sample_id, run, spec)}
    tiles = []
    grade1 = ((run.get("stages") or {}).get("grade_round1") or {}).get("overall_score")
    grade2 = ((run.get("stages") or {}).get("grade_round2") or {}).get("overall_score")
    shown_grade = grade1 if view == "before" else grade2
    readiness = {
        "id": "readiness",
        "label": "Readiness",
        "kind": "ready",
        "revised": shown_grade,
        "draft": grade1,
        "display": "—" if shown_grade is None else str(shown_grade),
        "suffix": "of 100" if shown_grade is not None else "not recorded",
        "fill": 0 if shown_grade is None else max(0, min(100, int(shown_grade))),
        "minimum": "",
        "draft_label": "Draft not recorded" if grade1 is None else f"Draft {grade1}",
        "delta": None if view == "before" or grade1 is None or grade2 is None else int(grade2) - int(grade1),
        "below": False,
        "tooltip": (
            "Recorded grade, overall score. "
            + ("Draft grade was not recorded. " if grade1 is None else f"Draft {grade1}. ")
            + ("Revised grade was not recorded." if grade2 is None else f"Revised {grade2}.")
        ),
    }
    if shown_grade is not None:
        tiles.append(readiness)
    for key, label, minimum, threshold in TILES:
        revised = revised_bars[key]
        draft_detail = draft_report["detail"][key]
        draft_score = float(draft_report["dimensions"][key])
        delta = _pct(revised["value"]) - _pct(draft_score)
        tiles.append({
            "id": key,
            "label": label,
            "kind": "score",
            "revised": revised["value"],
            "draft": draft_score,
            "display": f"{_pct(revised['value'])}%",
            "suffix": revised["display"].split("·", 1)[-1].strip().replace(" of ", "/"),
            "fill": max(0.0, min(100.0, float(revised["value"]) * 100)),
            "minimum": minimum,
            "threshold": threshold,
            "draft_label": f"{minimum} · draft {_pct(draft_score)}%",
            "delta": delta,
            "below": float(revised["value"]) < threshold,
            "tooltip": (
                f"{revised['full_name']}. {revised['calculation']} "
                f"Revised {revised['display']}. "
                f"Draft {_pct(draft_score)}% "
                f"({draft_detail.get('supporting', draft_detail.get('good', draft_detail.get('covered', 0)))} of "
                f"{draft_detail.get('cited', draft_detail.get('total', draft_detail.get('expected', 0)))}). "
                f"Minimum {minimum.replace('min ', '')}."
            ),
        })
    return tiles


def tradeoff(tiles: list[dict]) -> dict | None:
    ready = next((tile for tile in tiles if tile["id"] == "readiness"), None)
    if ready is None:
        return None
    consistency = next(tile for tile in tiles if tile["id"] == "requirement_criteria_consistency")
    if ready["delta"] is None or consistency["delta"] is None:
        return None
    if ready["delta"] > 0 and consistency["delta"] < 0:
        return {
            "label": "Tradeoff",
            "tooltip": (
                f"Draft versus revised. Readiness rose from {ready['draft']} to {ready['revised']}, "
                f"and requirement and criteria consistency fell from {_pct(consistency['draft'])}% "
                f"to {_pct(consistency['revised'])}%."
            ),
        }
    return None


def _claim_from_text(text: str) -> str:
    match = re.search(r"\b(W\d+)\b", text)
    return match.group(1) if match else ""


def _requirement_from_text(text: str) -> str:
    match = re.search(r"\b(R\d+|MR\d+|Q-R3|Q\d+)\b", text)
    return match.group(1) if match else ""


def classify_blocker(text: str) -> tuple[str, str]:
    lowered = text.lower()
    if "unanswered" in lowered or "deferred" in lowered:
        return "question", "Open"
    if "90 days" in lowered or "90-day" in lowered or "acceptance criterion" in lowered or "retains it" in lowered:
        return "consistency", "Error"
    if "cites" in lowered or "judge" in lowered or "citation" in lowered:
        return "citation", "Error"
    if text.startswith("Critical") or "F3" in text:
        return "other", "P0"
    if "assumption" in lowered:
        return "other", "Open"
    return "other", "Error"


def blocker_rows(state: dict) -> list[dict]:
    run = state["run"]
    spec = current_spec(state)
    rows = []
    for index, text in enumerate(approval_blockers(state)):
        category, severity = classify_blocker(text)
        claim_id = _claim_from_text(text)
        req_id = _requirement_from_text(text)
        chip = claim_id or req_id or "Item"
        plain = not claim_id
        if "assumption" in text.lower() or severity == "P0":
            chip = "No source"
        if category == "consistency":
            chip = "90 days"
        rows.append({
            "index": index,
            "text": text,
            "category": category,
            "severity": severity,
            "severity_class": "p0" if severity == "P0" else ("err" if severity == "Error" else ""),
            "id": req_id or "—",
            "chip": chip,
            "plain": plain,
            "claim_id": claim_id,
            "requirement_id": req_id if req_id.startswith(("R", "M")) else "",
        })
    order = {"P0": 0, "Error": 1, "Open": 2}
    rows.sort(key=lambda row: (order.get(row["severity"], 9), row["index"]))
    return rows


def filter_counts(rows: list[dict]) -> dict[str, int]:
    return {
        "all": len(rows),
        "citation": sum(1 for row in rows if row["category"] == "citation"),
        "consistency": sum(1 for row in rows if row["category"] == "consistency"),
        "question": sum(1 for row in rows if row["category"] == "question"),
        "other": sum(1 for row in rows if row["category"] == "other"),
    }


def approval_groups(rows: list[dict]) -> list[dict]:
    groups = [
        ("Critical finding", lambda row: row["severity"] == "P0"),
        ("Citation checks failed", lambda row: row["category"] == "citation"),
        ("Requirement and criteria disagree", lambda row: row["category"] == "consistency"),
        ("Missing source or unconfirmed assumption", lambda row: "assumption" in row["text"].lower() or "no source" in row["text"].lower()),
        ("Open questions unanswered", lambda row: row["category"] == "question"),
    ]
    out = []
    for label, pred in groups:
        count = sum(1 for row in rows if pred(row))
        if count:
            out.append({"label": label, "count": count, "ok": False})
    other = [row for row in rows if not any(pred(row) for _, pred in groups)]
    if other:
        out.append({"label": "Other checks failed", "count": len(other), "ok": False})
    return out


def _quote_for_claim(run: dict, claim_id: str) -> tuple[str, str, str]:
    claim = claims_by_id(run).get(claim_id) or {}
    source = (claim.get("sources") or [{}])[0]
    return (
        source.get("source_file") or "",
        source.get("quote") or "",
        source.get("locator") or source.get("speaker") or "",
    )


def source_pane(state: dict, row: dict | None) -> dict:
    run = state["run"]
    spec = current_spec(state)
    if row is None:
        return {"title": "Source", "meta": "", "file": "", "lines": [], "why": "", "note": "", "diff": ""}
    sources = load_sources(run)
    if row["claim_id"]:
        file_name, quote, locator = _quote_for_claim(run, row["claim_id"])
        lines = source_line_rows(sources.get(file_name, ""), quote)
        req = next((item for item in spec.get("requirements") or [] if item["id"] == row["requirement_id"]), None)
        why = row["text"]
        if req and row["claim_id"]:
            chip = citation_chip(run, req, row["claim_id"])
            if chip["reason"] and chip["reason"] not in why:
                why = f"{why} {chip['reason']}"
        return {
            "title": "Source",
            "meta": " · ".join(part for part in (row["claim_id"], locator) if part),
            "file": file_name or "No cited source",
            "lines": lines,
            "why": why if lines else "",
            "note": "" if lines else "Quote not found in the named source.",
            "quote": quote,
            "diff": row["requirement_id"] if _has_diff(run, spec, row["requirement_id"]) else "",
            "req": [],
        }
    req_id = row["requirement_id"] or row["id"]
    req = next((item for item in spec.get("requirements") or [] if item["id"] == req_id), None)
    blocks = []
    if req:
        blocks.append({"k": f"{req['id']} statement", "v": req.get("statement") or ""})
        if row["category"] == "consistency":
            for criterion in req.get("acceptance_criteria") or []:
                if "90" in criterion:
                    blocks.append({"k": "Acceptance criterion", "v": criterion})
    if row["category"] == "question":
        question = next((item for item in open_questions(run, spec) if item["id"] == row["id"] or item["id"] == row["chip"]), None)
        lines = []
        files = []
        if question:
            for claim_id in question.get("quote_ids") or []:
                file_name, quote, locator = _quote_for_claim(run, claim_id)
                files.append(file_name)
                for line in source_line_rows(sources.get(file_name, ""), quote):
                    lines.append({"no": line["no"], "html": f"{file_name} · {line['html']}"})
        return {
            "title": "Source",
            "meta": row["id"],
            "file": " · ".join(dict.fromkeys(files)) or "Open question",
            "lines": lines,
            "why": row["text"],
            "note": "",
            "diff": "",
            "req": [],
        }
    return {
        "title": "Source",
        "meta": req_id,
        "file": "No cited source",
        "lines": [],
        "why": "",
        "note": row["text"],
        "diff": req_id if _has_diff(run, spec, req_id) else "",
        "req": blocks,
    }


def _has_diff(run: dict, spec: dict, requirement_id: str) -> bool:
    if not requirement_id:
        return False
    draft = next((item for item in ((run.get("stages") or {}).get("draft_spec") or {}).get("requirements") or [] if item.get("id") == requirement_id), None)
    revised = next((item for item in spec.get("requirements") or [] if item.get("id") == requirement_id), None)
    if not draft or not revised:
        return False
    return (draft.get("statement") or "") != (revised.get("statement") or "") or (draft.get("acceptance_criteria") or []) != (revised.get("acceptance_criteria") or [])


def draft_diff(run: dict, spec: dict, requirement_id: str) -> list[dict]:
    draft = next((item for item in ((run.get("stages") or {}).get("draft_spec") or {}).get("requirements") or [] if item.get("id") == requirement_id), None)
    revised = next((item for item in spec.get("requirements") or [] if item.get("id") == requirement_id), None)
    if not draft or not revised:
        return []
    rows = []
    if (draft.get("statement") or "") != (revised.get("statement") or ""):
        rows.append({"kind": "del", "text": draft.get("statement") or ""})
        rows.append({"kind": "add", "text": revised.get("statement") or ""})
    draft_acs = draft.get("acceptance_criteria") or []
    revised_acs = revised.get("acceptance_criteria") or []
    for criterion in draft_acs:
        if criterion not in revised_acs:
            rows.append({"kind": "del", "text": criterion})
    for criterion in revised_acs:
        if criterion not in draft_acs:
            rows.append({"kind": "add", "text": criterion})
        elif criterion in draft_acs and (draft.get("statement") or "") == (revised.get("statement") or ""):
            rows.append({"kind": "same", "text": criterion})
    return rows


def _question_counts(questions: list[dict], answers: dict, deferred: dict) -> dict[str, int]:
    counts = {"deferred": 0, "invalid": 0, "unanswered": 0, "answered": 0}
    for question in questions:
        counts[question_status(question, answers, deferred)] += 1
    return counts


def _question_state(counts: dict[str, int]) -> str:
    if counts["invalid"]:
        return f"{counts['invalid']} invalid"
    if counts["deferred"]:
        return f"{counts['deferred']} deferred"
    if counts["unanswered"]:
        return f"{counts['unanswered']} open"
    return "Answered"


def spec_approved(state: dict) -> bool:
    return not approval_blockers(state)


def rail_steps(state: dict, approved: bool | None = None, plan_approved: bool = False) -> list[dict]:
    run = state["run"]
    spec = current_spec(state)
    failed = failed_check_count(run, spec)
    questions = open_questions(run, spec)
    answers = state.get("answers") or {}
    deferred = state.get("deferred") or {}
    counts = _question_counts(questions, answers, deferred)
    really_approved = spec_approved(state)
    plan_locked = not really_approved
    tasks_locked = not plan_approved
    return [
        {"id": "Sources", "label": "Sources", "status": "Done", "dot": "done"},
        {"id": "Spec", "label": "Spec", "status": "Blocked" if failed else "Done", "dot": "blocked" if failed else "done"},
        {"id": "Clarify", "label": "Clarify", "status": _question_state(counts) if counts["answered"] != sum(counts.values()) else "Done", "dot": "blocked" if counts["unanswered"] or counts["invalid"] or counts["deferred"] else "done"},
        {"id": "Plan", "label": "Plan", "status": "Locked" if plan_locked else "Open", "dot": "" if plan_locked else "done"},
        {"id": "Tasks", "label": "Tasks", "status": "Locked" if tasks_locked else "Open", "dot": "" if tasks_locked else "done"},
        {"id": "Approve", "label": "Approve", "status": "Approved" if really_approved else "Blocked", "dot": "done" if really_approved else "blocked"},
        {"id": "Verify", "label": "Verify", "status": "Open", "dot": "done"},
        {"id": "Export", "label": "Export", "status": "Open", "dot": ""},
    ]


def decide_steps(state: dict, approved: bool | None = None) -> list[dict]:
    run = state["run"]
    spec = current_spec(state)
    sources = sample_sources(run)
    draft = ((run.get("stages") or {}).get("draft_spec") or {}).get("requirements") or []
    failed = failed_check_count(run, spec)
    questions = open_questions(run, spec)
    answers = state.get("answers") or {}
    deferred = state.get("deferred") or {}
    counts = _question_counts(questions, answers, deferred)
    question_state = _question_state(counts)
    really_approved = spec_approved(state)
    blocked = failed > 0
    return [
        {
            "id": "sources",
            "name": "Read sources",
            "state": f"{len(sources)} files",
            "kind": "done",
            "input": ", ".join(row["file"] for row in sources),
            "output": f"{len(claims_by_id(run))} claims, {len(((run.get('stages') or {}).get('conflicts') or {}).get('conflicts') or [])} conflicts",
            "checks": "Quotes occur in the named source",
            "status": "Done",
        },
        {
            "id": "draft",
            "name": "Draft spec",
            "state": f"{len(draft)} requirements",
            "kind": "done",
            "input": f"{len(claims_by_id(run))} claims",
            "output": f"Draft spec, {len(draft)} requirements",
            "checks": _grade_check(run, "grade_round1"),
            "status": "Done",
        },
        {
            "id": "checks",
            "name": "Run checks",
            "state": "Checks passed" if not blocked else f"Blocked · {failed} failed",
            "kind": "blocked" if blocked else "done",
            "input": f"Revised spec, {len(spec.get('requirements') or [])} requirements",
            "output": _grade_check(run, "grade_round2"),
            "checks": _failed_check_text(run, spec),
            "status": "Blocked" if blocked else "Done",
        },
        {
            "id": "questions",
            "name": "Answer questions",
            "state": question_state,
            "kind": "later" if blocked else ("done" if question_state == "Answered" else "dim"),
            "input": ", ".join(question["id"] for question in questions),
            "output": question_state,
            "checks": "A deferred, invalid, or unanswered question blocks approval",
            "status": "Done" if question_state == "Answered" else question_state,
        },
        {
            "id": "approve",
            "name": "Approve",
            "state": "Approved" if really_approved else "Not reached",
            "kind": "done" if really_approved else "later",
            "input": "Revised spec and check results",
            "output": "Approved" if really_approved else "Not approved",
            "checks": f"{len(approval_blockers(state))} items block approval. Auto-approval is off." if not really_approved else "A person approved this spec.",
            "status": "Approved" if really_approved else "Not reached",
        },
    ]


def _grade_check(run: dict, stage: str) -> str:
    grade = (run.get("stages") or {}).get(stage) or {}
    score = grade.get("overall_score")
    verdict = str(grade.get("verdict") or "").replace("_", " ").lower()
    if score is None:
        return "Recorded grade was not stored for this step."
    return f"Recorded grade, overall score {score}. Verdict: {verdict}."


def _failed_check_text(run: dict, spec: dict) -> str:
    parts = [hit.message for hit in run_gates(run, spec)]
    parts.extend(layer2_blockers(run, spec))
    parts = list(dict.fromkeys(parts))
    if not parts:
        return "Citation support and requirement checks passed."
    return f"{len(parts)} failed: " + "; ".join(parts)


def motion_token(sample_id: str, tiles: list[dict], verdict: str) -> str:
    scores = "|".join(f"{tile['id']}:{tile['revised']}" for tile in tiles)
    return f"{sample_id}|{verdict}|{scores}"


def render_dashboard(st_mod, run: dict) -> None:
    sample = sample_id_for(run)
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    tiles = score_tiles(sample, run, spec)
    if not tiles:
        return
    cols = st_mod.columns(len(tiles))
    for col, tile in zip(cols, tiles):
        note = " below bar" if tile.get("below") else ""
        col.metric(tile["label"], f"{tile['display']}{note}")
