"""Guard the repo against a tracked session key file.

Prove Streamlit cookie signing on a real `streamlit run` of repository app.py.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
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


SERVER_DEADLINE_SEC = 20.0
REQUEST_TIMEOUT_SEC = 8.0
_BOUND = re.compile(r"Uvicorn server started on 127\.0\.0\.1:(\d+)")


def _remaining(deadline: float) -> float:
    left = deadline - time.time()
    if left <= 0:
        raise TimeoutError("server test deadline")
    return left


def _wait_bound_port(
    proc: subprocess.Popen,
    log_path: Path,
    deadline: float,
) -> int:
    last = "empty-log"
    while True:
        code = proc.poll()
        text = log_path.read_text(encoding="utf-8", errors="replace")
        if code is not None:
            raise AssertionError(
                f"server exited {code} before bind: {text[-200:] or last}"
            )
        match = _BOUND.search(text)
        if match:
            return int(match.group(1))
        if text:
            last = text[-200:]
        left = _remaining(deadline)
        time.sleep(min(0.05, left))


def _wait_url(url: str, deadline: float) -> str:
    last = ""
    while True:
        left = _remaining(deadline)
        try:
            with urllib.request.urlopen(
                url, timeout=min(REQUEST_TIMEOUT_SEC, left)
            ) as resp:
                return resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            raise AssertionError(f"{url} HTTP {exc.code}: {body.strip()}") from None
        except Exception as exc:
            last = type(exc).__name__
            left = deadline - time.time()
            if left <= 0:
                raise TimeoutError(f"server test deadline: {url} not up: {last}") from None
            time.sleep(min(0.2, left))


def _stop_server(proc: subprocess.Popen, deadline: float) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    left = deadline - time.time()
    if left > 0:
        try:
            proc.wait(timeout=left)
            return
        except subprocess.TimeoutExpired:
            pass
    proc.kill()
    left = deadline - time.time()
    proc.wait(timeout=max(left, 0.1))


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
        "0",
        "--server.headless",
        "true",
        "--server.address",
        "127.0.0.1",
        "--server.scriptHealthCheckEnabled",
        "true",
        "--browser.gatherUsageStats",
        "false",
        "--logger.level",
        "info",
    ]
    if secrets_toml is not None:
        cmd.extend(["--secrets.files", str(tmp_path / ".streamlit" / "secrets.toml")])
    deadline = time.time() + SERVER_DEADLINE_SEC
    log_path = tmp_path / "server.err"
    log_file = log_path.open("wb")
    proc: subprocess.Popen | None = None
    failure: Exception | None = None
    result: dict | None = None
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(REPO),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=log_file,
        )
        port = _wait_bound_port(proc, log_path, deadline)
        _wait_url(f"http://127.0.0.1:{port}/_stcore/health", deadline)
        hash_file.unlink(missing_ok=True)
        body = _wait_url(
            f"http://127.0.0.1:{port}/_stcore/script-health-check",
            deadline,
        )
        assert body.strip() == "ok"
        result = json.loads(hash_file.read_text())
    except Exception as exc:
        failure = exc
    finally:
        if proc is not None:
            _stop_server(proc, deadline)
        log_file.close()
    if failure is not None:
        err = log_path.read_text(encoding="utf-8", errors="replace")[-4000:]
        raise AssertionError(f"{type(failure).__name__}: {failure}\n{err}") from failure
    assert result is not None
    return result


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


def test_streamlit_ignores_session_key_and_top_level_cookie_secret(tmp_path):
    trap_session = "test-session-key-must-not-sign"
    trap_top = "test-top-level-must-not-sign"
    probe = _run_real_app(
        tmp_path,
        {"SESSION_KEY": trap_session},
        f'cookie_secret = "{trap_top}"\n',
    )
    assert probe["used"] != _sha(trap_session)
    assert probe["used"] != _sha(trap_top)
    assert probe["has_env_cookie"] is False
    _assert_app_does_not_set_cookie_secret()
