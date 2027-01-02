"""Chat helpers fail closed and the debate workspace still renders."""

from __future__ import annotations

from pathlib import Path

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


def test_app_calls_story_and_chat_renderers():
    text = Path("app.py").read_text(encoding="utf-8")
    assert "render_stories(st, _run)" in text
    assert "render_recorded_chat(st, _run)" in text


def test_recorded_turns_reject_path_escape():
    with pytest.raises(FileNotFoundError):
        recorded_turns("../secret")


def test_debate_workspace_renders():
    app = AppTest.from_file("app.py", default_timeout=60)
    app.run()
    assert not app.exception, app.exception
    app.radio[0].set_value("Debate")
    app.run()
    assert not app.exception, app.exception
