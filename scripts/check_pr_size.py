#!/usr/bin/env python3
"""Fail when a PR changes more than 400 lines of code against its base."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT = 400
CODE_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".mjs", ".cjs", ".sh", ".sql"}
FIXTURE_SUFFIXES = {".json", ".md", ".txt", ".yaml", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
EXEMPT_FILE = ROOT / "config" / "size-exempt-prefixes.txt"
ALLOW_FILE = ROOT / "config" / "size-legacy-allowlist.txt"


def exempt_prefixes() -> tuple[str, ...]:
    lines = EXEMPT_FILE.read_text(encoding="utf-8").splitlines()
    return tuple(line.strip() for line in lines if line.strip() and not line.startswith("#"))


def is_code(path: str) -> bool:
    return Path(path).suffix.lower() in CODE_SUFFIXES


def is_exempt_fixture(path: str) -> bool:
    if is_code(path) or Path(path).suffix.lower() not in FIXTURE_SUFFIXES:
        return False
    return any(path == p.rstrip("/") or path.startswith(p) for p in exempt_prefixes())


def legacy_allowlist() -> dict[str, str]:
    allowed: dict[str, str] = {}
    if not ALLOW_FILE.is_file():
        return allowed
    for line in ALLOW_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        path, tab, reason = line.partition("\t")
        if tab and path and reason.strip():
            allowed[path] = reason.strip()
    return allowed


def counted_changes(
    changes: list[tuple[int, str]], allowed: dict[str, str] | set[str] | None = None
) -> list[tuple[int, str]]:
    skip = allowed if allowed is not None else legacy_allowlist()
    return [(n, path) for n, path in changes if path not in skip]


def limited_total(changes: list[tuple[int, str]]) -> int:
    return sum(n for n, _ in counted_changes(changes))


def ensure_commit(sha: str) -> None:
    probe = subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"], cwd=ROOT, capture_output=True)
    if probe.returncode == 0:
        return
    subprocess.run(["git", "fetch", "--no-tags", "--depth=50", "origin", sha], cwd=ROOT, capture_output=True)
    probe = subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"], cwd=ROOT, capture_output=True)
    if probe.returncode != 0:
        raise SystemExit(f"size check cannot see base {sha}; checkout fetch-depth: 0 so the merge-base exists")


def changed_numstat(base: str, head: str) -> list[tuple[int, int, str]]:
    ensure_commit(base)
    try:
        out = subprocess.check_output(
            ["git", "diff", "--numstat", f"{base}...{head}"], cwd=ROOT, text=True, stderr=subprocess.STDOUT
        )
    except subprocess.CalledProcessError as exc:
        raise SystemExit(
            f"size check cannot see base {base}; checkout fetch-depth: 0 so the merge-base exists"
        ) from exc
    rows = []
    for line in out.splitlines():
        added, deleted, path = line.split("\t", 2)
        if added != "-" and deleted != "-":
            rows.append((int(added), int(deleted), path))
    return rows


def file_changes(base: str, head: str) -> list[tuple[int, str]]:
    rows = [(a + d, path) for a, d, path in changed_numstat(base, head) if not is_exempt_fixture(path)]
    return counted_changes(rows)


def main() -> None:
    base = os.environ.get("PR_SIZE_BASE") or os.environ.get("GITHUB_BASE_SHA")
    head = os.environ.get("PR_SIZE_HEAD") or "HEAD"
    if not base:
        try:
            base = subprocess.check_output(["git", "rev-parse", "HEAD^"], cwd=ROOT, text=True).strip()
        except subprocess.CalledProcessError:
            print("no base sha; skip size check on a single commit", file=sys.stderr)
            return
    total = limited_total(file_changes(base, head))
    print(f"code changed lines {total} (limit {LIMIT}) base={base} head={head}")
    if total > LIMIT:
        raise SystemExit(f"PR changes {total} code lines; limit is {LIMIT}")


if __name__ == "__main__":
    main()
