"""Before-and-after sample story. Gates and scores are computed, not assumed."""

from __future__ import annotations

import difflib
import json
import re
from copy import deepcopy
from pathlib import Path

from engine.docs import sample_id_for, source_pack
from engine.gates import run_gates
from engine.pipeline import signoff_allowed
from engine.slice1 import (
    apply_insurance_corrections,
    apply_recorded_answer,
    apply_support_corrections,
    approval_blockers,
    assumption_requirements,
    claims_by_id,
    content_hash,
    current_spec,
    load_bundled_run,
    load_sources,
    open_questions,
    quote_in_source,
    resolve_assumption,
)
from engine.trust import eval_bars

ROOT = Path(__file__).resolve().parent.parent
CHAT_DIR = ROOT / "data" / "chat"
NORTHWIND_MARKERS = (
    "risk engine",
    "driver risk case",
    "risk ops reviewer",
)
NOT_IN_SOURCE = "Not in source"
GIVEN_WHEN_THEN = re.compile(r"given\s+.+\s+when\s+.+\s+then\s+.+", re.I)
ROLE_WORDS = (
    ("reviewer", "reviewer"),
    ("operator", "marketplace operator"),
    ("sponsor", "ops sponsor"),
    ("adjuster", "adjuster"),
    ("customer", "customer"),
    ("agent", "agent"),
    ("driver", "driver"),
)

RECORDED_ANSWERS = {
    "insurance": {
        "Q1": "Keep the 48-hour policy",
        "Q2": "Keep human review",
        "Q-R3": "Drop the 90-day period and keep re-verification as an assumption",
    },
    "support": {
        "Q1": "Keep the 4-hour policy",
    },
}


def recorded_answers(sample_id: str, run: dict) -> dict[str, str]:
    if sample_id in RECORDED_ANSWERS:
        return dict(RECORDED_ANSWERS[sample_id])
    return {
        item["id"]: item["answer"]
        for item in (run.get("stages") or {}).get("clarify") or []
        if item.get("id") and item.get("answer")
    }


def draft_state(sample_id: str, run: dict | None = None) -> dict:
    run = run or load_bundled_run(sample_id)
    return {
        "run": run,
        "spec": deepcopy(run["stages"]["draft_spec"]),
        "answers": {},
        "deferred": {},
        "resolved_findings": [],
        "confirmed_assumptions": {},
        "spec_approval": None,
    }


def gate_report(sample_id: str, state: dict) -> dict:
    run = state["run"]
    spec = current_spec(state)
    gates = run_gates(run, spec)
    blockers = approval_blockers(state)
    bars = eval_bars(sample_id, run, spec)
    scores_pass = all(bar["passed"] for bar in bars)
    passed = not gates and not blockers and scores_pass
    return {
        "gates": gates,
        "blockers": blockers,
        "bars": bars,
        "scores_pass": scores_pass,
        "passed": passed,
    }


def apply_recorded_fix(state: dict, sample_id: str) -> dict:
    """Apply the recorded revision, corrections, and clarify answers, then re-run the gates."""
    run = state["run"]
    state["spec"] = deepcopy(run["stages"]["corrected_spec"])
    state["answers"] = {}
    state["deferred"] = {}
    state["resolved_findings"] = []
    state["confirmed_assumptions"] = {}
    state["spec_approval"] = None
    if sample_id == "support":
        apply_support_corrections(state)
    elif sample_id in {"insurance", "insurance-scripted"}:
        apply_insurance_corrections(state)
    for question_id, choice in recorded_answers(sample_id, run).items():
        state["answers"][question_id] = choice
        apply_recorded_answer(state, question_id, choice)
    for question in open_questions(run, current_spec(state)):
        if question.get("none_because") and question["id"] not in state["answers"]:
            state["answers"][question["id"]] = (
                "None, because the recorded sample closed this unsourced requirement."
            )
    for req in assumption_requirements(current_spec(state)):
        resolve_assumption(state, req["id"], "confirm")
    report = gate_report(sample_id, state)
    if report["passed"] and signoff_allowed(run):
        state["spec_approval"] = {
            "reviewer": "Recorded sample",
            "version_id": "SPEC-RECORDED",
            "content_hash": content_hash(current_spec(state)),
        }
    return state


def fixed_state(sample_id: str, run: dict | None = None) -> dict:
    state = draft_state(sample_id, run)
    return apply_recorded_fix(state, sample_id)


def chat_sample_ids() -> list[str]:
    """Chat JSON stems under data/chat. Missing files are not invented."""
    if not CHAT_DIR.is_dir():
        return []
    return sorted(path.stem for path in CHAT_DIR.glob("*.json"))


def story_board(run: dict, sample_id: str) -> dict:
    """Before-and-after board for one recorded sample, including chat files on disk."""
    state = fixed_state(sample_id, run)
    report = gate_report(sample_id, state)
    draft = (run.get("stages") or {}).get("draft_spec") or {}
    revised = current_spec(state)
    return {
        "sample_id": sample_id,
        "passed": report["passed"],
        "blockers": len(report["blockers"]),
        "gates": len(report["gates"]),
        "changes": requirement_changes(run, draft, revised),
        "chat_samples": chat_sample_ids(),
    }


def story_passed(run: dict, sample_id: str) -> bool:
    return bool(story_board(run, sample_id)["passed"])


def _claim_label(run: dict, claim_id: str) -> str:
    claim = claims_by_id(run).get(claim_id) or {}
    source = (claim.get("sources") or [{}])[0]
    locator = source.get("locator") or ""
    if locator:
        return f"{claim_id} {locator}"
    file_name = source.get("source_file") or ""
    if file_name:
        return f"{claim_id} {file_name}"
    return claim_id


def requirement_changes(run: dict, before_spec: dict, after_spec: dict) -> list[dict]:
    before = {req["id"]: req for req in before_spec.get("requirements") or []}
    changes = []
    for req in after_spec.get("requirements") or []:
        previous = before.get(req["id"])
        before_ids = list((previous or {}).get("source_claim_ids") or [])
        after_ids = list(req.get("source_claim_ids") or [])
        statement_changed = (previous or {}).get("statement") != req.get("statement")
        criteria_changed = (previous or {}).get("acceptance_criteria") != req.get("acceptance_criteria")
        if previous and before_ids == after_ids and not statement_changed and not criteria_changed:
            continue
        was = ", ".join(before_ids) if before_ids else "no citation"
        now = ", ".join(_claim_label(run, claim_id) for claim_id in after_ids) if after_ids else "a confirmed assumption"
        if previous is None:
            note = f"added, now {now}"
            why = "The recorded revision added this requirement."
        else:
            note = f"was {was}, now {now}"
            why = _why(req["id"], before_ids, after_ids, statement_changed)
        changes.append({
            "id": req["id"],
            "note": note,
            "why": why,
            "before_ids": before_ids,
            "after_ids": after_ids,
        })
    return changes


def _why(requirement_id: str, before_ids: list[str], after_ids: list[str], statement_changed: bool) -> str:
    if requirement_id == "R2" and "W4" in after_ids:
        return "The recorded answer kept human review, so the citation moved to the policy section."
    if requirement_id == "R2" and "W7" in after_ids:
        return "The recorded answer kept reviewer approval, so the citation moved to the runbook."
    if requirement_id == "R2" and "W4" in after_ids and "W2" in before_ids:
        return "The recorded answer kept operator approval, so the citation moved to the runbook."
    if requirement_id == "R3" and "W11" in after_ids:
        return "The recorded answer moved the explanation window to the later meeting."
    if requirement_id == "R3":
        return "The recorded answer dropped the 90-day period the sources do not state."
    if before_ids != after_ids:
        return "The recorded correction replaced a citation the checks rejected."
    if statement_changed:
        return "The recorded answer changed the requirement text."
    return "The recorded correction changed this requirement."


def _role(statement: str) -> str:
    low = statement.lower().lstrip()
    for needle, role in ROLE_WORDS:
        if low.startswith(needle) or low.startswith("a " + needle) or low.startswith("the " + needle):
            return role
        if low.startswith("a risk ops " + needle) or low.startswith("a marketplace " + needle):
            return role
    return "person using this rule"


def _want(req: dict) -> str:
    title = (req.get("title") or "").strip()
    statement = (req.get("statement") or "").strip()
    text = title or statement
    text = re.sub(r"\[needs-[^\]]+\]\s*", "", text)
    return text.replace("|", "/").rstrip(".")


def _criterion(req: dict) -> str:
    for item in req.get("acceptance_criteria") or []:
        if GIVEN_WHEN_THEN.search(item or ""):
            return item.replace("|", "/")
    return ""


def _verified_quote(pack: Path, quote: str) -> tuple[str, str, int] | None:
    if not quote or not pack.exists():
        return None
    for path in sorted(pack.iterdir()):
        if path.suffix.lower() not in {".md", ".txt", ".sql", ".json"}:
            continue
        if path.name in {"answer-key.json", "draft-spec.json"}:
            continue
        text = path.read_text(encoding="utf-8")
        if not quote_in_source(quote, text):
            continue
        for index, line in enumerate(text.splitlines(), start=1):
            if quote in line:
                return path.name, quote, index
        return path.name, quote, 1
    return None


def benefit_for(req: dict, pack: Path, source_quote: str = "") -> str:
    found = _verified_quote(pack, source_quote)
    if not found:
        statement = (req.get("statement") or "").strip().rstrip(".")
        found = _verified_quote(pack, statement)
    if not found:
        return NOT_IN_SOURCE
    name, quote, line = found
    return f"'{quote}' {name} line {line}"


def user_story(req: dict, pack: Path, source_quote: str = "") -> str:
    criterion = _criterion(req)
    benefit = benefit_for(req, pack, source_quote)
    return (
        f"As a {_role(req.get('statement') or '')}, I want {_want(req)}, "
        f"so that {benefit}. {criterion}"
    ).strip()


def fill_prd_stories(prd: str, requirements: list[dict], pack: Path, quotes: dict[str, str] | None = None) -> str:
    quotes = quotes or {}
    by_id = {req.get("id"): req for req in requirements}
    lines = []
    for line in prd.splitlines():
        if not line.startswith("|"):
            lines.append(line)
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 6 or cells[0] not in by_id:
            lines.append(line)
            continue
        req = by_id[cells[0]]
        cells[2] = user_story(req, pack, quotes.get(cells[0], ""))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + ("\n" if prd.endswith("\n") else "")


def render_stories(st_mod, run: dict) -> None:
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    sample = sample_id_for(run)
    pack = source_pack(sample)
    stories = [user_story(req, pack) for req in (spec.get("requirements") or [])[:3]]
    if stories:
        st_mod.markdown("### Stories")
        for story in stories:
            st_mod.markdown(story)


def _chat_path(sample_id: str) -> Path:
    base = CHAT_DIR.resolve()
    path = (base / f"{Path(sample_id).name}.json").resolve()
    if path.parent != base:
        raise FileNotFoundError(f"missing chat sample: {sample_id}")
    return path


def recorded_turns(sample_id: str) -> list[dict]:
    path = _chat_path(sample_id)
    if not path.is_file():
        raise FileNotFoundError(f"missing chat sample: {sample_id}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    return list(raw.get("turns") or [])


def _requirement(spec: dict, requirement_id: str) -> dict:
    for item in spec.get("requirements") or []:
        if item.get("id") == requirement_id:
            return item
    raise KeyError(requirement_id)


def other_case_blocked(run: dict, spec: dict) -> list[str]:
    pack = (run.get("meta") or {}).get("evidence_pack") or "andigi"
    if pack in {"northwind", "northwind-rebalance", "northwind-graduation"}:
        return []
    hits = []
    for req in spec.get("requirements") or []:
        text = " ".join(
            [req.get("title") or "", req.get("statement") or ""]
            + list(req.get("acceptance_criteria") or [])
        ).lower().replace("-", " ")
        for marker in NORTHWIND_MARKERS:
            if marker.replace("-", " ") in text:
                hits.append(f"{req.get('id')} copies another case: {marker}")
    return hits


def propose_improve(run: dict, spec: dict, requirement_id: str) -> dict:
    target = _requirement(spec, requirement_id)
    sample = (run.get("meta") or {}).get("sample_id") or sample_id_for(run)
    path = _chat_path(sample)
    recorded = json.loads(path.read_text(encoding="utf-8")).get("improve") if path.is_file() else {}
    recorded = recorded or {}
    after = deepcopy(spec)
    dest = _requirement(after, requirement_id)
    before_text = dest.get("statement") or ""
    addition = recorded.get("append") or ""
    if addition and addition.strip() not in before_text:
        dest["statement"] = before_text.rstrip() + addition
    after_text = dest.get("statement") or ""
    diff = "\n".join(
        difflib.unified_diff(
            before_text.splitlines(),
            after_text.splitlines(),
            fromfile="before",
            tofile="after",
            lineterm="",
        )
    )
    gates = [hit.message for hit in run_gates(run, after)]
    gates.extend(other_case_blocked(run, after))
    return {
        "requirement_id": target.get("id") or requirement_id,
        "after": after,
        "diff": diff or after_text,
        "gates": gates,
        "spec_hash": content_hash(spec),
    }


def accept_improve(run: dict, spec: dict, proposal: dict) -> dict:
    built_for = proposal.get("spec_hash")
    if built_for and built_for != content_hash(spec):
        return {
            "applied": False,
            "approval": None,
            "reason": "A gate failed.",
            "gates": ["The spec changed after this proposal."],
        }
    after = proposal.get("after")
    if not isinstance(after, dict) or not (after.get("requirements") or []):
        return {
            "applied": False,
            "approval": None,
            "reason": "empty proposal",
            "gates": ["empty proposal"],
        }
    copied = other_case_blocked(run, after)
    if copied:
        return {"applied": False, "approval": None, "reason": "A gate failed.", "gates": copied}
    before_by = {item.get("id"): item for item in spec.get("requirements") or []}
    after_by = {item.get("id"): item for item in after.get("requirements") or []}
    sources = load_sources(run)
    blob = " ".join(sources.values())
    for rid, req in before_by.items():
        if req.get("source_claim_ids") and rid not in after_by:
            return {
                "applied": False,
                "approval": None,
                "reason": "sourced requirement deleted",
                "gates": [f"{rid} is sourced and cannot be deleted."],
            }
        new = after_by.get(rid) or {}
        if req.get("source_claim_ids") and not new.get("source_claim_ids"):
            return {
                "applied": False,
                "approval": None,
                "reason": "source links cleared",
                "gates": [f"{rid} cannot drop its source claim ids."],
            }
        extra = (new.get("statement") or "").replace(req.get("statement") or "", "", 1).strip()
        if req.get("source_claim_ids") and extra and extra not in blob:
            return {
                "applied": False,
                "approval": None,
                "reason": "unsourced amendment",
                "gates": [f"{rid} adds unsourced text."],
            }
    hits = [hit.message for hit in run_gates(run, after)]
    hits.extend(other_case_blocked(run, after))
    if hits:
        return {"applied": False, "approval": None, "reason": "A gate failed.", "gates": hits}
    spec.clear()
    spec.update(deepcopy(after))
    return {"applied": True, "approval": None, "reason": ""}


def render_recorded_chat(st_mod, run: dict) -> None:
    sample = sample_id_for(run)
    try:
        turns = recorded_turns(sample)
    except FileNotFoundError:
        st_mod.caption(f"No recorded chat for {sample}")
        return
    for turn in turns:
        st_mod.markdown(turn.get("text") or "")
