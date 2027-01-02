"""Parse every data fixture and check eval index references."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from scripts.check_docs import parse_yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PACK_DIRS = {
    "insurance": DATA / "andigi",
    "support": DATA / "support",
    "payments": DATA / "payments",
    "operations": DATA / "operations",
    "northwind-ops": DATA / "northwind",
    "northwind-ops-rebalance": DATA / "northwind-rebalance",
    "northwind-ops-graduation": DATA / "northwind-graduation",
}


def test_every_json_fixture_parses():
    files = sorted(p for p in DATA.rglob("*.json") if p.is_file())
    assert files
    for path in files:
        json.loads(path.read_text(encoding="utf-8"))


def test_every_yaml_template_parses():
    files = sorted(DATA.rglob("*.yaml"))
    assert files
    for path in files:
        data = parse_yaml(path)
        assert isinstance(data, dict) and data.get("doc"), path.name


def test_payments_and_operations_use_own_dirs():
    assert (PACK_DIRS["payments"] / "policy-payments.md").is_file()
    assert (PACK_DIRS["operations"] / "policy-dispatch.md").is_file()
    assert PACK_DIRS["payments"] != PACK_DIRS["insurance"]
    assert PACK_DIRS["operations"] != PACK_DIRS["insurance"]


def test_eval_index_references_exist():
    index = json.loads((DATA / "evals" / "index.json").read_text(encoding="utf-8"))
    for pack in index["packs"]:
        folder = PACK_DIRS[pack]
        assert folder.is_dir(), pack
        assert any(folder.iterdir()), pack
    for case_id in index["cases"]:
        case_path = DATA / "evals" / "cases" / f"{case_id}.json"
        case = json.loads(case_path.read_text(encoding="utf-8"))
        assert case["case_id"] == case_id
        run_path = ROOT / case["run_path"]
        assert run_path.is_file(), case["run_path"]
        json.loads(run_path.read_text(encoding="utf-8"))


def test_no_exact_duplicate_data_files():
    blobs: dict[str, list[str]] = {}
    for path in DATA.rglob("*"):
        if not path.is_file():
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        blobs.setdefault(digest, []).append(str(path.relative_to(ROOT)))
    dups = {k: v for k, v in blobs.items() if len(v) > 1}
    assert dups == {}


def test_generated_docs_are_draft_and_include_restate():
    generated = DATA / "docset" / "generated"
    packs = sorted(p for p in generated.iterdir() if p.is_dir())
    assert packs
    for pack in packs:
        restate = pack / "restate.md"
        assert restate.is_file(), pack.name
        for md in pack.glob("*.md"):
            text = md.read_text(encoding="utf-8")
            assert "| Document status | Draft |" in text, md
            assert "| Document status | Approved |" not in text, md