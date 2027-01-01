"""Guard: do not track a session key file, and do not read one from the tree."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
APP_SUFFIXES = {".py", ".toml", ".yaml", ".yml", ".sh"}

# Path literals and open/read calls that load a committed session key file.
_READ_KEY_FILE = re.compile(
    r"""(?:open|Path|read_text|read_bytes)\s*\(\s*['"][^'"]*\.sesskey['"]"""
    r"""|Path\(\s*['"]\.sesskey['"]\s*\)"""
    r"""|['"]\.sesskey['"]"""
)


def _tracked_files() -> list[str]:
    out = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO)
    return [p.decode() for p in out.split(b"\0") if p]


def test_no_tracked_sesskey_file():
    hits = [p for p in _tracked_files() if Path(p).name == ".sesskey"]
    assert hits == []


def test_app_code_does_not_read_committed_key_file():
    hits: list[str] = []
    for rel in _tracked_files():
        if rel.startswith("tests/"):
            continue
        if Path(rel).suffix not in APP_SUFFIXES:
            continue
        text = (REPO / rel).read_text(encoding="utf-8")
        if _READ_KEY_FILE.search(text):
            hits.append(rel)
    assert hits == []
