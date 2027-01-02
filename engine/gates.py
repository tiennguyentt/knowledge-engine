"""Typed code gates. Rules come from engine.contract."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from engine.contract import ASSUMPTION_MARK, GWT_PATTERN

TECH = re.compile(r"\b(INSERT INTO|SELECT FROM|CREATE TABLE|cron job|Redis|Kafka|RabbitMQ|DynamoDB)\b")
from engine.slice1 import (
    check_citations,
    check_requirement_criteria,
    load_sources,
    numbers_in,
)

GWT = re.compile(GWT_PATTERN, re.I | re.S)
VAGUE_WORDS_PATH = Path(__file__).resolve().parent.parent / "config" / "vague_words.json"


def load_vague_words(path: Path | None = None) -> tuple[str, ...]:
    words = json.loads((path or VAGUE_WORDS_PATH).read_text(encoding="utf-8"))
    if not isinstance(words, list) or not words:
        raise ValueError("config/vague_words.json is empty")
    if len(words) != len(set(words)):
        raise ValueError("config/vague_words.json has duplicate terms")
    return tuple(str(word) for word in words)


def vague_pattern(words: tuple[str, ...] | None = None) -> re.Pattern:
    terms = words or load_vague_words()
    ordered = sorted(terms, key=len, reverse=True)
    body = "|".join(re.escape(term) for term in ordered)
    return re.compile(r"(?<!\w)(" + body + r")(?!\w)", re.I)


VAGUE = vague_pattern()


@dataclass(frozen=True)
class GateHit:
    code: str
    requirement_id: str
    message: str
    severity: str = "error"

    def to_dict(self) -> dict:
        return asdict(self)


def gate_no_source(spec: dict) -> list[GateHit]:
    hits = []
    for req in spec.get("requirements") or []:
        ids = req.get("source_claim_ids") or []
        tagged = ASSUMPTION_MARK in (req.get("statement") or "")
        if not ids and not tagged:
            hits.append(GateHit(
                "no-source",
                req["id"],
                f"{req['id']} has no source and no assumption label.",
            ))
    return hits


def gate_tech_prescription(spec: dict) -> list[GateHit]:
    """An untagged technology name is a design choice the sources did not make."""
    hits = []
    for req in spec.get("requirements") or []:
        statement = req.get("statement") or ""
        text = " ".join([req.get("title") or "", statement] + list(req.get("acceptance_criteria") or []))
        match = TECH.search(text)
        if match and ASSUMPTION_MARK not in statement and "[needs-" not in statement:
            hits.append(GateHit(
                "tech-prescription",
                req["id"],
                f"{req['id']} names {match.group(0)} with no source tag.",
            ))
    return hits


def gate_quote_exists(run: dict, spec: dict) -> list[GateHit]:
    hits = []
    for item in check_citations(run, spec):
        if item["kind"] in {"quote-missing", "unknown-claim"}:
            hits.append(GateHit(item["kind"], item["requirement_id"], item["message"]))
    return hits


def gate_citation_support(run: dict, spec: dict) -> list[GateHit]:
    hits = []
    for item in check_citations(run, spec):
        if item["kind"] == "citation-support":
            hits.append(GateHit("citation-support", item["requirement_id"], item["message"]))
    return hits


def gate_criteria_format(spec: dict) -> list[GateHit]:
    hits = []
    for req in spec.get("requirements") or []:
        statement = req.get("statement") or ""
        if VAGUE.search(statement):
            hits.append(GateHit(
                "criteria-vague",
                req["id"],
                f"{req['id']} statement uses a vague time word.",
            ))
        criteria = req.get("acceptance_criteria") or []
        if not criteria:
            hits.append(GateHit(
                "criteria-format",
                req["id"],
                f"{req['id']} has no acceptance criteria.",
            ))
        for i, ac in enumerate(criteria):
            if not GWT.search(ac or ""):
                hits.append(GateHit(
                    "criteria-format",
                    req["id"],
                    f"{req['id']} criterion {i + 1} does not use Given, When, and Then.",
                ))
            elif VAGUE.search(ac or ""):
                hits.append(GateHit(
                    "criteria-vague",
                    req["id"],
                    f"{req['id']} criterion {i + 1} uses a vague time word.",
                ))
            elif not _observable_then(ac or ""):
                hits.append(GateHit(
                    "criteria-format",
                    req["id"],
                    f"{req['id']} criterion {i + 1} Then clause does not state an observable result.",
                ))
    return hits


def _observable_then(criterion: str) -> bool:
    match = re.search(r"\bthen\b(.+)$", criterion or "", re.I | re.S)
    clause = (match.group(1) if match else "").strip(" .")
    if not clause:
        return False
    if re.search(
        r"\b(outcome is fine|is fine|is ok|is okay|is good|is acceptable|is appropriate|works|is successful)\b",
        clause,
        re.I,
    ):
        return False
    return bool(re.search(r"[A-Za-z]{3,}", clause))


def gate_numbers_agree(spec: dict) -> list[GateHit]:
    hits = []
    for item in check_requirement_criteria(spec):
        hits.append(GateHit("numbers-agree", item["requirement_id"], item["message"]))
    for req in spec.get("requirements") or []:
        if str(req.get("id", "")).startswith("MR"):
            continue
        stmt = (req.get("statement") or "").lower()
        stmt_vals = numbers_in(req.get("statement") or "")
        stmt_nums = {n.split()[0] for n in stmt_vals}
        for ac in req.get("acceptance_criteria") or []:
            ac_vals = numbers_in(ac)
            ac_nums = {n.split()[0] for n in ac_vals}
            extra = {n for n in ac_nums if n not in stmt_nums}
            if extra and any(tok in ac.lower() for tok in ("day", "hour", "minute", "second", "month", "vnd", "%", "dollar", "euro")):
                hits.append(GateHit(
                    "numbers-agree",
                    req["id"],
                    f"{req['id']} acceptance criterion uses {sorted(extra)} which the requirement does not.",
                ))
            stmt_units = []
            for item in stmt_vals:
                parts = item.split()
                if len(parts) >= 2:
                    stmt_units.append((parts[0], " ".join(parts[1:])))
            ac_units = []
            for item in ac_vals:
                parts = item.split()
                if len(parts) >= 2:
                    ac_units.append((parts[0], " ".join(parts[1:])))
            for num, unit in ac_units:
                others = {u for n, u in stmt_units if n == num and u != unit}
                if others:
                    hits.append(GateHit(
                        "numbers-agree",
                        req["id"],
                        f"{req['id']} uses {num} {unit} in a criterion and {num} {'/'.join(sorted(others))} in the statement.",
                    ))
    for req in spec.get("requirements") or []:
        stmt = (req.get("statement") or "").lower()
        for ac in req.get("acceptance_criteria") or []:
            text = ac.lower()
            if "retain" in stmt and "deleted" in text and "not" not in text:
                hits.append(GateHit(
                    "numbers-agree",
                    req["id"],
                    f"{req['id']} acceptance criterion deletes the record, but the requirement retains it.",
                ))
    seen = set()
    ordered = []
    for hit in hits:
        key = (hit.code, hit.requirement_id, hit.message)
        if key not in seen:
            seen.add(key)
            ordered.append(hit)
    return ordered


def run_gates(run: dict, spec: dict | None = None) -> list[GateHit]:
    spec = spec or run["stages"]["corrected_spec"]
    load_sources(run)
    hits: list[GateHit] = []
    hits.extend(gate_no_source(spec))
    hits.extend(gate_tech_prescription(spec))
    hits.extend(gate_quote_exists(run, spec))
    hits.extend(gate_citation_support(run, spec))
    hits.extend(gate_criteria_format(spec))
    hits.extend(gate_numbers_agree(spec))
    return hits


def gate_errors(run: dict, spec: dict | None = None) -> list[GateHit]:
    return [h for h in run_gates(run, spec) if h.severity == "error"]
