"""Load a held-out eval set from a path outside the repository.

The default path is empty. Builders do not ship held-out cases in the repo.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from engine.contract import HELD_OUT_DEFAULT, parse_answer_key

ROOT = Path(__file__).resolve().parent.parent


class HeldOutPathError(ValueError):
    pass


def held_out_path(explicit: str | None = None) -> str:
    if explicit is not None:
        return explicit
    return os.environ.get("KE_HELD_OUT_DIR", HELD_OUT_DEFAULT) or ""


def _inside_repo(path: Path) -> bool:
    resolved = path.resolve()
    root = ROOT.resolve()
    return resolved == root or root in resolved.parents


def load_held_out(path: str | None = None) -> dict:
    chosen = held_out_path(path)
    if not chosen:
        return {"configured": False, "path": "", "cases": [], "keys": []}
    folder = Path(chosen)
    if _inside_repo(folder):
        raise HeldOutPathError("The held-out set must live outside the repository.")
    if not folder.exists():
        return {"configured": True, "path": str(folder), "cases": [], "keys": [], "missing": True}
    index_path = folder / "index.json"
    if not index_path.exists():
        return {"configured": True, "path": str(folder), "cases": [], "keys": [], "missing": True}
    index = json.loads(index_path.read_text(encoding="utf-8"))
    keys = []
    cases_dir = (folder / "cases").resolve()
    for case_id in index.get("cases") or []:
        if Path(str(case_id)).name != str(case_id):
            raise HeldOutPathError("held-out case id leaves the cases directory")
        case_path = (cases_dir / f"{case_id}.json").resolve()
        if case_path.parent != cases_dir:
            raise HeldOutPathError("held-out case path leaves the cases directory")
        raw = json.loads(case_path.read_text(encoding="utf-8"))
        keys.append(parse_answer_key(raw))
    return {
        "configured": True,
        "path": str(folder),
        "cases": list(index.get("cases") or []),
        "keys": keys,
        "missing": False,
    }
