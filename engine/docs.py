"""Recorded doc set, export approval, and decision tables."""

from __future__ import annotations

import re
from pathlib import Path

from engine.doc_checks import check_doc_set

ROOT = Path(__file__).resolve().parent.parent
DOCSET = ROOT / "data" / "docset"
EXPECTED = DOCSET / "ke-sample-ops" / "pack" / "expected-output"
GENERATED = DOCSET / "generated"
PACK_SOURCES = {
    "northwind": ROOT / "data" / "northwind",
    "rebalance": ROOT / "data" / "northwind-rebalance",
    "graduation": ROOT / "data" / "northwind-graduation",
    "insurance": ROOT / "data" / "andigi",
    "support": ROOT / "data" / "support",
}
PACK_FROM_EVIDENCE = {
    "andigi": "insurance",
    "northwind": "northwind",
    "northwind-rebalance": "rebalance",
    "northwind-graduation": "graduation",
    "support": "support",
}
DOC_NAMES = ("prd", "sad", "hld", "lld", "tasks")
DOC_LABELS = {"prd": "PRD", "sad": "SAD", "hld": "HLD", "lld": "LLD", "tasks": "Tasks"}
PARENT_OF = {"prd": None, "sad": "prd", "hld": "sad", "lld": "hld", "tasks": "lld"}
REL_MD_LINK = re.compile(
    r"\[([^\]]+)\]\((?!https?:)(?!mailto:)(?!#)([^)]+\.md(?:#[^)]*)?)\)",
    re.I,
)


def drop_relative_doc_links(text: str) -> str:
    """Keep the label. Drop relative .md hrefs so Worker paths are not fetched."""
    return REL_MD_LINK.sub(r"\1", text)


def source_pack(sample_id: str) -> Path:
    try:
        return PACK_SOURCES[sample_id]
    except KeyError as exc:
        raise KeyError(f"unknown sample {sample_id}") from exc


def sample_id_for(run: dict) -> str:
    pack = (run.get("meta") or {}).get("evidence_pack") or "andigi"
    return PACK_FROM_EVIDENCE.get(pack, "insurance")


def load_recorded_docs(sample_id: str) -> dict[str, str]:
    folder = EXPECTED if sample_id == "northwind" else GENERATED / sample_id
    docs = {}
    for name in DOC_NAMES:
        path = folder / f"{name}.md"
        raw = path.read_text(encoding="utf-8") if path.exists() else ""
        docs[name] = drop_relative_doc_links(raw)
    return docs


def check_sample_docs(sample_id: str | dict, docs: dict[str, str] | None = None) -> list[dict]:
    if isinstance(sample_id, dict):
        texts = dict(sample_id)
        if not texts:
            return [{"doc": "none", "failures": ["empty docs"], "unresolved": []}]
        return check_doc_set(texts, pack=source_pack("northwind"))
    texts = docs if docs is not None else load_recorded_docs(sample_id)
    try:
        return check_doc_set(texts, pack=source_pack(sample_id))
    except FileNotFoundError as err:
        return [{"doc": "spec", "failures": [str(err)], "unresolved": []}]


def generated_after_parent(mode: str, approvals: dict | None) -> list[str]:
    approvals = approvals or {}
    if mode == "whole-set":
        return list(DOC_NAMES)
    generated = ["prd"]
    for name in DOC_NAMES[1:]:
        parent = PARENT_OF[name]
        if parent and approvals.get(parent):
            generated.append(name)
        else:
            break
    return generated


def export_allowed(mode: str, approved: bool, checks_pass: bool, unresolved: bool) -> bool:
    if mode not in {"each-doc", "whole-set"}:
        return False
    return bool(approved and checks_pass and not unresolved)


def docs_ready(results: list[dict]) -> bool:
    if not results:
        return False
    return all(not row.get("failures") for row in results)


def unresolved_decisions(results: list[dict]) -> list[str]:
    found = []
    for row in results:
        found.extend(f"{row['doc']} {item}" for item in row.get("unresolved") or [])
    return found


def decision_rows(text: str) -> list[dict[str, str]]:
    rows = []
    header: list[str] = []
    for line in text.splitlines():
        if not header and line.startswith("|") and "ID" in line and "Decision" in line:
            header = [cell.strip() for cell in line.strip("|").split("|")]
            continue
        if header and line.startswith("| ---"):
            continue
        if header and line.startswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            by_name = {header[i]: cells[i] if i < len(cells) else "" for i in range(len(header))}
            rid = by_name.get("ID") or (cells[0] if cells else "")
            source = by_name.get("Source") or (cells[3] if len(cells) > 3 else "")
            if not rid or not source:
                continue
            rows.append({
                "id": rid,
                "decision": by_name.get("Decision") or (cells[1] if len(cells) > 1 else ""),
                "rationale": by_name.get("Rationale") or by_name.get("Why") or "",
                "source": source,
            })
        elif header:
            break
    return rows
