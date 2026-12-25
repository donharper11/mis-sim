"""OpenAI-compatible adapter for the local LiteLLM model fleet.

The governed AI boundary in this package is provider-neutral and defaults to
disabled.  This module is the one explicit network seam used by application
wiring when an operator enables a tier.  It never logs prompts, responses, or
credentials, and it raises bounded exceptions that the orchestrator converts to
a typed fallback.

LiteLLM exposes purpose aliases such as ``tutor``, ``fast`` and ``analyst`` at
``{base_url}/chat/completions``.  The API key is optional for a local gateway
and is supplied only from the runtime environment.
"""

from __future__ import annotations

import time
from collections.abc import Mapping
from typing import Any

import httpx

from .contracts import ProviderRequestV1


class LiteLLMProvider:
    """Minimal synchronous client for the local LiteLLM chat-completions API."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: str | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("base_url must be nonempty")
        if not isinstance(model, str) or not model.strip():
            raise ValueError("model must be nonempty")
        self.base_url = base_url.rstrip("/")
        self.model = model.strip()
        self._api_key = api_key if api_key else None
        self._transport = transport

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    def generate(self, request: ProviderRequestV1) -> Mapping[str, Any]:
        """Call the configured purpose alias and return safe observation fields.

        The orchestrator enforces the hard caller deadline in a daemon thread;
        the HTTP client also gets the same timeout as a cooperative bound.  Any
        transport error is raised without embedding credentials or raw payloads.
        """
        timeout_seconds = max(request.timeout_ms / 1000.0, 0.001)
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": request.user_prompt},
            ],
            "max_tokens": request.max_output_tokens,
            "temperature": 0,
        }
        started = time.perf_counter()
        try:
            with httpx.Client(
                timeout=timeout_seconds,
                transport=self._transport,
                trust_env=False,
            ) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise TimeoutError("litellm_timeout") from exc
        except httpx.HTTPError as exc:
            raise RuntimeError("litellm_transport_error") from exc
        latency_ms = (time.perf_counter() - started) * 1000.0
        if response.status_code < 200 or response.status_code >= 300:
            raise RuntimeError(f"litellm_http_{response.status_code}")
        try:
            body = response.json()
            choice = body["choices"][0]
            text = choice["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("litellm_malformed_response") from exc
        if not isinstance(text, str):
            raise RuntimeError("litellm_malformed_response")
        model = body.get("model") if isinstance(body, Mapping) else self.model
        return {
            "text": text,
            "model": model if isinstance(model, str) and model else self.model,
            "latency_ms": latency_ms,
            # The local fleet is unmetered; cost is an observation, never scored.
            "cost_usd": 0.0,
        }
