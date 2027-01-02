"""Provider stops follow HTTP status, not a word in a 200 body."""

from __future__ import annotations

import json

import pytest

from engine.providers import ProviderError, chat, complete, default_transport, stop_reason_for


def test_http_200_billing_word_is_not_a_billing_stop():
    assert stop_reason_for(200, "see billing dashboard") == ""
    assert stop_reason_for(429, "rate") == "429"
    assert stop_reason_for(402, "pay") == "billing"


def test_complete_requires_a_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GITHUB_MODELS_TOKEN", raising=False)
    with pytest.raises(ProviderError, match="missing key"):
        complete("writer", "s", "u", models={
            "writer": {"id": "x", "provider": "openrouter"},
            "providers": {"openrouter": {"key_env": "OPENROUTER_API_KEY", "base_url": "http://x"}},
        })


def test_429_and_null_body(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    models = {
        "writer": {"id": "x", "provider": "openrouter"},
        "providers": {"openrouter": {"key_env": "OPENROUTER_API_KEY", "base_url": "http://x"}},
    }

    def rate(_m, _u, _h, _b):
        return 429, "slow", "text/plain"

    with pytest.raises(ProviderError) as err:
        complete("writer", "s", "u", models=models, transport=rate)
    assert err.value.stop_reason == "429"

    def null_body(_m, _u, _h, _b):
        return 200, "null", "application/json"

    with pytest.raises(ProviderError, match="None"):
        complete("writer", "s", "u", models=models, transport=null_body)

    def list_body(_m, _u, _h, _b):
        return 200, json.dumps([1]), "application/json"

    with pytest.raises(ProviderError, match="list"):
        complete("writer", "s", "u", models=models, transport=list_body)


def test_success_reply_redacts_the_key(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-secret-key")
    models = {
        "writer": {"id": "x", "provider": "openrouter"},
        "providers": {"openrouter": {"key_env": "OPENROUTER_API_KEY", "base_url": "https://openrouter.ai/api/v1"}},
    }

    def echo(_m, _u, _h, _b):
        return 200, json.dumps({"choices": [{"message": {"content": "keep sk-secret-key private"}}]}), "application/json"

    assert "sk-secret-key" not in complete("writer", "s", "u", models=models, transport=echo)


def test_transport_requires_https():
    with pytest.raises(ProviderError, match="https"):
        default_transport("POST", "http://example.invalid", {}, b"{}")


def test_chat_is_complete():
    assert chat is complete
