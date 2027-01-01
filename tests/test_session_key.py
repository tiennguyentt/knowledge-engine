"""Guard the repo against a tracked session key file.

Prove Streamlit cookie signing on a real `streamlit run` server.
"""

from __future__ import annotations

import hashlib
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

PROBE = """\
import hashlib
import os
from pathlib import Path

import streamlit as st
from streamlit.web.server.server_util import get_cookie_secret

Path(os.environ["PROBE_HASH_FILE"]).write_text(
    hashlib.sha256(get_cookie_secret().encode()).hexdigest()
)
st.write("ok")
"""

REPO = Path(__file__).resolve().parents[1]


def _tracked_files() -> list[str]:
    out = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO)
    return [p.decode() for p in out.split(b"\0") if p]


def test_no_tracked_sesskey_file():
    hits = []
    for rel in _tracked_files():
        name = Path(rel).name
        if name == ".sesskey" or name == "secrets.toml" or name == ".env":
            hits.append(rel)
        elif name.startswith(".env.") or name.endswith(".key"):
            hits.append(rel)
    assert hits == []


def test_gitignore_covers_secret_files():
    paths = (
        ".sesskey",
        "foo.key",
        "foo.pem",
        ".env.local",
        "nested/.streamlit/secrets.toml",
    )
    for path in paths:
        result = subprocess.run(
            ["git", "check-ignore", "-q", "--", path],
            cwd=REPO,
            check=False,
        )
        assert result.returncode == 0, path


def _sha(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_url(url: str, timeout: float = 45) -> str:
    deadline = time.time() + timeout
    last = ""
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                return resp.read().decode("utf-8", "replace")
        except Exception as exc:
            last = type(exc).__name__
            time.sleep(0.2)
    raise TimeoutError(f"{url} not up: {last}")


def _used_secret_hash(
    tmp_path: Path,
    extra_env: dict[str, str],
    secrets_toml: str | None,
) -> str:
    (tmp_path / "app.py").write_text(PROBE)
    hash_file = tmp_path / "used.hash"
    if secrets_toml is not None:
        st_dir = tmp_path / ".streamlit"
        st_dir.mkdir()
        (st_dir / "secrets.toml").write_text(secrets_toml)
    port = _free_port()
    env = os.environ.copy()
    for key in ("STREAMLIT_SERVER_COOKIE_SECRET", "SESSION_KEY", "COOKIE_SECRET"):
        env.pop(key, None)
    env.update(extra_env)
    env["PROBE_HASH_FILE"] = str(hash_file)
    env["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(tmp_path / "app.py"),
            "--server.port",
            str(port),
            "--server.headless",
            "true",
            "--server.address",
            "127.0.0.1",
            "--server.scriptHealthCheckEnabled",
            "true",
            "--browser.gatherUsageStats",
            "false",
        ],
        cwd=str(tmp_path),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_url(f"http://127.0.0.1:{port}/_stcore/health")
        hash_file.unlink(missing_ok=True)
        body = _wait_url(f"http://127.0.0.1:{port}/_stcore/script-health-check")
        assert body.strip() == "ok"
        return hash_file.read_text().strip()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_streamlit_uses_env_cookie_secret(tmp_path):
    configured = "test-env-cookie-secret-not-for-prod"
    used = _used_secret_hash(
        tmp_path,
        {"STREAMLIT_SERVER_COOKIE_SECRET": configured},
        None,
    )
    assert used == _sha(configured)


def test_streamlit_uses_auth_cookie_secret(tmp_path):
    configured = "test-auth-cookie-secret-not-for-prod"
    used = _used_secret_hash(
        tmp_path,
        {},
        "[auth]\n"
        f'cookie_secret = "{configured}"\n'
        'redirect_uri = "http://127.0.0.1/oauth2callback"\n',
    )
    assert used == _sha(configured)
