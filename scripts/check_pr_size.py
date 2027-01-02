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


def has_commit(sha: str) -> bool:
    probe = subprocess.run(
        ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
        cwd=ROOT,
        capture_output=True,
    )
    return probe.returncode == 0


def ensure_commit(sha: str) -> None:
    if has_commit(sha):
        return
    fetch = subprocess.run(
        ["git", "fetch", "--no-tags", "--depth=50", "origin", sha],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if fetch.returncode != 0 or not has_commit(sha):
        raise SystemExit(
            f"size check cannot see base {sha}; checkout fetch-depth: 0 so the merge-base exists"
        )


def changed_numstat(base: str, head: str) -> list[tuple[int, int, str]]:
    ensure_commit(base)
    try:
        out = subprocess.check_output(
            ["git", "diff", "--numstat", f"{base}...{head}"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.STDOUT,
        )
    except subprocess.CalledProcessError as exc:
        raise SystemExit(
            f"size check cannot see base {base}; checkout fetch-depth: 0 so the merge-base exists"
        ) from exc
    rows = []
    for line in out.splitlines():
        added, deleted, path = line.split("\t", 2)
        if added == "-" or deleted == "-":
            continue
        rows.append((int(added), int(deleted), path))
    return rows


def file_changes(base: str, head: str) -> list[tuple[int, str]]:
    rows = []
    for added, deleted, path in changed_numstat(base, head):
        if is_exempt_fixture(path):
            continue
        rows.append((added + deleted, path))
    return rows


def limited_total(changes: list[tuple[int, str]]) -> tuple[int, str | None]:
    oversized = [(n, path) for n, path in changes if n > LIMIT]
    if len(oversized) > 1:
        names = ", ".join(path for _, path in oversized)
        raise ValueError(f"more than one oversized module: {names}")
    skip = oversized[0][1] if oversized else None
    total = sum(n for n, path in changes if path != skip)
    return total, skip


def code_changed_lines(base: str, head: str) -> int:
    total, _skip = limited_total(file_changes(base, head))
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
    changes = file_changes(base, head)
    try:
        total, oversized = limited_total(changes)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    extra = f" oversized={oversized}" if oversized else ""
    print(f"code changed lines {total} (limit {LIMIT}) base={base} head={head}{extra}")
    if total > LIMIT:
        raise SystemExit(f"PR changes {total} code lines; limit is {LIMIT}")


if __name__ == "__main__":
    main()
