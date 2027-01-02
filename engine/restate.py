"""Restate the goal, success measure, and decision rules before any doc is written."""

from __future__ import annotations

from pathlib import Path

from engine.docs import decision_rows, load_recorded_docs, sample_id_for, source_pack
from engine.slice1 import load_bundled_run, load_sources, open_questions, quote_cite_ok, quote_in_source, quote_line_span

_WRITES = 0
NOT_IN_SOURCE = "Not in source"
FIELD_NAMES = ("goal", "success_measure", "decision_rules")

RECORDED_FIELDS = {
    "northwind": {
        "goal": ("transcript-01-kickoff.md", "The risk engine scores each driver case and opens a case record with the driver id and the risk score."),
        "success_measure": None,
        "decision_rules": ("runbook-enforcement-policy.md", "A risk ops reviewer approves every suspension before it takes effect."),
    },
    "rebalance": {
        "goal": ("transcript-01-kickoff.md", "When a zone stays short of drivers, the agent proposes a rebalance plan."),
        "success_measure": None,
        "decision_rules": ("runbook-action-approval.md", "A marketplace operator approves every rebalance plan before the workflow executes it."),
    },
    "graduation": {
        "goal": ("transcript-02-rule-change.md", "A rule moves to automatic execution only after 300 evaluations."),
        "success_measure": None,
        "decision_rules": ("policy-automation-governance.md", "The ops sponsor approves every move to automatic execution, and the approval is recorded."),
    },
    "insurance": {
        "goal": ("transcript-01-founder-direction.md", "Then the headline decision: claims under 5 million VND that pass AI triage get auto-approved instantly."),
        "success_measure": ("transcript-01-founder-direction.md", "Forty-eight hours from approval to money in the customer's account."),
        "decision_rules": ("transcript-01-founder-direction.md", "Any fraud flag routes to a human investigator, always."),
    },
    "support": {
        "goal": ("transcript-support.md", "Customers open a ticket in the help centre with a subject and a description."),
        "success_measure": ("policy-support.md", "Every new ticket receives a first reply within 4 hours."),
        "decision_rules": ("transcript-support.md", "A ticket with the word urgent goes to a human agent within 15 minutes."),
    },
}


def reset_writes() -> None:
    global _WRITES
    _WRITES = 0


def write_count() -> int:
    return _WRITES


def _missing() -> dict:
    return {"text": NOT_IN_SOURCE, "quote": "", "file": "", "line": 0, "line_end": 0, "cite": ""}


def _cite(start: int, end: int) -> str:
    if start == end:
        return str(start)
    return f"{start}-{end}"


def _verified_field(pack: Path, file_name: str, quote: str) -> dict:
    path = pack / file_name
    if not path.exists():
        return _missing()
    text = path.read_text(encoding="utf-8")
    if not quote_in_source(quote, text):
        return _missing()
    span = quote_line_span(quote, text)
    if span is None:
        return _missing()
    start, end = span
    cite = _cite(start, end)
    if not quote_cite_ok(quote, text, cite):
        return _missing()
    return {
        "text": quote,
        "quote": quote,
        "file": file_name,
        "line": start,
        "line_end": end,
        "cite": cite,
    }


def restatement(run: dict, sample_id: str | None = None) -> dict:
    spec = (run.get("stages") or {}).get("corrected_spec") or (run.get("stages") or {}).get("draft_spec") or {}
    scope = spec.get("out_of_scope") or []
    pack = source_pack(sample_id) if sample_id else None
    recorded = RECORDED_FIELDS.get(sample_id or "", {})
    fields = {}
    for name in FIELD_NAMES:
        chosen = recorded.get(name)
        if pack is not None and chosen:
            fields[name] = _verified_field(pack, chosen[0], chosen[1])
        else:
            fields[name] = _missing()
    decisions = []
    if sample_id:
        prd = load_recorded_docs(sample_id).get("prd") or ""
        decisions = decision_rows(prd)
    return {
        "goal": spec.get("summary") or spec.get("feature_name") or "",
        "scope": "; ".join(scope) if isinstance(scope, list) else str(scope),
        "sources": list(load_sources(run)),
        "fields": fields,
        "decisions": decisions,
    }


def restate_markdown(card: dict) -> str:
    lines = [
        "# Restate card",
        "",
        "## Goal",
        "",
        str(card.get("goal") or ""),
        "",
        "## Decisions",
        "",
        "| ID | Decision | Rationale | Source |",
        "| --- | --- | --- | --- |",
    ]
    for row in card.get("decisions") or []:
        lines.append(
            f"| {row.get('id') or ''} | {row.get('decision') or ''} | "
            f"{row.get('rationale') or ''} | {row.get('source') or ''} |"
        )
    if not card.get("decisions"):
        lines.append("| D-OPEN | Open question for engineer | Recorded sample | Open question for engineer |")
    return "\n".join(lines)


def render_restate_card(st_mod, run: dict) -> None:
    sample = sample_id_for(run)
    card = restatement(run, sample)
    st_mod.markdown(restate_markdown(card))


def restate_field_failures(fields: dict, pack: Path) -> list[str]:
    failures = []
    for name in FIELD_NAMES:
        field = fields.get(name) or {}
        text = (field.get("text") or "").strip()
        quote = (field.get("quote") or "").strip()
        if text == NOT_IN_SOURCE and not quote:
            continue
        if not quote:
            failures.append(f"{name} has no quote and is not '{NOT_IN_SOURCE}'")
            continue
        file_name = field.get("file") or ""
        path = pack / file_name
        if not file_name or not path.exists():
            failures.append(f"{name} quote has no source file")
            continue
        source = path.read_text(encoding="utf-8")
        if not quote_in_source(quote, source):
            failures.append(f"{name} quote is not in {file_name}")
        cite = str(field.get("cite") or field.get("line") or "")
        if not quote_cite_ok(quote, source, cite):
            failures.append(f"{name} quote cite {cite} does not match the source lines")
    return failures


def _prd_with_unsourced_questions(prd: str, sample_id: str) -> str:
    marker = "## 8. Open questions and To-Do"
    if marker not in prd:
        return prd
    head, tail = prd.split(marker, 1)
    rows = []
    for question in open_questions(load_bundled_run(sample_id)):
        requirement_id = question.get("requirement_id") or ""
        if not question.get("none_because") or not requirement_id:
            continue
        if requirement_id in tail.split("## 9.", 1)[0]:
            continue
        rows.append(f"| {question['text']} Open question for engineer |  |  |")
    if not rows:
        return prd
    section, rest = tail.split("## 9.", 1) if "## 9." in tail else (tail, "")
    section = section.rstrip() + "\n" + "\n".join(rows) + "\n\n"
    rebuilt = head + marker + section
    if rest:
        rebuilt += "## 9." + rest
    return rebuilt


def write_docs(sample_id: str, confirmed: bool = False) -> dict[str, str]:
    """The only doc-writing call. The confirm step calls this once."""
    if not confirmed:
        raise PermissionError("write_docs waits for confirm")
    global _WRITES
    _WRITES += 1
    docs = load_recorded_docs(sample_id)
    docs["prd"] = _prd_with_unsourced_questions(docs.get("prd") or "", sample_id)
    return docs
