#!/usr/bin/env python3
"""Check the Knowledge Engine doc set against the eval files written before generation."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from engine.slice1 import normalize_ws, quote_in_source

ROOT = Path(__file__).resolve().parent.parent / "data" / "docset" / "ke-sample-ops"
TEMPLATES = Path(__file__).resolve().parent.parent / "data" / "docset" / "ke-doc-templates"
EVALS = TEMPLATES / "evals"
OUT = ROOT / "pack" / "expected-output"
PACK = ROOT / "pack"

DOCS = ["prd", "sad", "hld", "lld", "tasks"]
PARENT = {"prd": None, "sad": "prd.md", "hld": "sad.md", "lld": "hld.md", "tasks": "lld.md"}
STATUSES = {"Draft", "Ready for review", "Approved", "Rejected"}
DECISION_STATUSES = {"proposed", "approved"}
CITE = re.compile(
    r'(?:Source:\s*)?([A-Za-z0-9_.-]+\.(?:md|json|txt|sql))\s*(?:\|\s*)?"((?:\\.|[^"\\])*)"'
)
OPEN = "Open question for engineer"
NOT_IN_SOURCE = "Not in source"
STORY_GWT = re.compile(r"given\s+.+\s+when\s+.+\s+then\s+.+", re.I)
STORY_BENEFIT = re.compile(r"so that\s+(.+?)(?:\.\s+Given|\s+Given|$)", re.I)
DECISION_DOCS = {"prd", "sad", "hld", "lld"}


def parse_yaml(path: Path) -> dict:
    data: dict = {}
    key = None
    for raw in path.read_text().splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        if raw.startswith("  - "):
            item=raw[4:].strip()
            if len(item)>=2 and item[0]==item[-1] and item[0] in "\"'":
                item=item[1:-1]
            data.setdefault(key, []).append(item)
            continue
        if ":" in raw and not raw.startswith(" "):
            k, v = raw.split(":", 1)
            key = k.strip()
            v = v.strip()
            data[key] = v if v else []
    return data


def sections(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.startswith("#")]


def field_value(text: str, field: str) -> str | None:
    for line in text.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if cells and cells[0] == field:
                return cells[-1]
    return None


def table_after(text: str, heading: str) -> list[list[str]]:
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip() == heading:
            start = i + 1
            break
    if start is None:
        return []
    rows = []
    seen_header = False
    for line in lines[start:]:
        if line.startswith("#"):
            break
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            seen_header = True
            continue
        if not seen_header and not rows:
            rows.append(cells)  # header
            continue
        rows.append(cells)
    return rows


def source_text(name: str) -> str | None:
    if not PACK.is_dir():
        raise FileNotFoundError(f"pack dir missing: {PACK}")
    base = PACK.resolve()
    path = (base / Path(name).name).resolve()
    if path.parent != base or not path.is_file():
        return None
    return path.read_text()


def _quote_verified(quote: str) -> bool:
    needle = normalize_ws(quote)
    if not needle or not PACK.exists():
        return False
    paths = [
        path for path in PACK.iterdir()
        if path.suffix.lower() in {".md", ".txt", ".sql", ".json"}
        and path.name not in {"answer-key.json", "draft-spec.json"}
    ]
    paths.sort(key=lambda path: (path.suffix.lower() == ".json", path.name))
    for path in paths:
        text = path.read_text(encoding="utf-8")
        if needle not in normalize_ws(text):
            continue
        if quote_in_source(quote, text):
            return True
    return False


def user_story_failures(prd: str, pack: Path | None = None) -> list[str]:
    """One story per requirement. The benefit is a source quote or Not in source."""
    global PACK
    previous = PACK
    if pack is not None:
        PACK = pack
    failures = []
    try:
        _header, rows = dict_table(prd, REQ_HEADING)
        if not rows:
            return ["prd: no requirements for user stories"]
        for row in rows:
            rid = row.get("ID") or ""
            story = (row.get("User story") or "").strip()
            if not story:
                failures.append(f"prd: {rid} has no user story")
                continue
            if story.lower().count("so that") != 1:
                failures.append(f"prd: {rid} needs one user story")
            if not STORY_GWT.search(story):
                failures.append(f"prd: {rid} user story has no Given, When, Then acceptance criterion")
            match = STORY_BENEFIT.search(story)
            if not match:
                failures.append(f"prd: {rid} user story has no benefit")
                continue
            benefit = match.group(1).strip().rstrip(".")
            if benefit == NOT_IN_SOURCE or benefit.startswith(NOT_IN_SOURCE):
                continue
            quoted = re.search(r'"([^"]+)"|\'([^\']+)\'', benefit)
            quote = ""
            if quoted:
                quote = quoted.group(1) or quoted.group(2) or ""
            if not quote or not _quote_verified(quote):
                failures.append(f"prd: {rid} benefit has no source quote and is not '{NOT_IN_SOURCE}'")
    finally:
        PACK = previous
    return failures


def citations(text: str) -> list[tuple[str, str]]:
    found = []
    for m in CITE.finditer(text):
        quote = m.group(2).replace('\\"', '"').replace("\\|", "|")
        found.append((m.group(1), quote))
    return found


def content_lines(text: str) -> list[tuple[int, str, str]]:
    """Return content lines with the section they sit in."""
    lines = text.splitlines()
    section = ""
    out = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("#"):
            section = stripped
            continue
        if not stripped:
            continue
        if stripped.startswith("|") and set(stripped) <= set("|-: "):
            continue
        # table header: next non-empty is separator
        if stripped.startswith("|"):
            nxt = ""
            for later in lines[i + 1 :]:
                if later.strip():
                    nxt = later.strip()
                    break
            if nxt.startswith("|") and set(nxt) <= set("|-: "):
                continue
        out.append((i + 1, section, stripped))
    return out



REQ_HEADING = "## 5. Requirements"
NFR_HEADING = "### 5.1 Non-functional requirements"
EDGE_HEADING = "### 5.2 Edge case master list"
NFR_COLUMNS = ["ID", "Category", "Requirement", "Target", "Test method", "Source", "Goes to"]
EDGE_COLUMNS = ["ID", "Requirement ID", "Group", "Case", "Expected behavior", "Difficulty", "Source"]
NFR_CATEGORIES = {"performance", "availability", "security", "privacy", "audit", "recovery"}
DOWNSTREAM = {
    "sad": ["### 2.2 NFR targets"],
    "hld": ["### 1.3 Expected scale and SLA"],
}
NUMBER = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*(?!\w)")
EMPTY_VALUES = {"", "-", "n/a", "na", "none", "tbd", "todo", "not stated", "unknown"}


def blank(value: str) -> bool:
    v = value.strip()
    return v.lower() in EMPTY_VALUES or (v.startswith("[") and v.endswith("]"))


def id_list(value: str) -> list[str]:
    return [x.strip().strip(chr(96)) for x in re.split(r"[,;]", value) if x.strip()]


def numbers(value: str) -> list[str]:
    value = CITE.sub(" ", value)
    # Identifiers such as R1, NFR-1 and EC1 are not requirement values.
    value = re.sub(r"\b(?:NFR|EC|MR|R|T|D)-?\d+\b", " ", value)
    return NUMBER.findall(value)


def dict_table(text: str, heading: str) -> tuple[list[str], list[dict[str, str]]]:
    rows = table_after(text, heading)
    if not rows:
        return [], []
    header = rows[0]
    data = []
    for row in rows[1:]:
        data.append({h: row[i] if i < len(row) else "" for i, h in enumerate(header)})
    return header, data


def all_tables(text: str) -> list[tuple[str, list[str], list[dict[str, str]]]]:
    found = []
    section = ""
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("#"):
            section = line
        if line.startswith("|") and i + 1 < len(lines):
            sep = lines[i + 1].strip()
            if sep.startswith("|") and set(sep) <= set("|-: "):
                header = [c.strip() for c in line.strip("|").split("|")]
                data = []
                i += 2
                while i < len(lines) and lines[i].strip().startswith("|"):
                    cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                    data.append({h: cells[j] if j < len(cells) else "" for j, h in enumerate(header)})
                    i += 1
                found.append((section, header, data))
                continue
        i += 1
    return found


def destination(value: str) -> tuple[str, str] | None:
    m = re.fullmatch(r"\s*(SAD|HLD|LLD)\s+(.+?)\s*", value.strip(), re.I)
    if not m:
        return None
    return m.group(1).lower(), m.group(2).lstrip("#").strip()


def section_matches(heading: str, wanted: str) -> bool:
    actual = heading.lstrip("#").strip()
    return actual.lower() == wanted.lower() or actual.split(" ", 1)[0] == wanted


def none_reason(row: dict[str, str]) -> bool:
    for col in ["Case", "Expected behavior"]:
        value = CITE.sub("", row.get(col, "")).strip()
        m = re.match(r"None, because\s+(.+)", value, re.I)
        if m:
            reason = m.group(1).strip().rstrip(".").strip()
            if not blank(reason) and reason.lower() != "source:" and "[reason]" not in reason.lower():
                return True
    return False


def check_requirement_traceability(texts: dict[str, str], specific: list[str], ok) -> None:
    prd = texts["prd"]
    checks = {
        "each_functional_requirement_has_edge_case_or_reason",
        "each_nfr_has_numeric_target",
        "each_nfr_has_test_method",
        "each_nfr_has_downstream_row",
        "each_nfr_and_edge_case_number_has_source_or_open_question",
    }
    if not checks.intersection(specific):
        return

    req_header, reqs = dict_table(prd, REQ_HEADING)
    nfr_header, nfrs = dict_table(prd, NFR_HEADING)
    edge_header, edges = dict_table(prd, EDGE_HEADING)

    for col in ["ID", "Requirement"]:
        ok(col in req_header, f"prd: Requirements missing column {col}")
    for label, header, cols, rows_text, heading in [
        ("Non-functional requirements", nfr_header, NFR_COLUMNS, prd, NFR_HEADING),
        ("Edge case master list", edge_header, EDGE_COLUMNS, prd, EDGE_HEADING),
    ]:
        for col in cols:
            ok(col in header, f"prd: {label} missing column {col}")
        for row in table_after(rows_text, heading)[1:]:
            ok(len(row) == len(header), f"prd: {label} row {row[0] if row else ''} has {len(row)} cells; expected {len(header)}")

    downstream: list[tuple[str, str, dict[str, str]]] = []
    for doc in ["sad", "hld", "lld"]:
        doc_text = texts.get(doc, "")
        for heading in DOWNSTREAM.get(doc, []):
            header, _ = dict_table(doc_text, heading)
            ok("PRD NFR ID" in header, f"{doc}: {heading.lstrip('# ')} missing column PRD NFR ID")
        for section, header, data in all_tables(doc_text):
            if "PRD NFR ID" not in header:
                continue
            if doc in DOWNSTREAM and section not in DOWNSTREAM[doc]:
                continue
            for row in data:
                for nid in id_list(row.get("PRD NFR ID", "")):
                    other = [v for k, v in row.items() if k != "PRD NFR ID" and not blank(v)]
                    if other:
                        downstream.append((doc, section, {**row, "_nid": nid}))

    req_ids = [r.get("ID", "") for r in reqs]
    for kind, rows in [("requirement", reqs), ("NFR", nfrs), ("edge case", edges)]:
        seen: set[str] = set()
        for row in rows:
            rid = row.get("ID", "")
            ok(not blank(rid) and rid not in seen, f"prd: missing, empty or duplicate {kind} ID {rid!r}")
            seen.add(rid)

    if "each_functional_requirement_has_edge_case_or_reason" in specific:
        for edge in edges:
            for rid in id_list(edge.get("Requirement ID", "")):
                ok(rid in req_ids, f"prd: edge case {edge.get('ID', '')} links to unknown requirement {rid}")
            ok(bool(id_list(edge.get("Requirement ID", ""))), f"prd: edge case {edge.get('ID', '')} has no requirement ID")
        for req in reqs:
            rid = req.get("ID", "")
            linked = [e for e in edges if rid and rid in id_list(e.get("Requirement ID", ""))]
            covered = False
            for e in linked:
                case = e.get("Case", "")
                if re.match(r"None\b", case, re.I) or re.match(r"None\b", e.get("Expected behavior", ""), re.I):
                    covered = covered or none_reason(e)
                elif not blank(case) and not blank(e.get("Expected behavior", "")):
                    covered = True
            ok(covered, f"prd: requirement {rid} has no linked edge case and no 'None, because [reason]' row")

    for nfr in nfrs:
        nid = nfr.get("ID", "")
        ok(nfr.get("Category", "") in NFR_CATEGORIES,
           f"prd: NFR {nid} has invalid category {nfr.get('Category', '')!r}")

        if "each_nfr_has_numeric_target" in specific:
            target = nfr.get("Target", "")
            ok(not blank(target) and OPEN not in target and bool(numbers(CITE.sub("", target))),
               f"prd: NFR {nid} has no numeric target")

        if "each_nfr_has_test_method" in specific:
            method = nfr.get("Test method", "")
            ok(not blank(method) and OPEN not in method, f"prd: NFR {nid} has no test method")

        if "each_nfr_has_downstream_row" in specific:
            matches = [(doc, section) for doc, section, row in downstream if row["_nid"] == nid and nid]
            ok(bool(matches), f"prd: NFR {nid} has no matching downstream row in SAD, HLD or LLD")
            goes = [g.strip() for g in nfr.get("Goes to", "").split(";") if g.strip()]
            ok(bool(goes), f"prd: NFR {nid} has no Goes to section")
            for g in goes:
                dest = destination(g)
                exists = False
                if dest and dest[0] in texts:
                    exists = any(section_matches(h, dest[1]) for h in sections(texts[dest[0]]))
                ok(exists, f"prd: NFR {nid} Goes to unknown section {g!r}")
                if exists and dest:
                    linked = any(doc == dest[0] and section_matches(section, dest[1]) for doc, section in matches)
                    ok(linked, f"prd: NFR {nid} has no matching downstream row in {g}")

    nfr_ids = {n.get("ID", "") for n in nfrs}
    if "each_nfr_has_downstream_row" in specific:
        for doc, section, row in downstream:
            ok(row["_nid"] in nfr_ids, f"{doc}: {section.lstrip('# ')} links to unknown PRD NFR {row['_nid']}")

    if "each_nfr_and_edge_case_number_has_source_or_open_question" in specific:
        for kind, rows in [("NFR", nfrs), ("edge case", edges)]:
            for row in rows:
                source = row.get("Source", "")
                valid_quotes = []
                for src, quote in citations(source):
                    body = source_text(src)
                    valid = body is not None and bool(quote.strip()) and quote in body
                    ok(valid, f"prd: {kind} {row.get('ID', '')} quote not in {src}: {quote}")
                    if valid:
                        valid_quotes.append(quote)
                sourced = {n for q in valid_quotes for n in NUMBER.findall(q)}
                for col, value in row.items():
                    if col in {"ID", "Requirement ID", "Source", "Goes to"}:
                        continue
                    for num in numbers(value):
                        marked = OPEN in value or OPEN in source
                        ok(num in sourced or marked,
                           f"prd: {kind} {row.get('ID', '')} {col} number {num} has no source quote and is not marked open")


def structural_lines(template: str) -> set[str]:
    """Exact traceability labels from the template do not need a source quote."""
    return {
        line.strip() for line in template.splitlines()
        if line.strip().startswith("Added for traceability.")
    }


def check_doc(name: str, texts: dict[str, str]) -> dict:
    ev = parse_yaml(EVALS / f"{name}.yaml")
    text = texts[name]
    failures = []
    checks = 0

    def ok(cond: bool, msg: str):
        nonlocal checks
        checks += 1
        if not cond:
            failures.append(msg)

    for heading in ev.get("required_sections", []):
        ok(heading in sections(text), f"{name}: missing section {heading}")

    template = (TEMPLATES / f"{name}.md").read_text()
    for heading in sections(template):
        if heading.startswith("# ") and not heading.startswith("##"):
            continue
        ok(heading in sections(text), f"{name}: template heading missing: {heading}")

    for field in ev.get("header_fields", []):
        ok(field_value(text, field) is not None, f"{name}: missing header field {field}")

    status = field_value(text, "Document status")
    ok(status in STATUSES, f"{name}: status {status!r} is not a product status")

    hist = table_after(text, "## Change history")
    ok(bool(hist), f"{name}: change history missing")
    if hist:
        for col in ev.get("change_history_columns", []):
            ok(col in hist[0], f"{name}: change history missing column {col}")
        ok(len(hist) > 1, f"{name}: change history has no dated row")

    decisions = table_after(text, "## Decisions")
    ok(bool(decisions), f"{name}: Decisions section missing")
    decision_rows = []
    if decisions:
        for col in ev.get("decision_columns", []):
            ok(col in decisions[0], f"{name}: Decisions missing column {col}")
        decision_rows = decisions[1:]
        if name in DECISION_DOCS and not decision_rows:
            failures.append(f"{name}: Decisions table is empty")
            checks += 1
        seen_ids: set[str] = set()
        for row in decision_rows:
            if not row or blank(row[0]):
                failures.append(f"{name}: blank decision ID")
                checks += 1
                continue
            rid = row[0]
            checks += 1
            if rid in seen_ids:
                failures.append(f"{name}: duplicate decision ID {rid}")
            seen_ids.add(rid)
            if len(row) < 8:
                failures.append(f"{name}: decision row has {len(row)} cells")
                checks += 1
                continue
            checks += 1
            if row[7] not in DECISION_STATUSES:
                failures.append(f"{name}: decision {rid} status {row[7]!r}")
            if name in DECISION_DOCS:
                for index, label in ((2, "options"), (3, "chosen option"), (4, "why"), (5, "who decides")):
                    checks += 1
                    if blank(row[index]):
                        failures.append(f"{name}: decision {rid} has no {label}")
            checks += 1
            cites = citations(row[6])
            open_question = OPEN in (row[6] or "")
            if not cites and not open_question:
                failures.append(f"{name}: decision {rid} has no source quote")
            for src, quote in cites:
                body = source_text(src)
                checks += 1
                if body is None or quote not in body:
                    failures.append(f"{name}: decision {rid} quote not in {src}: {quote}")

    parent = PARENT[name]
    parent_value = field_value(text, "Parent document") or ""
    if parent is None:
        ok("None" in parent_value, f"{name}: parent should be none")
    else:
        ok(parent in parent_value, f"{name}: parent link to {parent} missing")
        ok(parent.replace(".md","") in texts, f"{name}: parent file {parent} missing")

    for lineno, section, line in content_lines(text):
        if section in {"## Document header", "## Change history"}:
            continue
        # Labels are structural text, not product statements.
        if line in structural_lines(template):
            continue
        checks += 1
        cites = citations(line)
        if OPEN in line:
            continue
        if not cites:
            failures.append(f"{name}:{lineno}: statement has no quote and is not marked open: {line[:140]}")
            continue
        for src, quote in cites:
            body = source_text(src)
            if body is None or quote not in body:
                failures.append(f"{name}:{lineno}: quote not in {src}: {quote}")

    specific = ev.get("specific_checks", [])
    if "each_requirement_has_testable_acceptance_criteria" in specific:
        rows = table_after(text, "## 5. Requirements")[1:]
        ok(bool(rows), "prd: no requirements")
        for row in rows:
            checks += 1
            ac = row[3] if len(row) > 3 else ""
            if "Given " not in ac or " when " not in ac or " then " not in ac:
                failures.append(f"prd: {row[0]} has no testable acceptance criteria")

    if "each_actor_and_approval_boundary_traces_to_prd_requirement" in specific:
        prd_ids = set(re.findall(r"^\| (R\d+|MR\d+) \|", texts["prd"], re.M))
        actors = table_after(text, "### 3.2 Domain responsibilities")[1:]
        ok(bool(actors), "sad: no actors")
        for row in actors:
            checks += 1
            req = row[2] if len(row) > 2 else ""
            if req not in prd_ids:
                failures.append(f"sad: actor {row[0]} does not trace to a PRD requirement ({req})")
        boundaries = [r for r in table_after(text, "### 3.4 Cross-domain event rules")[1:]]
        ok(bool(boundaries), "sad: no approval boundaries")
        for row in boundaries:
            checks += 1
            found = re.findall(r"R\d+|MR\d+", " ".join(row))
            if not found or any(x not in prd_ids for x in found):
                failures.append(f"sad: approval boundary {row[0]} does not trace to a PRD requirement")

    if "each_component_maps_to_sad_element" in specific:
        sad_names = set()
        for row in table_after(texts["sad"], "### 3.2 Domain responsibilities")[1:]:
            sad_names.add(row[0])
        for row in table_after(texts["sad"], "### 3.1 Domain landscape (system context)")[1:]:
            sad_names.add(row[0])
        comps = table_after(text, "### 3.2 Component descriptions")[1:]
        ok(bool(comps), "hld: no components")
        for row in comps:
            checks += 1
            element = row[4] if len(row) > 4 else ""
            if element not in sad_names:
                failures.append(f"hld: component {row[1]} maps to unknown SAD element {element}")

    if "each_api_state_and_error_maps_to_hld_component" in specific:
        comps = {row[1] for row in table_after(texts["hld"], "### 3.2 Component descriptions")[1:]}
        apis = table_after(text, "### 4.2 API overview")
        # API overview is in HLD, not LLD. Check LLD methods as APIs.
        methods = table_after(text, "#### 2.1.1 Method")[1:]
        states = table_after(text, "## VIII. States")[1:]
        errors = table_after(text, "## IX. Errors")[1:]
        ok(bool(methods), "lld: no API methods")
        for row in methods:
            checks += 1
            comp = row[5] if len(row) > 5 else ""
            if comp not in comps:
                failures.append(f"lld: API {row[0]} maps to unknown HLD component {comp}")
        ok(bool(states), "lld: no states")
        for row in states:
            checks += 1
            comp = row[2] if len(row) > 2 else ""
            if comp not in comps:
                failures.append(f"lld: state {row[0]} maps to unknown HLD component {comp}")
        ok(bool(errors), "lld: no errors")
        for row in errors:
            checks += 1
            comp = row[2] if len(row) > 2 else ""
            if comp not in comps:
                failures.append(f"lld: error {row[0]} maps to unknown HLD component {comp}")

    if "each_acceptance_criterion_maps_to_task_and_test" in specific:
        spec_path = PACK / "corrected-spec.json"
        spec = json.loads(spec_path.read_text()) if spec_path.is_file() else {"requirements": []}
        task_rows = table_after(text, "## Task list")[1:]
        blob = "\n".join(" | ".join(r) for r in task_rows)
        for req in spec["requirements"]:
            for ac in req["acceptance_criteria"]:
                checks += 1
                matched = False
                for row in task_rows:
                    if ac in " | ".join(row) and len(row) > 3 and row[3].strip() and OPEN not in row[3]:
                        matched = True
                        break
                if not matched:
                    failures.append(f"tasks: acceptance criterion has no task and test: {req['id']} {ac}")

    if name == "prd":
        check_requirement_traceability(texts, specific, ok)
        for item in user_story_failures(text):
            failures.append(item)
            checks += 1

    unresolved = [r[0] for r in decision_rows if len(r) > 7 and r[7] == "proposed"]
    if status in {"Ready for review", "Approved"} and failures:
        failures.append(f"{name}: cannot be {status} while checks fail")
    if status == "Approved" and unresolved:
        failures.append(f"{name}: unresolved decisions block approval: {', '.join(unresolved)}")

    return {
        "doc": name,
        "checks": checks,
        "failures": failures,
        "decisions": len(decision_rows),
        "unresolved": unresolved,
        "status": status,
        "open_questions": text.count(OPEN),
        "eval_required_sections": len(ev.get("required_sections", [])),
        "eval_specific": len(specific),
    }


def check_restate_card(text: str) -> list[str]:
    failures = []
    if "Restate" not in text:
        failures.append("restate: missing Restate heading")
    if "Draft" not in text:
        failures.append("restate: status is not Draft")
    return failures


def check_doc_set(texts: dict[str, str], pack: Path | None = None) -> list[dict]:
    """Run the ported checker on the five docs. Source quotes are read from pack."""
    global PACK
    previous = PACK
    if pack is not None:
        PACK = pack
    missing = [name for name in DOCS if name not in texts]
    if missing:
        raise KeyError(f"missing doc keys: {', '.join(missing)}")
    try:
        if not PACK.is_dir():
            raise FileNotFoundError(f"pack dir missing: {PACK}")
        results = [check_doc(name, texts) for name in DOCS]
    finally:
        PACK = previous
    by = {row["doc"]: row for row in results}
    for child, parent in [("sad", "prd"), ("hld", "sad"), ("lld", "hld"), ("tasks", "lld")]:
        if by[child]["status"] == "Approved" and by[parent]["unresolved"]:
            by[child]["failures"].append(f"{child}: parent {parent} has unresolved decisions")
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUT, help="Directory containing the five docs.")
    args = parser.parse_args(argv)
    out = args.output_dir
    texts = {}
    missing = []
    for name in DOCS:
        path = out / f"{name}.md"
        if not path.exists():
            missing.append(name)
        else:
            texts[name] = path.read_text()
    if missing:
        print("FAIL missing", ", ".join(missing))
        return 1

    results = []
    for name in DOCS:
        results.append(check_doc(name, texts))

    # unresolved parent decisions block child approval
    by = {r["doc"]: r for r in results}
    chain = [("sad", "prd"), ("hld", "sad"), ("lld", "hld"), ("tasks", "lld")]
    for child, parent in chain:
        if by[child]["status"] == "Approved" and by[parent]["unresolved"]:
            by[child]["failures"].append(f"{child}: parent {parent} has unresolved decisions")

    failed = False
    for r in results:
        state = "PASS" if not r["failures"] else "FAIL"
        if r["failures"]:
            failed = True
        print(
            f"{state} {r['doc']}: checks={r['checks']} decisions={r['decisions']} "
            f"open_questions={r['open_questions']} status={r['status']} "
            f"eval_sections={r['eval_required_sections']} eval_specific={r['eval_specific']}"
        )
        for f in r["failures"]:
            print("  -", f)
    print("RESULT", "FAIL" if failed else "PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
