#!/usr/bin/env python3
"""Run the doc checker on the expected output and on copies with one fault each."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "scripts" / "check_docs.py"
EXPECTED = ROOT / "data" / "docset" / "ke-sample-ops" / "pack" / "expected-output"


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def change_table(folder: Path, doc: str, heading: str, change) -> None:
    path = folder / f"{doc}.md"
    lines = path.read_text().splitlines()
    start = lines.index(heading)
    out = lines[: start + 1]
    header = None
    inside = True
    for line in lines[start + 1 :]:
        if line.startswith("#"):
            inside = False
        if inside and line.startswith("|"):
            row = cells(line)
            if header is None:
                header = row
            elif not all(set(c) <= set("-: ") for c in row):
                data = dict(zip(header, row))
                result = change(data)
                if result is None:
                    continue
                line = "| " + " | ".join(result[h] for h in header) + " |"
        out.append(line)
    path.write_text("\n".join(out) + "\n")


def first(folder: Path, doc: str, heading: str, column: str) -> str:
    text = (folder / f"{doc}.md").read_text().splitlines()
    start = text.index(heading)
    table = []
    for line in text[start + 1 :]:
        if line.startswith("#"):
            break
        if line.startswith("|"):
            table.append(cells(line))
    return dict(zip(table[0], table[2]))[column]


NFR = "### 5.1 Non-functional requirements"
EDGE = "### 5.2 Edge case master list"
REQ = "## 5. Requirements"


def set_cell(folder, doc, heading, rid, column, value):
    def change(data):
        if data.get("ID") == rid:
            data[column] = value
        return data
    change_table(folder, doc, heading, change)


def no_test_method(folder: Path) -> str:
    nid = first(folder, "prd", NFR, "ID")
    set_cell(folder, "prd", NFR, nid, "Test method", "")
    return f"prd: NFR {nid} has no test method"


def no_edge_case(folder: Path) -> str:
    rid = first(folder, "prd", REQ, "ID")

    def change(data):
        ids = [x.strip() for x in data["Requirement ID"].replace(";", ",").split(",") if x.strip()]
        if rid not in ids:
            return data
        rest = [x for x in ids if x != rid]
        if not rest:
            return None
        data["Requirement ID"] = ", ".join(rest)
        return data

    change_table(folder, "prd", EDGE, change)
    return f"prd: requirement {rid} has no linked edge case"


def no_downstream(folder: Path) -> str:
    nid = first(folder, "prd", NFR, "ID")
    for doc in ["sad", "hld", "lld"]:
        path = folder / f"{doc}.md"
        lines = path.read_text().splitlines()
        header = None
        for i, line in enumerate(lines):
            if not line.startswith("|"):
                header = None
                continue
            row = cells(line)
            if header is None:
                header = row
                continue
            if "PRD NFR ID" not in row and "PRD NFR ID" in header:
                k = header.index("PRD NFR ID")
                if k < len(row):
                    ids = [x.strip() for x in row[k].replace(";", ",").split(",") if x.strip()]
                    if nid in ids:
                        row[k] = ", ".join(x for x in ids if x != nid)
                        lines[i] = "| " + " | ".join(row) + " |"
        path.write_text("\n".join(lines) + "\n")
    return f"prd: NFR {nid} has no matching downstream row in SAD, HLD or LLD"


def no_numeric_target(folder: Path) -> str:
    nid = first(folder, "prd", NFR, "ID")
    set_cell(folder, "prd", NFR, nid, "Target", "Open question for engineer")
    return f"prd: NFR {nid} has no numeric target"


def unsourced_edge_number(folder: Path) -> str:
    eid = first(folder, "prd", EDGE, "ID")
    set_cell(folder, "prd", EDGE, eid, "Case", "The case has an unsupported value of 987654.")
    return f"prd: edge case {eid} Case number 987654 has no source quote"


def unsourced_nfr_number(folder: Path) -> str:
    nid = first(folder, "prd", NFR, "ID")
    set_cell(folder, "prd", NFR, nid, "Target", "987654 years")
    return f"prd: NFR {nid} Target number 987654 has no source quote"


def no_reason(folder: Path) -> str:
    rid = first(folder, "prd", REQ, "ID")
    edge_ids = []

    def change(data):
        ids = [x.strip() for x in data["Requirement ID"].replace(";", ",").split(",") if x.strip()]
        if rid in ids:
            data["Requirement ID"] = rid
            data["Case"] = "None, because "
            data["Expected behavior"] = ""
            edge_ids.append(data["ID"])
        return data

    change_table(folder, "prd", EDGE, change)
    return f"prd: requirement {rid} has no linked edge case"


def reasoned_none(folder: Path) -> str | None:
    rid = first(folder, "prd", REQ, "ID")

    def change(data):
        ids = [x.strip() for x in data["Requirement ID"].replace(";", ",").split(",") if x.strip()]
        if rid in ids:
            data["Requirement ID"] = rid
            data["Case"] = "None, because this test checks the exception row."
            data["Expected behavior"] = ""
        return data

    change_table(folder, "prd", EDGE, change)
    return None


def baseline(folder: Path) -> None:
    return None


def run(folder: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(CHECKER)]
    if folder is not None:
        cmd += ["--output-dir", str(folder)]
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)


def execute(name, mutate, positive=False, real=False) -> bool:
    with tempfile.TemporaryDirectory(prefix="ke-doc-test-") as tmp:
        folder = Path(tmp) / "expected-output"
        shutil.copytree(EXPECTED, folder)
        expected = mutate(folder)
        result = run(None if real else folder)
        if positive:
            good = result.returncode == 0 and "RESULT PASS" in result.stdout
        else:
            good = (
                result.returncode != 0
                and "RESULT FAIL" in result.stdout
                and expected in result.stdout
                and "prd: cannot be Approved while checks fail" in result.stdout
            )
        print(f"{'PASS' if good else 'FAIL'} test: {name} (checker exit={result.returncode})")
        for line in result.stdout.splitlines():
            if line.startswith("  - ") and "cannot be Approved" not in line:
                print(line)
        if not good:
            print(result.stdout)
            print(result.stderr, file=sys.stderr)
        return good


def main() -> int:
    outcomes = [execute("real expected output passes", baseline, positive=True, real=True)]
    negatives = [
        ("NFR with no test method", no_test_method),
        ("requirement with no edge case", no_edge_case),
        ("NFR with no downstream row", no_downstream),
        ("NFR with no numeric target", no_numeric_target),
        ("edge case with unsourced number", unsourced_edge_number),
        ("NFR with unsourced number", unsourced_nfr_number),
        ("edge-case exception with no reason", no_reason),
    ]
    for name, mutate in negatives:
        outcomes.append(execute(name, mutate))
    outcomes.append(execute("edge-case exception with a reason passes", reasoned_none, positive=True))
    print(f"TESTS {sum(outcomes)}/{len(outcomes)} passed")
    return 0 if all(outcomes) else 1


def test_check_docs_fault_suite():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
