"""CausalRAG — thin client for the 04 GraphRAG query API.

CausalRAG does not rebuild the index; it queries GraphRAG (Step 1 of the
retrieval flow) and uses the returned entities/relations to constrain DAG
path enumeration. See 05-CausalRAG-逻辑约束检索.md §6.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import requests

DEFAULT_ENDPOINT = os.environ.get("GRAPHRAG_ENDPOINT", "http://localhost:8001")


@dataclass
class GraphRAGResult:
    school: str
    answer: str
    entities: list[dict[str, Any]]
    relations: list[dict[str, Any]]


class GraphRAGClient:
    def __init__(self, endpoint: str = DEFAULT_ENDPOINT, timeout: int = 60) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.timeout = timeout

    def query(
        self,
        school: str,
        query: str,
        method: str = "local",
        top_k: int = 12,
        target: str | None = None,
    ) -> GraphRAGResult:
        payload: dict[str, Any] = {
            "school": school, "query": query, "method": method, "top_k": top_k,
        }
        if target:
            payload["target"] = target
        resp = requests.post(
            f"{self.endpoint}/query",
            json=payload,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        data = resp.json()
        return GraphRAGResult(
            school=school,
            answer=data.get("answer", ""),
            entities=data.get("entities", []),
            relations=data.get("relations", []),
        )

    def healthcheck(self) -> bool:
        try:
            requests.get(f"{self.endpoint}/docs", timeout=5)
            return True
        except requests.RequestException:
            return False

    def fetch_contradicts(self, school: str) -> dict[str, Any]:
        """Pull the complete CONTRADICTS payload + entity-type / chunk maps
        for filtering. See query_api.py /contradicts."""
        resp = requests.get(
            f"{self.endpoint}/contradicts",
            params={"school": school},
            timeout=self.timeout,
            proxies={"http": "", "https": ""},
        )
        resp.raise_for_status()
        return resp.json()

    def fetch_chunks(
        self, school: str, chunk_ids: list[str], max_chars: int = 280
    ) -> list[dict[str, Any]]:
        """Return per-chunk excerpts (truncated text) for the requested ids.

        Returns a list of {chunk_id, doc_id, excerpt}. Missing chunks are
        silently skipped (the response only contains chunks that exist)."""
        if not chunk_ids:
            return []
        resp = requests.post(
            f"{self.endpoint}/chunks",
            json={"school": school, "chunk_ids": chunk_ids, "max_chars": max_chars},
            timeout=self.timeout,
            proxies={"http": "", "https": ""},
        )
        resp.raise_for_status()
        return resp.json().get("chunks", []) or []
