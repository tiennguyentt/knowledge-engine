"""Model provider adapters. OpenRouter stays the existing OpenAI-compatible path."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable

from engine.models import load_models
from engine.writer_schema import gemini_schema

Transport = Callable[[str, str, dict[str, str], bytes], tuple]

KNOWN_PROVIDERS = ("openrouter", "gemini", "github-models")
BILLING_MARKERS = (
    "billing",
    "payment required",
    "insufficient_quota",
    "insufficient quota",
    "credit balance",
    "exceeded your current quota",
    "billing_hard_limit",
)


class ProviderError(RuntimeError):
    def __init__(
        self,
        message: str,
        status: int = 0,
        stop_reason: str = "",
        content_type: str = "",
        body_snippet: str = "",
    ):
        super().__init__(message)
        self.status = status
        self.stop_reason = stop_reason
        self.content_type = content_type
        self.body_snippet = body_snippet


def redact(text: str, secrets: list[str]) -> str:
    cleaned = text or ""
    for secret in secrets:
        if secret:
            cleaned = cleaned.replace(secret, "[redacted]")
    return cleaned


def _load_dotenv() -> None:
    env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if not os.path.exists(env_file):
        return
    with open(env_file, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()


def provider_key(provider: str, models: dict | None = None) -> str:
    raw = models or load_models()
    spec = (raw.get("providers") or {}).get(provider) or {}
    env_name = spec.get("key_env") or ""
    if not env_name:
        return ""
    return (os.getenv(env_name) or "").strip()


def missing_key_name(role: str, models: dict | None = None) -> str:
    raw = models or load_models()
    provider = (raw.get(role) or {}).get("provider") or "openrouter"
    spec = (raw.get("providers") or {}).get(provider) or {}
    env_name = spec.get("key_env") or ""
    if env_name and not (os.getenv(env_name) or "").strip():
        return env_name
    return ""


def stop_reason_for(status: int, body: str) -> str:
    if status == 429:
        return "429"
    if status == 402:
        return "billing"
    if status < 400:
        return ""
    lowered = (body or "").lower()
    if any(marker in lowered for marker in BILLING_MARKERS):
        return "billing"
    try:
        payload = json.loads(body or "")
    except json.JSONDecodeError:
        payload = None
    if isinstance(payload, dict):
        err = payload.get("error")
        blob = json.dumps(err).lower() if err is not None else ""
        if any(marker in blob for marker in BILLING_MARKERS):
            return "billing"
    return ""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ProviderError(f"redirect refused: {code}")


def default_transport(method: str, url: str, headers: dict[str, str], body: bytes) -> tuple[int, str, str]:
    if not (url or "").startswith("https://"):
        raise ProviderError("https required")
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=120) as response:
            content_type = response.headers.get("Content-Type") or ""
            return int(response.status), response.read().decode("utf-8"), content_type
    except urllib.error.HTTPError as err:
        payload = err.read().decode("utf-8", errors="replace")
        content_type = ""
        if err.headers:
            content_type = err.headers.get("Content-Type") or ""
        return int(err.code), payload, content_type


def _unpack_response(result: tuple) -> tuple[int, str, str]:
    if len(result) == 3:
        status, text, content_type = result
        return int(status), text or "", content_type or ""
    status, text = result
    return int(status), text or "", ""


def _gemini_text(payload: dict) -> str:
    candidates = payload.get("candidates") or []
    if not candidates:
        return ""
    parts = ((candidates[0].get("content") or {}).get("parts") or [])
    return "".join(part.get("text") or "" for part in parts).strip()


def _openai_text(payload: dict) -> str:
    choices = payload.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    return (message.get("content") or "").strip()


def complete(
    role: str,
    system: str,
    user: str,
    *,
    models: dict | None = None,
    transport: Transport | None = None,
    response_schema: dict | None = None,
) -> str:
    raw = models or load_models()
    spec = raw.get(role) or {}
    provider = spec.get("provider") or "openrouter"
    model_id = spec.get("id") or ""
    providers = raw.get("providers") or {}
    if provider not in KNOWN_PROVIDERS or provider not in providers:
        raise ProviderError(f"unknown provider {provider}")
    route = providers[provider]
    key = provider_key(provider, raw)
    if not key:
        raise ProviderError(f"missing key env {route.get('key_env') or provider}")
    send = transport or default_transport
    if provider == "gemini":
        base = (route.get("base_url") or "").rstrip("/")
        url = f"{base}/models/{model_id}:generateContent"
        headers = {
            "Content-Type": "application/json",
            route.get("key_header") or "x-goog-api-key": key,
        }
        generation = {"temperature": 0}
        if response_schema is not None:
            generation["responseMimeType"] = "application/json"
            generation["responseSchema"] = gemini_schema(response_schema)
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": generation,
        }
    elif provider == "github-models":
        url = route.get("url") or "https://models.github.ai/inference/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {key}",
        }
        body = {
            "model": model_id,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
    else:
        base = (route.get("base_url") or "https://openrouter.ai/api/v1").rstrip("/")
        url = f"{base}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        }
        body = {
            "model": model_id,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
    status, text, content_type = _unpack_response(
        send("POST", url, headers, json.dumps(body).encode("utf-8"))
    )
    safe = redact(text, [key])
    reason = stop_reason_for(status, safe)
    if reason:
        raise ProviderError(f"{provider} stopped: {reason}", status=status, stop_reason=reason)
    if status < 200 or status >= 300:
        raise ProviderError(f"{provider} returned HTTP {status}", status=status)
    try:
        payload = json.loads(text) if text else {}
    except json.JSONDecodeError as err:
        snippet = safe[:200]
        raise ProviderError(
            f"{provider} returned HTTP {status}, content-type {content_type or 'unknown'}, body {snippet}",
            status=status,
            stop_reason="provider_error",
            content_type=content_type,
            body_snippet=snippet,
        ) from err
    if not isinstance(payload, dict):
        raise ProviderError(
            f"{provider} returned HTTP {status} with a {type(payload).__name__} body",
            status=status,
            stop_reason="provider_error",
            content_type=content_type,
            body_snippet=safe[:200],
        )
    if provider == "gemini":
        return redact(_gemini_text(payload), [key])
    return redact(_openai_text(payload), [key])


chat = complete
