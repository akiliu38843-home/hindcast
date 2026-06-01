"""LLM extraction — call Ollama with a structured-output prompt.

The prompt instructs Qwen2.5-Instruct to return strict JSON with `entities`
and `relations`. We retry on parse failure with a sterner re-prompt.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

import requests

from .schema import Entity, Relation, School

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b-instruct")

# School-aware system prompt — primes the model to look for the right kinds
# of entities given the document's school.
SYSTEM_PROMPT_TEMPLATE = """You extract structured knowledge from {school_label} economics texts.

Return strict JSON only — no prose, no markdown fences:
{{
  "entities": [
    {{"name": "...", "type": "concept|person|document|history_case|data_signal", "description": "..."}}
  ],
  "relations": [
    {{"source": "...", "target": "...", "type": "PROPOSES|CITED_BY|PREDICTS|EXPLAINS|CONTRADICTS", "context": "..."}}
  ]
}}

Entity types:
- concept: an economic proposition or theory (e.g. "Austrian Business Cycle Theory", "Sound Money", "EMH")
- person: a named scholar (e.g. "Ludwig von Mises", "Milton Friedman")
- document: a book / paper / speech cited in the text
- history_case: a dated economic event (e.g. "1971 Nixon Shock", "2008 Lehman")
- data_signal: a quantifiable indicator (e.g. "M2 growth", "CBI", "central bank gold purchases")

Relation types (source -> target):
- PROPOSES: person -> concept ("Mises proposes ABCT")
- CITED_BY: document -> concept ("Human Action discusses ABCT")
- PREDICTS: concept -> data_signal ("ABCT predicts CBI decline drives gold up")
- EXPLAINS: concept -> history_case ("ABCT explains 1971 Nixon Shock")
- CONTRADICTS: concept -> concept ("ABCT contradicts Keynesian Multiplier")

Be conservative: only extract entities that are clearly named in the chunk. Drop generic terms like "money" or "policy".
Aim for high precision over recall. 5-15 entities and 3-10 relations per chunk is normal.
"""

USER_PROMPT_TEMPLATE = """Chunk from {doc_id}:

{chunk_text}

---

Extract entities and relations as the JSON schema above. JSON only."""

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


def _coerce_json(raw: str) -> dict:
    raw = raw.strip()
    m = _JSON_FENCE_RE.search(raw)
    if m:
        raw = m.group(1)
    start = raw.find("{")
    end = raw.rfind("}")
    if start < 0 or end <= start:
        raise ValueError(f"no JSON object found in response: {raw[:200]!r}")
    return json.loads(raw[start : end + 1])


def call_ollama(system: str, user: str, timeout: int = 180) -> str:
    resp = requests.post(
        f"{OLLAMA_HOST}/api/chat",
        json={
            "model": OLLAMA_MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "format": "json",  # Ollama-side JSON enforcement
            "options": {"temperature": 0.0, "num_ctx": 8192},
        },
        timeout=timeout,
        proxies={"http": "", "https": ""},  # bypass system proxy for localhost
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"]


def extract_chunk(
    chunk_text: str, doc_id: str, school: School, school_label: str
) -> tuple[list[dict], list[dict]]:
    system = SYSTEM_PROMPT_TEMPLATE.format(school_label=school_label)
    user = USER_PROMPT_TEMPLATE.format(doc_id=doc_id, chunk_text=chunk_text)
    try:
        raw = call_ollama(system, user)
        data = _coerce_json(raw)
    except Exception as e:
        # one retry with stricter framing
        try:
            stricter = user + "\n\nReturn ONLY a JSON object. No prefix, no suffix."
            raw = call_ollama(system, stricter)
            data = _coerce_json(raw)
        except Exception:
            return [], []

    entities = [e for e in data.get("entities", []) if isinstance(e, dict) and "name" in e and "type" in e]
    relations = [
        r
        for r in data.get("relations", [])
        if isinstance(r, dict) and "source" in r and "target" in r and "type" in r
    ]
    return entities, relations
