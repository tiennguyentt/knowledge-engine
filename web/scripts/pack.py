#!/usr/bin/env python3
"""Pack only the files the Streamlit app needs for stlite."""

from __future__ import annotations

import fnmatch
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = Path(__file__).resolve().parents[1] / "public"
ZIP_PATH = PUBLIC / "ke-app.zip"
INCLUDE = (
    "app.py",
    "theme.py",
    "intro.py",
    "engine",
    "data",
    "assets",
    "config/models.json",
    "config/eval_split.json",
    "config/vague_words.json",
    ".streamlit/config.toml",
)
SKIP_DIR_NAMES = {"__pycache__", ".git", ".venv", "node_modules", ".pytest_cache"}
SECRET_NAMES = {"secrets.toml"}
SECRET_SUFFIXES = {".key", ".pem", ".pyc"}
SECRET_PATTERNS = (".env*",)


def is_secret(path: Path) -> bool:
    name = path.name
    if name in SECRET_NAMES or path.suffix in SECRET_SUFFIXES or name[1:] == "sesskey":
        return True
    return any(fnmatch.fnmatch(name, pattern) for pattern in SECRET_PATTERNS)


def included(rel: Path) -> bool:
    text = rel.as_posix()
    return any(text == item or text.startswith(item.rstrip("/") + "/") for item in INCLUDE)


def main() -> None:
    PUBLIC.mkdir(parents=True, exist_ok=True)
    web = Path(__file__).resolve().parents[1]
    for src, dest in (("index.txt", "index.html"), ("404.txt", "404.html"), ("headers.txt", "_headers")):
        (PUBLIC / dest).write_text((web / src).read_text(encoding="utf-8"), encoding="utf-8")
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for item in INCLUDE:
            path = ROOT / item
            files = [path] if path.is_file() else list(path.rglob("*")) if path.is_dir() else []
            for file_path in files:
                if not file_path.is_file():
                    continue
                rel = file_path.relative_to(ROOT)
                if is_secret(file_path) or any(part in SKIP_DIR_NAMES for part in rel.parts):
                    continue
                if included(rel):
                    zf.write(file_path, rel.as_posix())
    print(f"wrote {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
