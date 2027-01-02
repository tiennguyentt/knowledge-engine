"""Chat helpers fail closed and the debate workspace still renders."""

from __future__ import annotations

import pytest
from streamlit.testing.v1 import AppTest

from engine.chat import recorded_turns


def test_missing_chat_sample_raises():
    with pytest.raises(FileNotFoundError, match="missing-sample"):
        recorded_turns("missing-sample")


def test_recorded_turns_do_not_fall_back_to_northwind():
    turns = recorded_turns("insurance")
    blob = " ".join(item.get("text") or "" for item in turns)
    assert "risk engine" not in blob.lower()


def test_debate_workspace_renders():
    app = AppTest.from_file("app.py", default_timeout=60)
    app.run()
    assert not app.exception, app.exception
    app.radio[0].set_value("Debate")
    app.run()
    assert not app.exception, app.exception
