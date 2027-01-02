"""Review panel built from the recorded review sample."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_PATH = ROOT / "data" / "evals" / "review-sample.json"

SEATS = (
    ("Claude", ("claude",)),
    ("Grok", ("grok",)),
    ("Codex", ("codex", "openai")),
    ("Gemini", ("gemini",)),
    ("GLM", ("glm",)),
    ("DeepSeek", ("deepseek",)),
)

GREY_LABEL = "Available with your key"


def _family_matches(seat_family: str, prefixes: tuple[str, ...]) -> bool:
    family = (seat_family or "").lower()
    return any(family.startswith(prefix) or prefix in family for prefix in prefixes)


def panel_from_file(path: Path | None = None) -> dict:
    raw = json.loads((path or SAMPLE_PATH).read_text(encoding="utf-8"))
    findings = list(raw.get("findings") or [])
    seats = []
    for name, prefixes in SEATS:
        ran = [
            seat
            for seat in raw.get("seats") or []
            if seat.get("status") == "ran" and _family_matches(str(seat.get("family") or ""), prefixes)
        ]
        model_ids = [seat["model_id"] for seat in ran]
        if ran:
            seat_findings = [
                finding
                for finding in findings
                if any(model_id in (finding.get("seat") or []) for model_id in model_ids)
            ]
            seats.append({
                "name": name,
                "active": True,
                "label": ", ".join(model_ids),
                "model_ids": model_ids,
                "findings": seat_findings,
                "finding_count": len(seat_findings),
            })
        else:
            seats.append({
                "name": name,
                "active": False,
                "label": GREY_LABEL,
                "model_ids": [],
                "findings": [],
                "finding_count": 0,
            })
    funnel = raw["funnel"]
    recall = raw["recall"]
    return {
        "seats": seats,
        "funnel": {
            "raised": funnel["raised"]["count"],
            "proved": funnel["proved_by_a_rerun"]["count"],
            "merged": funnel["merged_as_duplicates"]["count"],
            "dropped": funnel["dropped"]["count"],
        },
        "recall": {
            "found": recall["found_count"],
            "planted": recall["planted_total"],
        },
    }
