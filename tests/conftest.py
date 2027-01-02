from pathlib import Path

from streamlit.testing.v1 import AppTest

_REPO_APP = Path(__file__).resolve().parents[1] / "app.py"
_orig = AppTest.from_file.__func__


@classmethod
def _from_file(cls, script_path, *, default_timeout=3):
    if str(script_path) == "app.py":
        script_path = _REPO_APP
    return _orig(cls, script_path, default_timeout=default_timeout)


AppTest.from_file = _from_file
