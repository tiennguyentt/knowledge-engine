"""The Worker zip is the v2 app without secret files."""

from __future__ import annotations

import importlib.util
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_SPEC = importlib.util.spec_from_file_location(
    "ke_web_pack", ROOT / "web" / "scripts" / "pack.py"
)
assert _SPEC is not None and _SPEC.loader is not None
pack = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(pack)

PLANTED = (
    ("config/test.key", "not-a-real-key"),
    (".streamlit/.env", "SECRET=1"),
    (".streamlit/.env.local", "SECRET=1"),
    ("engine/.env", "SECRET=1"),
    ("engine/.sesskey", "not-a-session"),
    ("data/secrets.toml", "[secrets]\nkey='x'\n"),
    ("static/demo.pem", "-----BEGIN PRIVATE KEY-----\n"),
)


def test_pack_excludes_planted_secret_files(tmp_path, monkeypatch):
    public = tmp_path / "public"
    zip_path = public / "ke-app.zip"
    planted = []
    for rel, body in PLANTED:
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        planted.append(path)
    monkeypatch.setattr(pack, "PUBLIC", public)
    monkeypatch.setattr(pack, "ZIP_PATH", zip_path)
    try:
        pack.main()
        names = set(zipfile.ZipFile(zip_path).namelist())
        for rel, _body in PLANTED:
            assert rel not in names
            assert Path(rel).name not in {Path(item).name for item in names if pack.is_secret(Path(item))}
        assert not any(pack.is_secret(Path(name)) for name in names)
        assert "app.py" in names
        assert "intro.py" in names
        assert "theme.py" in names
        assert "config/models.json" in names
        assert ".streamlit/config.toml" in names
        assert any(name.startswith("engine/") for name in names)
    finally:
        for path in planted:
            path.unlink(missing_ok=True)


def test_worker_unknown_paths_use_a_404_page():
    config = (ROOT / "web" / "wrangler.jsonc").read_text(encoding="utf-8")
    assert '"not_found_handling": "404-page"' in config
    assert '"single-page-application"' not in config
    assert "Not found" in (ROOT / "web" / "public" / "404.html").read_text(encoding="utf-8")
