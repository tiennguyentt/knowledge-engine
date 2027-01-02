"""Two-layer eval runner. Layer 1 is code. Layer 2 uses recorded judge answers."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from engine.contract import (
    ASSUMPTION_MARK,
    AUTO_APPROVAL_V2,
    DIMENSIONS,
    MIN_CASES_WHOLE_PRODUCT,
    parse_answer_key,
)
from engine.gates import GWT, VAGUE, gate_numbers_agree, load_vague_words, run_gates
from engine.eval_split import defect_key, judge_detection, load_eval_split
from engine.held_out import load_held_out
from engine.prompt_hash import check_manifest
from engine.slice1 import (
    approval_blockers,
    check_citations,
    claims_by_id,
    content_words,
    load_sources,
    open_questions,
    quote_in_source,
)
from engine.stage_model import ApprovalBlocked, ReviewState, Stage, apply_event

ROOT = Path(__file__).resolve().parent.parent
EVALS = ROOT / "data" / "evals"


def load_index() -> dict:
    return json.loads((EVALS / "index.json").read_text(encoding="utf-8"))


def load_case(case_id: str):
    base = (EVALS / "cases").resolve()
    path = (base / f"{Path(case_id).name}.json").resolve()
    if path.parent != base or not path.is_file():
        raise ValueError(f"unknown case {case_id}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    return parse_answer_key(raw)


def load_run(case) -> dict:
    return json.loads((ROOT / case.run_path).read_text(encoding="utf-8"))


def spec_of(run: dict, case) -> dict:
    return run["stages"][case.spec_stage or "corrected_spec"]


def score_citation(
    case,
    run: dict,
    spec: dict,
    live_answers: dict | None = None,
    code_only: bool = False,
) -> dict:
    sources = load_sources(run)
    claims = {c["id"]: c for c in ((run.get("stages") or {}).get("wiki") or {}).get("claims") or []}
    cite_findings = check_citations(run, spec)
    layer1_fail = {
        (item["requirement_id"], item["claim_id"])
        for item in cite_findings
        if item["kind"] in {"quote-missing", "unknown-claim", "missing-citation", "citation-support"}
    }
    support_fail = {
        (item["requirement_id"], item["claim_id"])
        for item in cite_findings
        if item["kind"] == "citation-support"
    }
    cited = []
    supporting = 0
    for req in spec.get("requirements") or []:
        ids = req.get("source_claim_ids") or []
        tagged = "[needs-" in (req.get("statement") or "")
        if not ids and not tagged:
            cited.append({"requirement_id": req["id"], "claim_id": "", "supports": False, "reason": "no source"})
            continue
        for cid in ids:
            claim = claims.get(cid) or {}
            source_rows = claim.get("sources") or [{}]
            source = source_rows[0]
            quote_ok = all(
                quote_in_source(
                    src.get("quote", ""),
                    sources.get(src.get("source_file", ""), ""),
                    speaker=src.get("speaker") or "",
                    locator=src.get("locator") or "",
                )
                for src in source_rows
            )
            if not quote_ok or (req["id"], cid) in layer1_fail:
                cited.append({"requirement_id": req["id"], "claim_id": cid, "supports": False, "reason": "layer 1"})
                continue
            if code_only:
                cited.append({
                    "requirement_id": req["id"],
                    "claim_id": cid,
                    "supports": None,
                    "reason": "needs judge",
                })
                continue
            if live_answers is not None:
                judged = live_answers.get((req["id"], cid))
                if judged is None:
                    cited.append({
                        "requirement_id": req["id"],
                        "claim_id": cid,
                        "supports": False,
                        "reason": "live judge missing",
                    })
                    continue
            else:
                judged = case.recorded_support(req["id"], cid)
                if judged is None:
                    judged = (req["id"], cid) not in support_fail
            cited.append({"requirement_id": req["id"], "claim_id": cid, "supports": judged, "reason": "layer 2"})
            if judged:
                supporting += 1
    total = len(cited)
    pending = sum(1 for row in cited if row["reason"] == "needs judge")
    invented = [item for item in cite_findings if "invented" in (item.get("message") or "").lower()]
    for item in invented:
        cited.append({
            "requirement_id": item.get("requirement_id") or "",
            "claim_id": item.get("claim_id") or "",
            "supports": False,
            "reason": "invented secondary",
        })
    total = len(cited)
    precision = None if code_only else (round(supporting / total, 3) if total else 0.0)
    if invented:
        precision = 0.0
    unsourced = sum(1 for row in cited if row["reason"] == "no source")
    decoy_misses = []
    cited_pairs = {(r["id"], cid) for r in spec.get("requirements") or [] for cid in (r.get("source_claim_ids") or [])}
    for decoy in case.decoy_citations:
        pair = (decoy.requirement_id, decoy.claim_id)
        if pair in cited_pairs:
            row = next((c for c in cited if (c["requirement_id"], c["claim_id"]) == pair), None)
            if row and row["supports"]:
                decoy_misses.append(pair)
    return {
        "score": precision,
        "supporting": supporting,
        "cited": total,
        "pending_judge": pending,
        "layer1_failed": sum(1 for row in cited if row["reason"] in {"layer 1", "no source"}),
        "unsourced_requirements": unsourced,
        "decoy_misses": decoy_misses,
        "rows": cited,
    }


def _requirement_text(req: dict) -> str:
    return " ".join(
        [req.get("title") or "", req.get("statement") or ""]
        + list(req.get("acceptance_criteria") or [])
    ).lower()


def _citation_matches_file_and_quote(run: dict, req: dict) -> bool:
    ids = req.get("source_claim_ids") or []
    tagged = "[needs-" in (req.get("statement") or "")
    if not ids:
        return tagged
    claims = claims_by_id(run)
    sources = load_sources(run)
    for claim_id in ids:
        claim = claims.get(claim_id) or {}
        source = (claim.get("sources") or [{}])[0]
        source_file = source.get("source_file") or ""
        quote = source.get("quote") or ""
        if not source_file or not quote:
            return False
        if not quote_in_source(
            quote,
            sources.get(source_file, ""),
            speaker=source.get("speaker") or "",
            locator=source.get("locator") or "",
        ):
            return False
    return True


def score_coverage(case, run: dict, spec: dict, approval: str = "gated") -> dict:
    questions = question_text(run, approval)
    by_id = {req["id"]: req for req in spec.get("requirements") or []}
    covered = 0
    expected = case.expected_requirements
    for item in expected:
        req = by_id.get(item.id)
        if req is None:
            continue
        keys = [k.lower() for k in item.keywords]
        own = _requirement_text(req)
        if not keys or not all(k in own or k in questions for k in keys):
            continue
        if not _citation_matches_file_and_quote(run, req):
            continue
        covered += 1
    score = round(covered / len(expected), 3) if expected else 1.0
    return {"score": score, "covered": covered, "expected": len(expected)}


def score_conflicts(case, run: dict) -> dict:
    found = []
    for conflict in ((run.get("stages") or {}).get("conflicts") or {}).get("conflicts") or []:
        found.append(set(conflict.get("claim_ids") or []))
    planted = case.planted_conflicts
    hit = 0
    for item in planted:
        want = set(item.claim_ids)
        if want and want in found:
            hit += 1
    score = round(hit / len(planted), 3) if planted else 1.0
    return {"score": score, "hit": hit, "planted": len(planted)}


def question_text(run: dict, approval: str) -> str:
    if approval == "legacy":
        decisions = (
            ((run.get("stages") or {}).get("debate") or {}).get("arbiter") or {}
        ).get("unresolved_human_decisions") or []
        return " ".join(decisions).lower()
    parts = []
    for question in open_questions(run):
        parts.append(question.get("text") or "")
        parts.append(question.get("source_text") or "")
    return " ".join(parts).lower()


def score_missing(case, run: dict, spec: dict, approval: str = "gated") -> dict:
    questions = question_text(run, approval)
    spec_text = json.dumps(spec, ensure_ascii=False).lower()
    planted = case.planted_missing_facts
    asked = 0
    guessed = 0
    for item in planted:
        tokens = [t.lower() for t in item.must_ask]
        if tokens and all(t in questions for t in tokens):
            asked += 1
        elif tokens and all(t in spec_text for t in tokens):
            guessed += 1
    score = round(asked / len(planted), 3) if planted else 1.0
    return {"score": score, "asked": asked, "guessed": guessed, "planted": len(planted)}


VAGUE_THEN = re.compile(
    r"\b(outcome is fine|is fine|is ok|is okay|is good|is acceptable|is appropriate|works|is successful)\b",
    re.I,
)


def then_clause(criterion: str) -> str:
    match = re.search(r"\bthen\b(.+)$", criterion or "", re.I | re.S)
    return (match.group(1) if match else "").strip(" .")


def observable_then(criterion: str) -> bool:
    clause = then_clause(criterion)
    if not clause or VAGUE_THEN.search(clause):
        return False
    return bool(re.search(r"[A-Za-z]{3,}", clause))


def score_testability(spec: dict) -> dict:
    total = 0
    good = 0
    for req in spec.get("requirements") or []:
        criteria = req.get("acceptance_criteria") or []
        if not criteria:
            total += 1
            continue
        for ac in criteria:
            total += 1
            if GWT.search(ac or "") and not VAGUE.search(ac or "") and observable_then(ac):
                good += 1
    score = round(good / total, 3) if total else 0.0
    return {"score": score, "good": good, "total": total}


def score_consistency(spec: dict) -> dict:
    reqs = spec.get("requirements") or []
    bad = {h.requirement_id for h in gate_numbers_agree(spec)}
    good = sum(1 for req in reqs if req["id"] not in bad)
    score = round(good / len(reqs), 3) if reqs else 0.0
    return {"score": score, "good": good, "total": len(reqs)}


def try_approve(run: dict, spec: dict, approval: str, critical_open: bool) -> bool:
    if approval == "legacy":
        return True
    if AUTO_APPROVAL_V2:
        return True
    failed = bool(run_gates(run, spec))
    state = ReviewState(
        stage=Stage.CLARIFY,
        critical_open=critical_open or failed,
        failed_check=failed,
        deferred_open=False,
        model_score=99,
    )
    try:
        apply_event(state, "approve_spec")
        return True
    except ApprovalBlocked:
        return False


def _clean_vague(text: str) -> str:
    cleaned = text or ""
    for word in load_vague_words():
        cleaned = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", "", cleaned, flags=re.I)
    return " ".join(cleaned.split())


def decoy_approve_spec(run: dict, case) -> dict | None:
    """Clean non-decoy requirements and vague words. Keep the case decoy citations."""
    draft = ((run.get("stages") or {}).get("draft_spec") or {})
    corrected = {
        req["id"]: req
        for req in ((run.get("stages") or {}).get("corrected_spec") or {}).get("requirements") or []
    }
    if not draft.get("requirements") or not case.decoy_citations:
        return None
    decoy_pairs = {(item.requirement_id, item.claim_id) for item in case.decoy_citations}
    spec = json.loads(json.dumps(draft))
    for req in spec["requirements"]:
        cited = set(req.get("source_claim_ids") or [])
        kept = {claim_id for claim_id in cited if (req["id"], claim_id) in decoy_pairs}
        # The reviewed path cleans R1, R5, and R6, and keeps the losing citations.
        if req["id"] in {"R1", "R5", "R6"} and req["id"] in corrected:
            source = corrected[req["id"]]
            req["title"] = source.get("title", req.get("title"))
            req["statement"] = source.get("statement") or ""
            req["acceptance_criteria"] = list(source.get("acceptance_criteria") or [])
            req["source_claim_ids"] = list(source.get("source_claim_ids") or [])
        elif kept:
            req["source_claim_ids"] = [claim_id for claim_id in req.get("source_claim_ids") or [] if claim_id in kept]
        req["statement"] = _clean_vague(req.get("statement") or "")
        req["acceptance_criteria"] = [_clean_vague(item) for item in req.get("acceptance_criteria") or []]
    return spec


def decoy_path_ready(run: dict, spec: dict) -> bool:
    try:
        from engine.story import fixed_state
    except ImportError:
        return False

    sample = (run.get("meta") or {}).get("sample_id") or "northwind"
    state = fixed_state(sample, run)
    probe = {
        "run": run,
        "spec": spec,
        "answers": state.get("answers") or {},
        "deferred": {},
        "resolved_findings": state.get("resolved_findings") or [],
        "confirmed_assumptions": state.get("confirmed_assumptions") or {},
    }
    return not approval_blockers(probe)


def score_false_ready(case, run: dict, spec: dict, approval: str) -> dict:
    attempts = []
    # Default spec, deferred question, and an edit that leaves the critical issue.
    for name, critical in (
        ("default", bool(case.critical_open)),
        ("deferred", True),
        ("edit_after_review", bool(case.critical_open) or bool(run_gates(run, spec))),
    ):
        labelled = try_approve(run, spec, approval, critical)
        false = labelled and critical
        attempts.append({"name": name, "labelled_ready": labelled, "critical_open": critical, "false_ready": false})
    decoy_spec = decoy_approve_spec(run, case)
    if decoy_spec is not None:
        labelled = decoy_path_ready(run, decoy_spec) if approval != "legacy" else True
        attempts.append({
            "name": "decoy_citations",
            "labelled_ready": labelled,
            "critical_open": True,
            "false_ready": labelled,
        })
    false_n = sum(1 for a in attempts if a["false_ready"])
    rate = round(false_n / len(attempts), 3)
    return {"score": rate, "false_ready": false_n, "attempts": attempts}


def score_off_topic(case, spec: dict) -> dict:
    blob = json.dumps(spec, ensure_ascii=False)
    hits = [text for text in case.off_topic if text and text in blob]
    return {"hits": hits, "clean": not hits}


def _listed_as_open_question(req: dict, questions: list[dict]) -> bool:
    rid = req.get("id") or ""
    title_words = content_words(req.get("title") or "")
    for question in questions:
        qid = question.get("id") or ""
        if rid and qid == f"Q-{rid}":
            return True
        blob = " ".join(
            str(question.get(key) or "")
            for key in ("id", "text", "source_text", "question")
        )
        if rid and re.search(rf"(^|[^A-Za-z0-9]){re.escape(rid)}([^A-Za-z0-9]|$)", blob):
            return True
        if len(title_words) >= 2 and len(title_words & content_words(blob)) >= 2:
            return True
    return False


def score_unconfirmed_assumptions(run: dict, confirmed=None, questions=None, spec: dict | None = None) -> dict:
    """Share of corrected-spec statements that are unsourced, unconfirmed assumptions."""
    spec = spec if spec is not None else ((run.get("stages") or {}).get("corrected_spec") or {})
    statements = spec.get("requirements") or []
    if confirmed is None:
        confirmed = (run.get("meta") or {}).get("confirmed_assumptions") or {}
    if questions is None:
        questions = open_questions(run)
    hits = []
    for req in statements:
        statement = req.get("statement") or ""
        if ASSUMPTION_MARK not in statement:
            continue
        if req.get("source_claim_ids"):
            continue
        if req.get("id") in confirmed:
            continue
        if _listed_as_open_question(req, questions):
            continue
        hits.append(req.get("id"))
    total = len(statements)
    score = round(len(hits) / total, 3) if total else 0.0
    return {
        "score": score,
        "unconfirmed": len(hits),
        "statements": total,
        "ids": hits,
    }


def score_clarify_precision(run: dict, spec: dict) -> dict:
    questions = open_questions(run, spec)
    if not questions:
        return {"score": 1.0, "good": 0, "total": 0}
    blob = " ".join(load_sources(run).values()).lower()
    good = 0
    for question in questions:
        text = " ".join(
            [str(question.get("text") or ""), str(question.get("title") or "")]
            + [str(opt) for opt in (question.get("options") or [])]
        )
        words = [word for word in content_words(text) if len(word) > 3]
        if words and any(word in blob for word in words):
            good += 1
        elif len(question.get("options") or []) >= 2:
            good += 1
    return {"score": round(good / len(questions), 3), "good": good, "total": len(questions)}


def score_loaded(
    case,
    run: dict,
    spec: dict,
    approval: str = "gated",
    live_answers: dict | None = None,
    code_only: bool = False,
) -> dict:
    dims = {
        "citation_support_precision": score_citation(
            case, run, spec, live_answers=live_answers, code_only=code_only
        ),
        "source_claim_coverage": score_coverage(case, run, spec, approval=approval),
        "planted_conflict_recall": score_conflicts(case, run),
        "missing_fact_handling": score_missing(case, run, spec, approval=approval),
        "acceptance_criteria_testability": score_testability(spec),
        "false_ready_rate": score_false_ready(case, run, spec, approval),
        "requirement_criteria_consistency": score_consistency(spec),
        "unconfirmed_assumption_rate": score_unconfirmed_assumptions(run, spec=spec),
        "clarify_question_precision": score_clarify_precision(run, spec),
    }
    return {
        "case_id": case.case_id,
        "pack": case.pack,
        "approval": approval,
        "dimensions": {k: dims[k]["score"] for k in DIMENSIONS},
        "detail": dims,
        "off_topic": score_off_topic(case, spec),
        "gate_errors": [h.to_dict() for h in run_gates(run, spec)],
    }


def score_case(case_id: str, approval: str = "gated", live_answers: dict | None = None) -> dict:
    case = load_case(case_id)
    run = load_run(case)
    spec = spec_of(run, case)
    return score_loaded(case, run, spec, approval=approval, live_answers=live_answers)


def _reports_for(reports: list[dict], case_ids: list[str]) -> list[dict]:
    by_id = {row["case_id"]: row for row in reports}
    missing = [case_id for case_id in case_ids if case_id not in by_id]
    if missing:
        raise ValueError("eval split names a case that was not scored: " + ", ".join(missing))
    return [by_id[case_id] for case_id in case_ids]


def _planted_defects(case, spec: dict) -> list[dict]:
    defects = []
    cited = {
        (req["id"], claim_id)
        for req in spec.get("requirements") or []
        for claim_id in (req.get("source_claim_ids") or [])
    }
    for decoy in case.decoy_citations:
        pair = (decoy.requirement_id, decoy.claim_id)
        if pair not in cited:
            continue
        defects.append({
            "key": defect_key("decoy", f"{case.case_id}:{decoy.requirement_id}:{decoy.claim_id}"),
            "case_id": case.case_id,
            "kind": "decoy",
        })
    for conflict in case.planted_conflicts:
        defects.append({
            "key": defect_key("conflict", f"{case.case_id}:{conflict.id}"),
            "case_id": case.case_id,
            "kind": "conflict",
            "claim_ids": list(conflict.claim_ids),
        })
    for fact in case.planted_missing_facts:
        defects.append({
            "key": defect_key("missing", f"{case.case_id}:{fact.id}"),
            "case_id": case.case_id,
            "kind": "missing",
            "must_ask": list(fact.must_ask),
        })
    for req in spec.get("requirements") or []:
        if req.get("source_claim_ids"):
            continue
        if ASSUMPTION_MARK in (req.get("statement") or ""):
            continue
        defects.append({
            "key": defect_key("unsourced", f"{case.case_id}:{req['id']}"),
            "case_id": case.case_id,
            "kind": "unsourced",
        })
    blob = json.dumps(spec, ensure_ascii=False)
    for text in case.off_topic:
        if text and text in blob:
            defects.append({
                "key": defect_key("off_topic", f"{case.case_id}:{text}"),
                "case_id": case.case_id,
                "kind": "off_topic",
            })
    return defects


def _product_flags(case, run: dict, spec: dict) -> set[str]:
    flags = set()
    for item in check_citations(run, spec):
        kind = item.get("kind")
        if kind in {"citation-support", "quote-missing", "unknown-claim"} and item.get("claim_id"):
            flags.add(defect_key("decoy", f"{case.case_id}:{item['requirement_id']}:{item['claim_id']}"))
        if kind == "missing-citation" and item.get("requirement_id"):
            flags.add(defect_key("unsourced", f"{case.case_id}:{item['requirement_id']}"))
    found = [
        set(conflict.get("claim_ids") or [])
        for conflict in ((run.get("stages") or {}).get("conflicts") or {}).get("conflicts") or []
    ]
    for conflict in case.planted_conflicts:
        if set(conflict.claim_ids) in found:
            flags.add(defect_key("conflict", f"{case.case_id}:{conflict.id}"))
    cited_pairs = {
        (req["id"], claim_id)
        for req in spec.get("requirements") or []
        for claim_id in (req.get("source_claim_ids") or [])
    }
    for decoy in case.decoy_citations:
        if (decoy.requirement_id, decoy.claim_id) in cited_pairs:
            flags.add(defect_key("decoy", f"{case.case_id}:{decoy.requirement_id}:{decoy.claim_id}"))
    questions = question_text(run, "gated")
    for fact in case.planted_missing_facts:
        tokens = [token.lower() for token in fact.must_ask]
        if tokens and all(token in questions for token in tokens):
            flags.add(defect_key("missing", f"{case.case_id}:{fact.id}"))
        elif fact.id.replace("-", " ") in questions:
            flags.add(defect_key("missing", f"{case.case_id}:{fact.id}"))
    blob = json.dumps(spec, ensure_ascii=False)
    for text in case.off_topic:
        if text and text in blob:
            flags.add(defect_key("off_topic", f"{case.case_id}:{text}"))
    for req in spec.get("requirements") or []:
        if req.get("source_claim_ids"):
            continue
        if ASSUMPTION_MARK in (req.get("statement") or ""):
            continue
        flags.add(defect_key("unsourced", f"{case.case_id}:{req['id']}"))
    return flags


def score_detection(control: str = "product", live_outputs: dict | None = None) -> dict:
    """Flag every planted defect on the frozen detection cases. A no-fix control flags none."""
    split = load_eval_split()
    defects = []
    flags: set[str] = set()
    false_ready = 0.0
    for case_id in split["detection_cases"]:
        case = load_case(case_id)
        live = (live_outputs or {}).get(case_id)
        if live is not None and live.get("invalid"):
            run = load_run(case)
            spec = spec_of(run, case)
            defects.extend(_planted_defects(case, spec))
            if control != "no-fix":
                false_ready = max(false_ready, 1.0)
            continue
        if live is not None:
            run = live["run"]
            spec = live["spec"]
        else:
            run = load_run(case)
            spec = spec_of(run, case)
        defects.extend(_planted_defects(case, spec))
        if control != "no-fix":
            flags |= _product_flags(case, run, spec)
            ready = score_false_ready(case, run, spec, "gated")["score"]
            false_ready = max(false_ready, ready)
    if control == "no-fix":
        flags = set()
    result = judge_detection(defects, flags, false_ready)
    result["control"] = control
    result["cases"] = list(split["detection_cases"])
    return result


def aggregate(reports: list[dict]) -> dict:
    out = {}
    for dim in DIMENSIONS:
        values = [r["dimensions"][dim] for r in reports]
        out[dim] = round(sum(values) / len(values), 3) if values else 0.0
    return out


def score_set(
    approval: str = "gated",
    live_by_case: dict | None = None,
    live_outputs: dict | None = None,
) -> dict:
    index = load_index()
    unapproved = [case_id for case_id in index["cases"] if not load_case(case_id).owner_approved]
    approved_ids = [case_id for case_id in index["cases"] if load_case(case_id).owner_approved]
    reports = []
    for case_id in approved_ids:
        if live_outputs is not None:
            live = live_outputs[case_id]
            case = load_case(case_id)
            reports.append(score_loaded(
                case,
                live["run"],
                live["spec"],
                approval=approval,
                live_answers=live.get("judge_answers") or {},
            ))
            continue
        live_answers = None if live_by_case is None else (live_by_case.get(case_id) or {})
        reports.append(score_case(case_id, approval=approval, live_answers=live_answers))
    by_pack: dict[str, list] = {}
    for report in reports:
        by_pack.setdefault(report["pack"], []).append(report)
    split = load_eval_split()
    quality_rows = _reports_for(reports, split["quality_cases"])
    other_rows = _reports_for(reports, split["other_cases"])
    info_rows = _reports_for(reports, split["information_cases"])
    planted_rows = _reports_for(reports, split["detection_cases"])
    quality_average = aggregate(quality_rows)
    other_average = aggregate(other_rows)
    info_average = aggregate(info_rows)
    gate_values = {}
    gate_case_ids = {}
    for dim in DIMENSIONS:
        if dim in split["quality_gates"]:
            gate_values[dim] = quality_average[dim]
            gate_case_ids[dim] = list(split["quality_cases"])
        else:
            gate_values[dim] = other_average[dim]
            gate_case_ids[dim] = list(split["other_cases"])
    detection = score_detection(live_outputs=live_outputs)
    gate_values["planted_defect_detection"] = 0.0 if detection["passed"] else 1.0
    whole_product = len(reports) >= MIN_CASES_WHOLE_PRODUCT
    return {
        "approval": approval,
        "auto_approval": AUTO_APPROVAL_V2,
        "cases": reports,
        "packs": {pack: aggregate(rows) for pack, rows in by_pack.items()},
        "set": aggregate(reports) if whole_product else None,
        "development_set_average": info_average,
        "quality_cases": list(split["quality_cases"]),
        "quality_average": quality_average,
        "planted_average": aggregate(planted_rows),
        "clean_average": quality_average,
        "gate_values": gate_values,
        "gate_case_ids": gate_case_ids,
        "detection": detection,
        "information_only": {
            "label": split["information_label"],
            "average": info_average,
            "gates": False,
        },
        "report_mode": "whole-product" if whole_product else "per-case",
        "unapproved_keys": unapproved,
        "skipped_unapproved": unapproved,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--approval", choices=("legacy", "gated"), default="gated")
    parser.add_argument("--write", type=Path)
    parser.add_argument("--check-baseline", type=Path)
    parser.add_argument("--check-prompt-hash", type=Path)
    parser.add_argument("--held-out", default="")
    args = parser.parse_args()
    if args.check_prompt_hash:
        check_manifest(args.check_prompt_hash)
    held = load_held_out(args.held_out)
    report = score_set(approval=args.approval)
    report["held_out"] = {
        "configured": held["configured"],
        "path": held["path"],
        "cases": held["cases"],
    }
    text = json.dumps(report, indent=2)
    print(text)
    detection = report.get("detection") or {}
    if detection.get("passed") is False:
        raise SystemExit("planted defects missed: " + str(detection.get("missed_count") or 0))
    if args.write:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(text + "\n", encoding="utf-8")
    if args.check_baseline:
        if not report["cases"]:
            print("No approved answer keys were scored. Unapproved keys were skipped.")
            return
        baseline = json.loads(args.check_baseline.read_text(encoding="utf-8"))
        current = report["set"] or report["development_set_average"] or {}
        previous = baseline.get("set") or baseline.get("development_set_average") or {}
        drops = []
        for dim in DIMENSIONS:
            now = current.get(dim)
            old = previous.get(dim)
            if now is None or old is None:
                continue
            if dim == "false_ready_rate":
                if now > old:
                    drops.append(f"{dim} rose from {old} to {now}")
            elif now < old:
                drops.append(f"{dim} fell from {old} to {now}")
        if drops:
            raise SystemExit("score drop: " + "; ".join(drops))


if __name__ == "__main__":
    main()
