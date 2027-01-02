from scripts.check_pr_size import is_code, is_exempt_fixture


def test_python_under_data_is_never_size_exempt():
    assert is_code("data/docset/ke-sample-ops/check_docs.py")
    assert not is_exempt_fixture("data/docset/ke-sample-ops/check_docs.py")
    assert not is_exempt_fixture("engine/contract.py")


def test_json_fixture_is_size_exempt():
    assert is_exempt_fixture("data/evals/index.json")
    assert is_exempt_fixture("data/runs/support-sample.json")
