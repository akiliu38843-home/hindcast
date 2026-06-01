"""FastAPI query server — emits the schema causal_rag.GraphRAGClient expects.

Returns {answer, entities, relations} for a (school, query) pair.

Retrieval is intentionally cheap for the v0.1 pass:
  1. Tokenize the query (lowercase word set + entity-name substring match).
  2. Score each entity by name overlap + chunk co-occurrence + degree.
  3. Top-K entities → their incident relations → their source chunks.
  4. Optional LLM 'answer' synthesis via Ollama on the retrieved subgraph.

Run:
    ./venv/bin/uvicorn graphrag_local.query_api:app --host 0.0.0.0 --port 8001
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .extract import OLLAMA_HOST, OLLAMA_MODEL, call_ollama
from .schema import Entity, Relation, SchoolIndex

INDEX_DIR = Path(__file__).resolve().parent / "indices"

app = FastAPI(title="Hindcast Local GraphRAG")

_INDEX_CACHE: dict[str, SchoolIndex] = {}


def _load_index(school: str) -> SchoolIndex:
    if school in _INDEX_CACHE:
        return _INDEX_CACHE[school]
    graph_file = INDEX_DIR / school / "graph.json"
    if not graph_file.exists():
        raise HTTPException(404, f"no index for school={school}; build with build_index.py")
    blob = json.loads(graph_file.read_text())
    idx = SchoolIndex.model_validate(blob)
    _INDEX_CACHE[school] = idx
    return idx


class QueryRequest(BaseModel):
    school: str
    query: str
    method: str = "local"
    top_k: int = 8
    synthesize: bool = False  # if True, ask Ollama to write 'answer'
    target: str | None = None  # hindcast target hint: XAU / FED_FUNDS_RATE / etc.


class QueryResponse(BaseModel):
    school: str
    answer: str
    entities: list[dict]
    relations: list[dict]


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[\w一-鿿]+", text.lower()))


def _score_entity(
    query_tokens: set[str],
    entity: Entity,
    edges_by_endpoint: dict[str, int],
    target_boost_chunks: set[str] | None = None,
) -> float:
    name_tokens = _tokens(entity.name)
    overlap = len(query_tokens & name_tokens)
    substring = sum(1 for t in query_tokens if t in entity.name.lower())
    if overlap == 0 and substring == 0:
        # Don't rank-promote entities the query has no lexical relation to.
        return 0.0
    deg = edges_by_endpoint.get(entity.name, 0)
    base = overlap * 3.0 + substring * 1.5 + 0.1 * min(deg, 10)
    # Target boost: if this entity appears in any chunk tagged with the
    # requested target, add a flat bonus. Lifts target-relevant entities
    # without filtering out general-purpose ones.
    if target_boost_chunks is not None and entity.chunk_ids:
        if any(cid in target_boost_chunks for cid in entity.chunk_ids):
            base += 2.0
    return base


def _retrieve(
    index: SchoolIndex,
    query: str,
    top_k: int,
    target: str | None = None,
) -> tuple[list[Entity], list[Relation]]:
    qtok = _tokens(query)
    if not qtok:
        return [], []
    deg: dict[str, int] = {}
    for r in index.relations:
        deg[r.source] = deg.get(r.source, 0) + 1
        deg[r.target] = deg.get(r.target, 0) + 1

    # Build the set of chunk_ids tagged for this target — entities whose
    # chunks intersect this set get a +2.0 score boost. Soft preference,
    # not a hard filter.
    target_boost_chunks: set[str] | None = None
    if target:
        target_boost_chunks = {
            cid for cid, chunk in index.chunks.items()
            if target in chunk.applicable_targets
        }

    scored = [
        (e, _score_entity(qtok, e, deg, target_boost_chunks))
        for e in index.entities.values()
    ]
    scored.sort(key=lambda x: x[1], reverse=True)
    chosen_entities = [e for e, s in scored[:top_k] if s > 0]
    chosen_names = {e.name for e in chosen_entities}

    chosen_relations = [
        r for r in index.relations if r.source in chosen_names or r.target in chosen_names
    ]
    return chosen_entities, chosen_relations[: top_k * 4]


def _synthesize(school: str, query: str, ents: list[Entity], rels: list[Relation]) -> str:
    bullets = []
    for e in ents[:10]:
        bullets.append(f"- {e.type}: {e.name} — {e.description[:140]}")
    for r in rels[:15]:
        bullets.append(f"- {r.type}: {r.source} → {r.target}: {r.context[:120]}")
    system = f"You are an analyst from the {school} school of economics. Answer using only the entities and relations below; cite by name."
    user = f"Question: {query}\n\nKnown subgraph:\n" + "\n".join(bullets) + "\n\nAnswer in 4-6 sentences. Be specific."
    try:
        return call_ollama(system, user, timeout=120)
    except Exception as e:
        return f"(synthesis failed: {e!s})"


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest) -> QueryResponse:
    index = _load_index(req.school)
    ents, rels = _retrieve(index, req.query, req.top_k, target=req.target)
    answer = _synthesize(req.school, req.query, ents, rels) if req.synthesize else ""
    return QueryResponse(
        school=req.school,
        answer=answer,
        entities=[e.model_dump() for e in ents],
        relations=[r.model_dump() for r in rels],
    )


@app.post("/reload")
def reload_school(school: str | None = None) -> dict:
    """Drop the in-process index cache so the next /query for that school
    re-reads graph.json from disk. Used by auto_discover.py after a
    background build_index run to make the API live-aware of new chunks.

    school=None reloads all schools.
    """
    if school:
        if school in _INDEX_CACHE:
            del _INDEX_CACHE[school]
            return {"reloaded": [school]}
        return {"reloaded": [], "note": f"no cache entry for {school}"}
    reloaded = sorted(_INDEX_CACHE.keys())
    _INDEX_CACHE.clear()
    return {"reloaded": reloaded}


@app.get("/health")
def health() -> dict:
    schools_available = sorted(p.name for p in INDEX_DIR.iterdir() if p.is_dir())
    return {
        "ok": True,
        "ollama_host": OLLAMA_HOST,
        "ollama_model": OLLAMA_MODEL,
        "schools_indexed": schools_available,
    }


class ChunksRequest(BaseModel):
    school: str
    chunk_ids: list[str]
    max_chars: int = 280


@app.post("/chunks")
def fetch_chunks(req: ChunksRequest) -> dict:
    """Return the text content (truncated) of named chunk ids.

    Used by CausalRAG to populate CausalPath.text_excerpts so the agent
    prompt can cite real passages from the school's corpus instead of
    just chunk IDs.
    """
    index = _load_index(req.school)
    out: list[dict] = []
    for cid in req.chunk_ids:
        chunk = index.chunks.get(cid)
        if chunk is None:
            continue
        snippet = chunk.text.strip().replace("\n", " ")
        snippet = re.sub(r"\s+", " ", snippet)
        if len(snippet) > req.max_chars:
            snippet = snippet[: req.max_chars].rstrip() + "…"
        out.append({"chunk_id": cid, "doc_id": chunk.doc_id, "excerpt": snippet})
    return {"school": req.school, "chunks": out}


@app.get("/contradicts")
def all_contradicts(school: str) -> dict:
    """Return every CONTRADICTS relation in the school's graph + the
    entity-type and chunk-count maps needed to filter them downstream.

    Multi-query retrieval misses higher-order concept-concept contradictions
    (e.g. ABCT ⊥ Sound Money) because they don't live near any single
    structural variable's search_terms. CausalRAG calls this endpoint once
    per query to make sure the contradicts field is comprehensive.
    """
    index = _load_index(school)
    contras = [
        {"source": r.source, "target": r.target, "context": r.context}
        for r in index.relations
        if r.type.upper() == "CONTRADICTS"
    ]
    return {
        "school": school,
        "contradicts_raw": contras,
        "entity_types": {e.name: e.type for e in index.entities.values()},
        "entity_chunk_counts": {e.name: len(e.chunk_ids) for e in index.entities.values()},
    }
