"""Resolve the cookie-signing key from env, Streamlit secrets, or memory.

Never reads or writes a key file in the repository.
"""

from __future__ import annotations

import secrets
from collections.abc import Mapping
from typing import Any

ENV_NAMES = (
    "STREAMLIT_SERVER_COOKIE_SECRET",
    "SESSION_KEY",
    "COOKIE_SECRET",
)

SECRET_KEYS = ("cookie_secret", "session_key", "COOKIE_SECRET", "SESSION_KEY")
SECRET_NESTED = (
    ("auth", "cookie_secret"),
    ("server", "cookieSecret"),
    ("server", "cookie_secret"),
)


def _from_secrets(secrets_map: Mapping[str, Any]) -> str:
    for key in SECRET_KEYS:
        value = secrets_map.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    for section, key in SECRET_NESTED:
        inner = secrets_map.get(section)
        if isinstance(inner, Mapping):
            value = inner.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return ""


def resolve_session_key(
    environ: Mapping[str, str],
    secrets_map: Mapping[str, Any] | None = None,
) -> str:
    for name in ENV_NAMES:
        value = (environ.get(name) or "").strip()
        if value:
            return value
    if secrets_map:
        found = _from_secrets(secrets_map)
        if found:
            return found
    return secrets.token_urlsafe(32)
