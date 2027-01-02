"""Workspace radio and inner tabs share query params."""

from streamlit.testing.v1 import AppTest


def test_query_params_select_verify_and_spec_tab():
    at = AppTest.from_file("app.py", default_timeout=60)
    at.run()
    assert not at.exception, at.exception
    at.query_params["view"] = "Verify"
    at.query_params["tab"] = "Spec before/after"
    at.run()
    assert not at.exception, at.exception
    assert at.session_state["workspace"] == "Verify"
    assert at.radio[0].value == "Verify"
    at.query_params["view"] = "Debate"
    at.run()
    assert not at.exception, at.exception
    assert at.session_state["workspace"] == "Debate"
    assert at.radio[0].value == "Debate"
