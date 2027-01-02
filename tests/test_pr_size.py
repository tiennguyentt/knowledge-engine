from pathlib import Path

import pytest

import scripts.check_engine_imports as engine_imports
from scripts.check_pr_size import counted_changes, is_code, is_exempt_fixture, limited_total, main


def test_python_under_data_is_never_size_exempt():
    assert is_code("data/docset/ke-sample-ops/check_docs.py")
    assert not is_exempt_fixture("data/docset/ke-sample-ops/check_docs.py")
    assert not is_exempt_fixture("engine/contract.py")
    assert is_code("data/andigi/db-claims-schema.sql") and is_code("scripts/setup.sh")
    assert not is_exempt_fixture("data/andigi/db-claims-schema.sql")


def test_json_fixture_is_size_exempt():
    assert is_exempt_fixture("data/evals/index.json")
    assert is_exempt_fixture("data/evals/INDEX.JSON")
    assert not is_exempt_fixture("config/models.json")
    assert "config/" not in Path("config/size-exempt-prefixes.txt").read_text(encoding="utf-8")


def test_oversized_file_counts_unless_legacy_listed():
    assert limited_total([(587, "scripts/check_docs.py"), (80, "tests/t.py")]) == 667
    assert limited_total([(900, "engine/new_module.py")]) == 900
    assert counted_changes([(587, "scripts/check_docs.py"), (80, "tests/t.py")], {"scripts/check_docs.py"}) == [
        (80, "tests/t.py")
    ]
    for line in Path("config/size-legacy-allowlist.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            path, tab, reason = line.partition("\t")
            assert tab and path and reason.strip()


def test_ci_checkout_fetches_history_so_base_sha_exists():
    text = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "fetch-depth: 0" in text
    assert "scripts/check_mutants.py" in text


def test_plan_does_not_cite_missing_spec_page():
    text = Path("PLAN.md").read_text(encoding="utf-8")
    assert "uploads/spec-page-1141.tsx.txt" not in text and "563f7c35" in text and "c09eb78c" not in text


def test_import_check_fails_when_engine_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(engine_imports, "ROOT", tmp_path)
    with pytest.raises(SystemExit, match="engine"):
        engine_imports.main()


def test_missing_base_sha_exits_instead_of_git_crash(monkeypatch):
    monkeypatch.setenv("GITHUB_BASE_SHA", "0" * 40)
    monkeypatch.delenv("PR_SIZE_BASE", raising=False)
    with pytest.raises(SystemExit, match="cannot see base"):
        main()
