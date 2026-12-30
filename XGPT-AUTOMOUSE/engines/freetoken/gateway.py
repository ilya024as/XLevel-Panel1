"""XGPT AUTOMOUSE · FreeToken model gateway client.

FreeToken (V-Groups-Foundations/freetoken, MIT) exposes an OpenAI-compatible
API: POST /api/v1/chat/completions, GET /api/v1/models, with model ids
`auto-smart` (reasoning) and `auto-fast` (quick). This client speaks exactly
that verified contract — no invented identifiers.

Honesty rules:
- No base_url configured -> NOT_CONFIGURED, never a fake "model is working".
- Network/auth errors are surfaced verbatim, never hidden.
- Paid models are never silently substituted: the requested model id is
  always the one sent, and the response's model field is reported back.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Iterator


class FreeTokenError(RuntimeError):
    pass


class FreeTokenGateway:
    def __init__(self, base_url: str = "", api_key: str = "",
                 preferred_model: str = "auto-smart", fast_model: str = "auto-fast",
                 timeout: float = 60.0):
        self.base_url = (base_url or "").rstrip("/")
        self.api_key = api_key or ""
        self.preferred_model = preferred_model or "auto-smart"
        self.fast_model = fast_model or "auto-fast"
        self.timeout = timeout

    @property
    def configured(self) -> bool:
        return bool(self.base_url)

    def _request(self, path: str, payload: dict | None = None,
                 stream: bool = False) -> tuple[int, object]:
        if not self.configured:
            raise FreeTokenError(
                "FreeToken پیکربندی نشده است (base_url خالی است). "
                "یک نمونهٔ FreeToken اجرا کنید و آدرس آن را در config/settings.json وارد کنید."
            )
        url = self.base_url + path
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(url, data=data, method="POST" if data else "GET")
        req.add_header("Content-Type", "application/json")
        req.add_header("User-Agent", "xgpt-automouse/1.0")
        if self.api_key:
            req.add_header("Authorization", f"Bearer {self.api_key}")
        try:
            resp = urllib.request.urlopen(req, timeout=self.timeout)
            return resp.status, resp
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:500]
            raise FreeTokenError(f"FreeToken خطای HTTP {e.code} داد: {body}") from e
        except urllib.error.URLError as e:
            raise FreeTokenError(f"اتصال به FreeToken ناموفق بود: {e.reason}") from e

    def list_models(self) -> list[str]:
        status, resp = self._request("/api/v1/models")
        data = json.loads(resp.read().decode("utf-8", "replace"))
        return [m.get("id") for m in data.get("data", []) if isinstance(m, dict) and m.get("id")]

    def chat(self, messages: list[dict], model: str | None = None,
             temperature: float = 0.7, max_tokens: int = 2048) -> dict:
        """Non-streaming chat completion. Returns parsed response + metadata."""
        model = model or self.preferred_model
        payload = {"model": model, "messages": messages,
                   "temperature": temperature, "max_tokens": max_tokens, "stream": False}
        t0 = time.monotonic()
        status, resp = self._request("/api/v1/chat/completions", payload)
        body = json.loads(resp.read().decode("utf-8", "replace"))
        latency = (time.monotonic() - t0) * 1000
        choice = (body.get("choices") or [{}])[0]
        content = (choice.get("message") or {}).get("content", "")
        return {
            "content": content,
            "model": body.get("model", model),
            "requested_model": model,
            "usage": body.get("usage", {}),
            "latency_ms": round(latency, 1),
            "finish_reason": choice.get("finish_reason", ""),
        }

    def chat_stream(self, messages: list[dict], model: str | None = None,
                    temperature: float = 0.7, max_tokens: int = 2048) -> Iterator[str]:
        """SSE streaming chat completion. Yields content deltas."""
        model = model or self.preferred_model
        payload = {"model": model, "messages": messages,
                   "temperature": temperature, "max_tokens": max_tokens, "stream": True}
        status, resp = self._request("/api/v1/chat/completions", payload)
        buffer = ""
        for raw in resp:
            buffer += raw.decode("utf-8", "replace")
            while "\n\n" in buffer:
                chunk, buffer = buffer.split("\n\n", 1)
                for line in chunk.splitlines():
                    line = line.strip()
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        return
                    try:
                        obj = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    delta = ((obj.get("choices") or [{}])[0].get("delta") or {}).get("content", "")
                    if delta:
                        yield delta

    def health(self) -> dict:
        """Lightweight health check used by capability probes and the UI."""
        if not self.configured:
            return {"ok": False, "state": "NOT_CONFIGURED",
                    "detail": "base_url تنظیم نشده است"}
        try:
            models = self.list_models()
            return {"ok": True, "state": "AVAILABLE", "models": models[:20],
                    "auto_smart": "auto-smart" in models,
                    "auto_fast": "auto-fast" in models}
        except FreeTokenError as e:
            return {"ok": False, "state": "FAILED", "detail": str(e)[:300]}
