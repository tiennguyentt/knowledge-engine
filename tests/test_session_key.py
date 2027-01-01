"""Guard: do not track a session key file, and do not read one from the tree."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from engine.session_key import resolve_session_key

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


def test_gitignore_covers_sesskey():
    result = subprocess.run(
        ["git", "check-ignore", "--", ".sesskey"],
        cwd=REPO,
        check=False,
    )
    assert result.returncode == 0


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


def test_env_key_wins_over_secrets():
    key = resolve_session_key(
        {"SESSION_KEY": "from-env"},
        {"cookie_secret": "from-secrets"},
    )
    assert key == "from-env"


def test_secrets_used_when_env_empty():
    key = resolve_session_key({}, {"cookie_secret": "from-secrets"})
    assert key == "from-secrets"


def test_nested_auth_cookie_secret():
    key = resolve_session_key({}, {"auth": {"cookie_secret": "from-auth"}})
    assert key == "from-auth"


def test_blank_env_falls_through_to_secrets():
    key = resolve_session_key({"SESSION_KEY": "  "}, {"cookie_secret": "from-secrets"})
    assert key == "from-secrets"


def test_generates_in_memory_and_does_not_write_a_key_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    key = resolve_session_key({}, None)
    assert len(key) >= 32
    assert not (tmp_path / ".sesskey").exists()
    assert list(tmp_path.rglob(".sesskey")) == []
