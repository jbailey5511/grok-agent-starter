"""Client for the xAI Grok API (OpenAI-compatible).

Base URL: https://api.x.ai/v1 — set XAI_API_KEY in your environment and,
optionally, GROK_MODEL to override the default model. The transport is
injectable so tests never touch the network.
"""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Callable, Iterable

DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4.7"

Transport = Callable[[str, dict, dict], dict]


def http_transport(url: str, headers: dict, payload: dict) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json", **headers},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode())


def parse_sse_lines(lines: Iterable[str]) -> Iterable[str]:
    """Yield content deltas from OpenAI-style server-sent event lines."""
    for line in lines:
        line = line.strip()
        if not line.startswith("data:"):
            continue
        data = line[len("data:"):].strip()
        if data == "[DONE]":
            return
        try:
            chunk = json.loads(data)
            delta = chunk["choices"][0]["delta"].get("content") or ""
        except (ValueError, KeyError, IndexError, TypeError):
            continue
        if delta:
            yield delta


class GrokClient:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str = DEFAULT_BASE_URL,
        transport: Transport = http_transport,
    ):
        self.api_key = api_key if api_key is not None else os.environ.get("XAI_API_KEY", "")
        self.model = model or os.environ.get("GROK_MODEL", DEFAULT_MODEL)
        self.base_url = base_url.rstrip("/")
        self.transport = transport

    def chat(self, messages: list[dict], tools: list[dict] | None = None,
             stream: bool = False) -> dict:
        """One chat-completions call. Returns the raw response dict.

        With stream=True the payload requests streaming; use parse_sse_lines
        on the response lines (the injectable transport is for the
        non-streaming path and tests).
        """
        payload: dict = {"model": self.model, "messages": messages}
        if tools:
            payload["tools"] = tools
        if stream:
            payload["stream"] = True
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return self.transport(
            f"{self.base_url}/chat/completions", headers, payload
        )
