"""Chapter-filtered textbook retrieval for the AI coach (AI-02).

The approved source is the `mis_textbook` Qdrant collection (1,049 chunks,
1024-dim BGE-M3 vectors, payload indexed on `chapter`).  Retrieval is always
filtered to the course's `active_chapters`; the retriever never searches
chapters the instructor has not assigned to the course.

Network I/O lives in this module behind an explicit retriever dependency so
route tests can inject deterministic fakes without network access.
"""

from __future__ import annotations

import time
from collections.abc import Mapping
from typing import Any, Protocol

import httpx


class TextbookRetrievalError(RuntimeError):
    """Raised when embedding or Qdrant retrieval cannot produce safe sources."""


class TextbookRetriever(Protocol):
    def search(self, *, question: str, chapters: list[int], limit: int) -> list[dict[str, Any]]: ...


def _bounded_text(value: Any, limit: int) -> str:
    text = str(value or "").strip()
    return text[:limit]


class QdrantTextbookRetriever:
    """Embed a question through LiteLLM and search Qdrant with a chapter filter."""

    def __init__(
        self,
        *,
        qdrant_url: str,
        collection: str,
        embedding_url: str,
        embedding_model: str = "embed",
        embedding_api_key: str | None = None,
        timeout_ms: int = 5000,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.qdrant_url = qdrant_url.rstrip("/")
        self.collection = collection
        self.embedding_url = embedding_url.rstrip("/")
        self.embedding_model = embedding_model
        self._embedding_api_key = embedding_api_key if embedding_api_key else None
        self.timeout_seconds = max(timeout_ms / 1000.0, 0.001)
        self._transport = transport

    def _embed(self, question: str) -> list[float]:
        payload = {"model": self.embedding_model, "input": question}
        headers = {"Content-Type": "application/json"}
        if self._embedding_api_key:
            headers["Authorization"] = f"Bearer {self._embedding_api_key}"
        try:
            with httpx.Client(
                timeout=self.timeout_seconds,
                transport=self._transport,
                trust_env=False,
            ) as client:
                response = client.post(f"{self.embedding_url}/embeddings", headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise TextbookRetrievalError("embedding_timeout") from exc
        except httpx.HTTPError as exc:
            raise TextbookRetrievalError("embedding_transport_error") from exc
        if response.status_code < 200 or response.status_code >= 300:
            raise TextbookRetrievalError(f"embedding_http_{response.status_code}")
        try:
            body = response.json()
            vector = body["data"][0]["embedding"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise TextbookRetrievalError("embedding_malformed_response") from exc
        if not isinstance(vector, list) or not vector:
            raise TextbookRetrievalError("embedding_malformed_response")
        return [float(value) for value in vector]

    def search(self, *, question: str, chapters: list[int], limit: int) -> list[dict[str, Any]]:
        allowed = sorted({int(ch) for ch in chapters if 1 <= int(ch) <= 14})
        if not allowed:
            return []
        vector = self._embed(question)
        payload = {
            "vector": vector,
            "limit": max(1, min(int(limit), 12)),
            "with_payload": True,
            "filter": {
                "must": [
                    {"key": "chapter", "match": {"any": allowed}},
                ]
            },
        }
        try:
            with httpx.Client(
                timeout=self.timeout_seconds,
                transport=self._transport,
                trust_env=False,
            ) as client:
                response = client.post(
                    f"{self.qdrant_url}/collections/{self.collection}/points/search",
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise TextbookRetrievalError("qdrant_timeout") from exc
        except httpx.HTTPError as exc:
            raise TextbookRetrievalError("qdrant_transport_error") from exc
        if response.status_code < 200 or response.status_code >= 300:
            raise TextbookRetrievalError(f"qdrant_http_{response.status_code}")
        try:
            body = response.json()
            rows = body["result"]
        except (ValueError, KeyError, TypeError) as exc:
            raise TextbookRetrievalError("qdrant_malformed_response") from exc
        if not isinstance(rows, list):
            raise TextbookRetrievalError("qdrant_malformed_response")
        allowed_set = set(allowed)
        sources: list[dict[str, Any]] = []
        for row in rows:
            if not isinstance(row, Mapping):
                continue
            point_payload = row.get("payload") if isinstance(row.get("payload"), Mapping) else {}
            try:
                chapter = int(point_payload.get("chapter"))
            except (TypeError, ValueError):
                continue
            if chapter not in allowed_set:
                continue
            content = _bounded_text(point_payload.get("content"), 1400)
            if not content:
                continue
            score = row.get("score")
            try:
                numeric_score = float(score) if score is not None else 0.0
            except (TypeError, ValueError):
                numeric_score = 0.0
            sources.append({
                "chapter": chapter,
                "section": _bounded_text(point_payload.get("section"), 200),
                "chunk_id": _bounded_text(point_payload.get("chunk_id"), 80),
                "content": content,
                "score": round(numeric_score, 6),
                "page_start": point_payload.get("page_start"),
                "page_end": point_payload.get("page_end"),
            })
        return sources
