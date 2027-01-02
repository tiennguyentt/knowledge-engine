from pathlib import Path

import pytest

from scripts.check_pr_size import is_code, is_exempt_fixture, limited_total, main


def test_python_under_data_is_never_size_exempt():
    assert is_code("data/docset/ke-sample-ops/check_docs.py")
    assert not is_exempt_fixture("data/docset/ke-sample-ops/check_docs.py")
    assert not is_exempt_fixture("engine/contract.py")


def test_json_fixture_is_size_exempt():
    assert is_exempt_fixture("data/evals/index.json")
    assert is_exempt_fixture("data/runs/support-sample.json")


def test_one_oversized_module_does_not_count_in_the_remaining_total():
    total, skip = limited_total([(587, "scripts/check_docs.py"), (80, "tests/test_check_docs.py")])
    assert skip == "scripts/check_docs.py"
    assert total == 80


def test_two_oversized_modules_fail():
    with pytest.raises(ValueError, match="more than one oversized module"):
        limited_total([(401, "engine/a.py"), (401, "engine/b.py")])


def test_ci_checkout_fetches_history_so_base_sha_exists():
    text = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "fetch-depth: 0" in text


def test_plan_does_not_cite_missing_spec_page():
    text = Path("PLAN.md").read_text(encoding="utf-8")
    assert "uploads/spec-page-1141.tsx.txt" not in text
    assert "c09eb78c" in text
    assert "22e7cf4f" not in text


def test_missing_base_sha_exits_instead_of_git_crash(monkeypatch):
    monkeypatch.setenv("GITHUB_BASE_SHA", "0" * 40)
    monkeypatch.delenv("PR_SIZE_BASE", raising=False)
    with pytest.raises(SystemExit, match="cannot see base"):
        main()
