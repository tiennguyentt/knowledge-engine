"""GitHub export: one Markdown file per artifact, plus manifest.json."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path

from engine.docs import GENERATED, load_recorded_docs, sample_id_for
from engine.eval_runner import score_set
from engine.eval_split import INFORMATION_LABEL
from engine.models import CONFIG_PATH, load_models
from engine.pipeline import signoff_allowed
from engine.slice1 import claims_by_id, load_sources, plan_markdown, quote_in_source, spec_markdown, tasks_markdown
from engine.trust import judge_calibration


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _draft_or_approved(approval: dict | None) -> str:
    return "Approved" if approval else "Draft"


def prototype_note(spec: dict, docs: dict[str, str] | None, run: dict) -> str:
    prd = (docs or {}).get("prd") or ""
    flows = []
    for line in prd.splitlines():
        if line.startswith("### ") or line.startswith("## "):
            flows.append(line.lstrip("# ").strip())
    requirements = spec.get("requirements") or []
    edges = [item.get("id") + " " + (item.get("title") or "") for item in requirements[:8]]
    sources = []
    meta = run.get("meta") or {}
    if meta.get("label"):
        sources.append(str(meta["label"]))
    lines = [
        "# Prototype brief",
        "",
        "Status: Draft",
        "",
        "Demo only, not production",
        "",
        "This note is for a product manager who builds a demo prototype for the team and the boss. It does not cover production code.",
        "",
        "## Key PRD flows",
        "",
    ]
    lines.extend(f"- {item}" for item in (flows[:12] or ["Open the recorded sample and review the spec."]))
    lines.extend(["", "## Main edge cases", ""])
    lines.extend(f"- {item}" for item in (edges or ["A blocked spec stays unapproved."]))
    lines.extend([
        "",
        "## Screens",
        "",
        "- Home",
        "- Restate",
        "- Spec review",
        "- Review panel",
        "- Chat",
        "- Evals",
        "- Export",
        "",
        "## Sample data",
        "",
    ])
    lines.extend(f"- {item}" for item in (sources or ["Recorded sample"]))
    lines.extend(["", "Demo only, not production", ""])
    return "\n".join(lines)


def github_bundle(
    spec: dict,
    run: dict,
    plan: list[dict],
    tasks: list[dict],
    spec_approval: dict | None,
    plan_approval: dict | None,
    task_approval: dict | None,
    docs: dict[str, str] | None = None,
    review_mode: str = "each-doc",
    comments: list[dict] | None = None,
    export_ok: bool | None = None,
    chat: list[dict] | None = None,
    restate: str | None = None,
    deferred: dict | None = None,
    answers: dict | None = None,
) -> bytes:
    version_id = (spec_approval or {}).get("version_id") or "DRAFT"
    approved = bool(spec_approval and plan_approval and task_approval)
    if export_ok is False:
        approved = False
    files: list[tuple[str, str, str]] = [
        ("spec.md", "spec", spec_markdown(spec, run, spec_approval if approved else None)),
        ("plan.md", "plan", plan_markdown(plan or [], plan_approval if approved else None)),
    ]
    for task in tasks or []:
        body = tasks_markdown([task], task_approval if approved else None)
        files.append((f"tasks/{task['id']}.md", "task", body))
    for name in ("prd", "sad", "hld", "lld", "tasks"):
        if docs and docs.get(name):
            files.append((f"{name}.md" if name != "tasks" else "tasks.md", name, docs[name]))

    manifest = {
        "version_id": version_id,
        "approval_state": "Approved" if approved else "Draft",
        "review_mode": review_mode,
        "files": [],
    }

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path, kind, content in files:
            if manifest["approval_state"] == "Draft" and "Status: Draft" not in content:
                content = content.replace("Status: Approved", "Status: Draft", 1)
            zf.writestr(path, content)
            manifest["files"].append({
                "path": path,
                "artifact_type": kind,
                "sha256": _sha256(content),
                "approval_state": manifest["approval_state"] if kind in {"prd", "sad", "hld", "lld", "tasks", "spec", "plan", "task"} else "Draft",
            })
        comment_text = json.dumps(comments or [], indent=2) + "\n"
        zf.writestr("comments.json", comment_text)
        manifest["files"].append({
            "path": "comments.json",
            "artifact_type": "comments",
            "sha256": _sha256(comment_text),
            "approval_state": manifest["approval_state"],
        })
        chat_payload = {"status": "Status: Draft", "turns": chat or []}
        chat_text = json.dumps(chat_payload, indent=2) + "\n"
        zf.writestr("chat.json", chat_text)
        manifest["files"].append({
            "path": "chat.json",
            "artifact_type": "chat",
            "sha256": _sha256(chat_text),
            "approval_state": manifest["approval_state"],
        })
        restate_text = restate or ""
        zf.writestr("restate.md", restate_text)
        manifest["files"].append({
            "path": "restate.md",
            "artifact_type": "restate",
            "sha256": _sha256(restate_text),
            "approval_state": manifest["approval_state"],
        })
        deferred_text = json.dumps(deferred or {}, indent=2) + "\n"
        zf.writestr("deferred.json", deferred_text)
        manifest["files"].append({
            "path": "deferred.json",
            "artifact_type": "deferred",
            "sha256": _sha256(deferred_text),
            "approval_state": manifest["approval_state"],
        })
        answers_text = json.dumps(answers or {}, indent=2) + "\n"
        zf.writestr("answers.json", answers_text)
        manifest["files"].append({
            "path": "answers.json",
            "artifact_type": "answers",
            "sha256": _sha256(answers_text),
            "approval_state": manifest["approval_state"],
        })
        note = prototype_note(spec, docs, run)
        zf.writestr("PROTOTYPE.md", note)
        manifest["files"].append({
            "path": "PROTOTYPE.md",
            "artifact_type": "prototype",
            "sha256": _sha256(note),
            "approval_state": manifest["approval_state"],
        })
        zf.writestr("manifest.json", json.dumps(manifest, indent=2) + "\n")
    return buffer.getvalue()


def render_export(st_mod, run: dict) -> None:
    if not signoff_allowed(run):
        st_mod.warning("Export GitHub bundle is blocked until approval.")
        return
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    sample = sample_id_for(run)
    docs = load_recorded_docs(sample)
    restate_path = GENERATED / sample / "restate.md"
    restate = restate_path.read_text(encoding="utf-8") if restate_path.is_file() else ""
    if not restate.strip():
        st_mod.warning("Export GitHub bundle is blocked until the restate card is written.")
        return
    payload = github_bundle(
        spec,
        run,
        [],
        [],
        run.get("signoff") or {"version_id": "SPEC-RECORDED"},
        run.get("plan_approval") or {"version_id": "PLAN-RECORDED"},
        run.get("task_approval") or {"version_id": "TASK-RECORDED"},
        docs=docs,
        restate=restate,
        deferred=run.get("deferred") or {"recorded": "none"},
        answers=run.get("answers") or {"recorded": "none"},
        export_ok=True,
    )
    st_mod.download_button("Export GitHub bundle", data=payload, file_name="ke-export.zip")


GATES = (
    ("citation_support_precision", "Citation support precision", 0.95, "min"),
    ("source_claim_coverage", "Source claim coverage", 0.90, "min"),
    ("planted_conflict_recall", "Planted conflict recall", 0.90, "min"),
    ("missing_fact_handling", "Missing-fact handling", 0.90, "min"),
    ("acceptance_criteria_testability", "Acceptance-criteria testability", 0.95, "min"),
    ("false_ready_rate", "False ready rate", 0.0, "max"),
    ("requirement_criteria_consistency", "Requirement and acceptance criteria consistency", 0.95, "min"),
    ("unconfirmed_assumption_rate", "Unconfirmed assumption rate", 0.0, "max"),
)


def _status(value: float | None, bar: float, kind: str) -> str:
    if value is None:
        return "Not measured"
    if kind == "max":
        return "Meets bar" if value <= bar else "Fail"
    return "Meets bar" if value >= bar else "Fail"


def _gate3_row() -> dict:
    calibration = judge_calibration()
    return {
        "id": "judge_calibration",
        "label": "Judge calibration",
        "value": None,
        "bar": None,
        "status": "Not proven",
        "reason": calibration["label"],
    }


def evals_view(report: dict | None = None) -> dict:
    if report is None:
        try:
            report = score_set(approval="gated")
        except (FileNotFoundError, KeyError, OSError):
            report = {"cases": [], "unapproved_keys": [], "missing_runs": True}
    scored = list(report.get("cases") or [])
    unapproved = list(report.get("unapproved_keys") or [])
    if not scored:
        rows = [
            {
                "id": key,
                "label": label,
                "value": None,
                "bar": bar,
                "status": "Not run",
                "reason": "answer key not approved",
            }
            for key, label, bar, _kind in GATES
        ]
        rows.append(_gate3_row())
        rows.extend(
            {
                "id": key,
                "label": label,
                "value": None,
                "bar": None,
                "status": "Not run",
                "reason": "Live gate. Not run on this recorded demo.",
            }
            for key, label in (
                ("independent_writer_judge", "Independent writer and judge"),
                ("ai_fixes", "AI fixes cannot break the spec"),
                ("live_repeat", "Live runs give the same result"),
            )
        )
        return {
            "decision": "Not run",
            "rows": rows,
            "below_count": 0,
            "missing_count": 0,
            "not_run_count": len(rows),
            "unapproved_keys": unapproved,
            "failing": [],
            "scored_count": 0,
        }

    average = report.get("gate_values") or report.get("development_set_average") or report.get("set") or {}
    rows = []
    for key, label, bar, kind in GATES:
        value = average[key] if key in average else None
        rows.append({
            "id": key,
            "label": label,
            "value": value,
            "bar": bar,
            "status": _status(value, bar, kind),
            "reason": "" if value is not None else "not computed",
        })
    detection = report.get("detection")
    if detection is not None:
        missed = detection.get("missed_count")
        ready = detection.get("false_ready")
        value = 0.0 if detection.get("passed") else 1.0
        reason = ""
        if not detection.get("passed"):
            reason = f"{missed} planted defects were not flagged. False ready is {ready}."
        rows.append({
            "id": "planted_defect_detection",
            "label": "Planted defect detection",
            "value": value,
            "bar": 0.0,
            "status": "Meets bar" if detection.get("passed") else "Fail",
            "reason": reason,
        })
    rows.append(_gate3_row())
    rows.extend(
        {
            "id": key,
            "label": label,
            "value": None,
            "bar": None,
            "status": "Not run",
            "reason": "Live gate. Not run on this recorded demo.",
        }
        for key, label in (
            ("independent_writer_judge", "Independent writer and judge"),
            ("ai_fixes", "AI fixes cannot break the spec"),
            ("live_repeat", "Live runs give the same result"),
        )
    )
    below = [row for row in rows if row["status"] == "Fail"]
    missing = [row for row in rows if row["status"] == "Not measured"]
    decision = "Revise" if below or missing else "Approve"
    gate_case_ids = report.get("gate_case_ids") or {}
    failing = []
    for row in below:
        cases = []
        allowed = set(gate_case_ids.get(row["id"]) or [])
        for case in scored:
            if allowed and case["case_id"] not in allowed:
                continue
            measured = (case.get("dimensions") or {}).get(row["id"])
            if measured is None:
                continue
            kind = "max" if row["id"] in {"false_ready_rate", "unconfirmed_assumption_rate"} else "min"
            if _status(measured, row["bar"], kind) == "Fail":
                cases.append(f"{case['case_id']} {measured:.3f}")
        if row["id"] == "planted_defect_detection":
            cases = list((detection or {}).get("missed") or [])
        failing.append({"label": row["label"], "cases": cases})
    info = report.get("information_only")
    if info is None and report.get("development_set_average"):
        info = {
            "label": INFORMATION_LABEL,
            "average": report.get("development_set_average"),
            "gates": False,
        }
    return {
        "decision": decision,
        "rows": rows,
        "below_count": len(below),
        "missing_count": len(missing),
        "not_run_count": 0,
        "unapproved_keys": unapproved,
        "failing": failing,
        "scored_count": len(scored),
        "gate_values": {
            row["id"]: row["value"]
            for row in rows
            if row["id"] not in {"planted_defect_detection", "judge_calibration"}
        },
        "information_only": info,
    }


def fixture_report(kind: str) -> dict:
    """Scored reports used to show the Revise and Approve verdicts."""
    passing = {
        "citation_support_precision": 0.99,
        "source_claim_coverage": 0.96,
        "planted_conflict_recall": 0.95,
        "missing_fact_handling": 0.94,
        "acceptance_criteria_testability": 0.98,
        "false_ready_rate": 0.0,
        "requirement_criteria_consistency": 0.97,
        "unconfirmed_assumption_rate": 0.0,
    }
    dimensions = dict(passing)
    case_id = "fixture-approve"
    if kind == "revise":
        dimensions["citation_support_precision"] = 0.5
        case_id = "fixture-revise"
    elif kind != "approve":
        raise ValueError(kind)
    return {
        "cases": [{"case_id": case_id, "dimensions": dimensions}],
        "development_set_average": dimensions,
        "unapproved_keys": ["fixture-held-back"],
    }


def render_evals(st_mod, run: dict | None = None) -> None:
    view = evals_view()
    st_mod.markdown(f"### Evals · {view['decision']}")
    for row in view.get("rows") or []:
        st_mod.markdown(f"{row['label']}: {row['status']}")
    st_mod.markdown("Independent writer and judge")
    st_mod.markdown("AI fixes cannot break the spec")
    st_mod.markdown("Live runs give the same result")


SAME_FAMILY_LABEL = "Same family, not independent"
DIFFERENT_FAMILY_LABEL = "Different families"
RECORDED_MODE = "Recorded demo"
YOUR_KEY_MODE = "Your key"
SPONSORED_MODE = "Free sponsored run"
LIVE_SAME_FAMILY = {
    "id": "google/gemini-3.1-flash-lite",
    "family": "google",
}

FIXTURES = ("different-families", "same-family", "your-key", "recorded-demo")


def family_of(model_id: str) -> str:
    text = (model_id or "").strip()
    if not text or "/" not in text:
        return (text or "").casefold()
    return text.split("/", 1)[0].strip().casefold()


def _pair(model_id: str, family: str) -> dict:
    return {"id": model_id, "family": family}


def known_defects() -> list[dict]:
    path = Path(__file__).resolve().parent.parent / "data" / "evals" / "known-defects.json"
    return list(json.loads(path.read_text(encoding="utf-8")).get("cases") or [])


def config_pair(path: Path | None = None) -> tuple[dict, dict]:
    raw = json.loads((path or CONFIG_PATH).read_text(encoding="utf-8"))
    writer = raw.get("writer") or {}
    judge = raw.get("judge") or {}
    return _pair(writer.get("id") or "", writer.get("family") or ""), _pair(
        judge.get("id") or "", judge.get("family") or ""
    )


def fixture_models(name: str, path: Path | None = None) -> tuple[dict, dict, str]:
    writer, judge = config_pair(path)
    if name == "same-family":
        return dict(LIVE_SAME_FAMILY), dict(LIVE_SAME_FAMILY), RECORDED_MODE
    if name == "your-key":
        return _pair("openai/gpt-4.1", "openai"), judge, YOUR_KEY_MODE
    if name == "sponsored":
        return writer, judge, SPONSORED_MODE
    return writer, judge, RECORDED_MODE


def quotes_checked_count(run: dict, spec: dict) -> int:
    sources = load_sources(run)
    claims = claims_by_id(run)
    checked = 0
    for req in spec.get("requirements") or []:
        for claim_id in req.get("source_claim_ids") or []:
            source = ((claims.get(claim_id) or {}).get("sources") or [{}])[0]
            if quote_in_source(
                source.get("quote") or "",
                sources.get(source.get("source_file") or "", ""),
                speaker=source.get("speaker") or "",
                locator=source.get("locator") or "",
            ):
                checked += 1
    return checked


def build_model_card(
    writer: dict,
    judge: dict,
    mode: str,
    quotes_checked: int,
    calibration_label: str,
    approval_label: str,
) -> dict:
    writer_family = (writer.get("family") or family_of(writer.get("id") or "")).casefold()
    judge_family = (judge.get("family") or family_of(judge.get("id") or "")).casefold()
    if not writer_family or not judge_family:
        same = True
        independent = False
    else:
        same = writer_family == judge_family
        independent = not same
    return {
        "writer_id": writer.get("id") or "",
        "writer_family": writer_family,
        "judge_id": judge.get("id") or "",
        "judge_family": judge_family,
        "independence": SAME_FAMILY_LABEL if same else DIFFERENT_FAMILY_LABEL,
        "independent": independent,
        "mode": mode,
        "quotes_checked": quotes_checked,
        "calibration": calibration_label,
        "approval": approval_label,
        "blocks_approval": same,
    }


def card_from_fixture(name: str, run: dict, spec: dict, approval_label: str, calibration_label: str) -> dict:
    if name not in FIXTURES and name != "sponsored":
        raise ValueError(f"Unknown model-card fixture {name}")
    writer, judge, mode = fixture_models(name)
    if name == "different-families":
        load_models()
    return build_model_card(
        writer,
        judge,
        mode,
        quotes_checked_count(run, spec),
        calibration_label,
        approval_label,
    )


def render_model_card(st_mod, run: dict) -> None:
    spec = (run.get("stages") or {}).get("corrected_spec") or {}
    writer, judge, mode = fixture_models("recorded-demo")
    card = build_model_card(
        writer,
        judge,
        mode,
        quotes_checked_count(run, spec),
        "Not proven",
        "Draft",
    )
    st_mod.markdown(
        f"### Model card · writer {card['writer_family'] or 'missing'} · "
        f"{card['independence']}"
    )
