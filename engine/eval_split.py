"""Frozen eval split. The live proof reads this file and does not edit it."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPLIT_PATH = ROOT / "config" / "eval_split.json"

INFORMATION_LABEL = "Information only. Includes drafts with planted defects. Does not gate."


def load_eval_split(path: Path | None = None) -> dict:
    data = json.loads((path or SPLIT_PATH).read_text(encoding="utf-8"))
    required = (
        "frozen_on",
        "quality_gates",
        "quality_cases",
        "detection_cases",
        "other_gates",
        "other_cases",
        "information_cases",
        "information_label",
        "detection_bar",
    )
    missing = [key for key in required if key not in data]
    if missing:
        raise ValueError("config/eval_split.json is missing " + ", ".join(missing))
    if data["information_label"] != INFORMATION_LABEL:
        raise ValueError("config/eval_split.json information label was changed")
    overlap = set(data["quality_cases"]) & set(data["detection_cases"])
    if overlap:
        raise ValueError("quality cases overlap detection cases: " + ", ".join(sorted(overlap)))
    return data


def defect_key(kind: str, ident: str) -> str:
    return f"{kind}:{ident}"


def judge_detection(defects: list[dict], flagged_ids: set[str], false_ready: float | None) -> dict:
    """A detection result passes only when every planted defect is flagged and false ready is 0."""
    if false_ready is None:
        raise ValueError("false_ready is required")
    missed = [item["key"] for item in defects if item["key"] not in flagged_ids]
    ready = float(false_ready)
    return {
        "passed": not missed and ready == 0.0,
        "missed": missed,
        "missed_count": len(missed),
        "planted": len(defects),
        "flagged": len(defects) - len(missed),
        "false_ready": ready,
        "bar": 0.0,
    }
