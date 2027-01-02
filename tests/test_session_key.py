"""Guard the repo against a tracked session key file.

Prove Streamlit cookie signing on a real `streamlit run` of repository app.py.
"""

from __future__ import annotations

import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from tests.blocked_secret_names import is_blocked_filename

REPO = Path(__file__).resolve().parents[1]
NEEDLE = ".sesskey"
APP_FILE = REPO / "app.py"

PROBE_SITECUSTOMIZE = """\
import builtins
import hashlib
import json
import os
import sys
from pathlib import Path

_real_import = builtins.__import__
_patched = False


def _sha(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _dump() -> None:
    from streamlit.web.server.server_util import get_cookie_secret

    env_cookie = os.environ.get("STREAMLIT_SERVER_COOKIE_SECRET", "")
    Path(os.environ["PROBE_HASH_FILE"]).write_text(
        json.dumps(
            {
                "used": _sha(get_cookie_secret()),
                "env_cookie": _sha(env_cookie) if env_cookie else "",
                "has_env_cookie": bool(env_cookie),
            }
        )
    )


def _maybe_patch() -> None:
    global _patched
    if _patched:
        return
    sr = sys.modules.get("streamlit.runtime.scriptrunner.script_runner")
    if sr is None or not hasattr(sr, "ScriptRunner"):
        return
    orig = sr.ScriptRunner._run_script

    def wrapped(self, *args, **kwargs):
        try:
            return orig(self, *args, **kwargs)
        finally:
            _dump()

    sr.ScriptRunner._run_script = wrapped
    _patched = True


def __import__(name, globals=None, locals=None, fromlist=(), level=0):
    mod = _real_import(name, globals, locals, fromlist, level)
    _maybe_patch()
    return mod


builtins.__import__ = __import__
"""


def _tracked_files() -> list[str]:
    out = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO)
    return [p.decode() for p in out.split(b"\0") if p]


def _is_doc(rel: str) -> bool:
    path = Path(rel)
    if path.suffix.lower() == ".md":
        return True
    return path.parts[:1] == ("docs",)


def _may_name_sesskey(rel: str) -> bool:
    if _is_doc(rel):
        return True
    if rel == ".gitignore":
        return True
    if rel.startswith("tests/") or rel.startswith(".github/"):
        return True
    return False


def test_no_tracked_sesskey_file():
    hits = [rel for rel in _tracked_files() if is_blocked_filename(Path(rel).name)]
    assert hits == []


def test_tracked_non_docs_do_not_name_sesskey():
    hits = []
    for rel in _tracked_files():
        if _may_name_sesskey(rel):
            continue
        if Path(rel).name == NEEDLE:
            hits.append(rel)
            continue
        try:
            text = (REPO / rel).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if NEEDLE in text:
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


def test_gitignore_allows_env_example():
    result = subprocess.run(
        ["git", "check-ignore", "-q", "--", ".env.example"],
        cwd=REPO,
        check=False,
    )
    assert result.returncode == 1


def _sha(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _assert_app_does_not_set_cookie_secret() -> None:
    text = APP_FILE.read_text(encoding="utf-8")
    assert "STREAMLIT_SERVER_COOKIE_SECRET" not in text
    assert "resolve_session_key" not in text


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


def _run_real_app(
    tmp_path: Path,
    extra_env: dict[str, str],
    secrets_toml: str | None,
) -> dict:
    (tmp_path / "sitecustomize.py").write_text(PROBE_SITECUSTOMIZE)
    hash_file = tmp_path / "used.json"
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
    env["PYTHONPATH"] = str(tmp_path) + os.pathsep + env.get("PYTHONPATH", "")
    env["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(APP_FILE),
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
    ]
    if secrets_toml is not None:
        cmd.extend(["--secrets.files", str(tmp_path / ".streamlit" / "secrets.toml")])
    proc = subprocess.Popen(
        cmd,
        cwd=str(REPO),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        _wait_url(f"http://127.0.0.1:{port}/_stcore/health")
        hash_file.unlink(missing_ok=True)
        body = _wait_url(f"http://127.0.0.1:{port}/_stcore/script-health-check")
        assert body.strip() == "ok"
        return json.loads(hash_file.read_text())
    except Exception:
        err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        raise AssertionError(err[-4000:]) from None
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_streamlit_uses_env_cookie_secret(tmp_path):
    configured = "test-env-cookie-secret-not-for-prod"
    trap = "test-session-key-must-not-sign"
    probe = _run_real_app(
        tmp_path,
        {
            "STREAMLIT_SERVER_COOKIE_SECRET": configured,
            "SESSION_KEY": trap,
        },
        "cookie_secret = \"test-top-level-must-not-sign\"\n",
    )
    assert probe["used"] == _sha(configured)
    assert probe["used"] != _sha(trap)
    assert probe["used"] != _sha("test-top-level-must-not-sign")
    assert probe["env_cookie"] == _sha(configured)
    _assert_app_does_not_set_cookie_secret()


def test_streamlit_uses_auth_cookie_secret(tmp_path):
    configured = "test-auth-cookie-secret-not-for-prod"
    trap = "test-session-key-must-not-sign"
    top = "test-top-level-must-not-sign"
    probe = _run_real_app(
        tmp_path,
        {"SESSION_KEY": trap},
        f"cookie_secret = \"{top}\"\n"
        "[auth]\n"
        f'cookie_secret = "{configured}"\n'
        'redirect_uri = "http://127.0.0.1/oauth2callback"\n',
    )
    assert probe["used"] == _sha(configured)
    assert probe["used"] != _sha(trap)
    assert probe["used"] != _sha(top)
    assert probe["has_env_cookie"] is False
    _assert_app_does_not_set_cookie_secret()
