#!/usr/bin/env python3
"""Fail when a PR changes more than 400 lines of code against its base."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT = 400
CODE_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".mjs", ".cjs"}
EXEMPT_FILE = ROOT / "config" / "size-exempt-prefixes.txt"


def exempt_prefixes() -> tuple[str, ...]:
    lines = EXEMPT_FILE.read_text(encoding="utf-8").splitlines()
    return tuple(line.strip() for line in lines if line.strip() and not line.startswith("#"))


def is_code(path: str) -> bool:
    return Path(path).suffix in CODE_SUFFIXES


def is_exempt_fixture(path: str) -> bool:
    if is_code(path):
        return False
    return any(path == prefix.rstrip("/") or path.startswith(prefix) for prefix in exempt_prefixes())


def changed_numstat(base: str, head: str) -> list[tuple[int, int, str]]:
    out = subprocess.check_output(
        ["git", "diff", "--numstat", f"{base}...{head}"],
        cwd=ROOT,
        text=True,
    )
    rows = []
    for line in out.splitlines():
        added, deleted, path = line.split("\t", 2)
        if added == "-" or deleted == "-":
            continue
        rows.append((int(added), int(deleted), path))
    return rows


def code_changed_lines(base: str, head: str) -> int:
    total = 0
    for added, deleted, path in changed_numstat(base, head):
        if is_exempt_fixture(path):
            continue
        total += added + deleted
    return total


def main() -> None:
    base = os.environ.get("PR_SIZE_BASE") or os.environ.get("GITHUB_BASE_SHA")
    head = os.environ.get("PR_SIZE_HEAD") or "HEAD"
    if not base:
        try:
            base = subprocess.check_output(
                ["git", "rev-parse", "HEAD^"], cwd=ROOT, text=True
            ).strip()
        except subprocess.CalledProcessError:
            print("no base sha; skip size check on a single commit", file=sys.stderr)
            return
    total = code_changed_lines(base, head)
    print(f"code changed lines {total} (limit {LIMIT}) base={base} head={head}")
    if total > LIMIT:
        raise SystemExit(f"PR changes {total} code lines; limit is {LIMIT}")


if __name__ == "__main__":
    main()
