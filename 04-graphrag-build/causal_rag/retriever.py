"""CausalRAG — 主检索器（5 步流程）。

对应 05-CausalRAG-逻辑约束检索.md §4。
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path

from .causal_dag import CausalDAG
from .constraints import SchoolRules, score_soft
from .graphrag_client import GraphRAGClient, GraphRAGResult
from .schemas import CausalEvidence, CausalPath, CausalQuery
from .school_evidence import SchoolEvidence, compute_evidence
from .validators import ValidationReport, apply_hard_constraints

DATA_DIR = Path(__file__).parent / "data"


@dataclass
class RetrievalDebug:
    raw_paths: list[CausalPath]
    validation: ValidationReport
    scored: list[tuple[CausalPath, float]]
    graphrag: GraphRAGResult | None
    school_evidence: SchoolEvidence | None = None


class CausalRetriever:
    def __init__(
        self,
        dag: CausalDAG | None = None,
        rules: SchoolRules | None = None,
        graphrag: GraphRAGClient | None = None,
        docs_by_id: dict[str, int] | None = None,
    ) -> None:
        self.dag = dag or CausalDAG.load()
        self.rules = rules or SchoolRules.load()
        self.graphrag = graphrag  # optional — offline mode skips Step 1
        self.docs_by_id = docs_by_id or _load_docs_index()

    def _attach_text_excerpts(
        self,
        paths: list[CausalPath],
        evidence_map: SchoolEvidence,
        query: CausalQuery,
        max_per_path: int = 3,
    ) -> None:
        """For each path, pick up to N chunk excerpts from variables on the
        path's nodes, fetched live from the Query API."""
        if self.graphrag is None or not evidence_map.var_chunk_ids:
            return
        for path in paths:
            chunk_pool: list[str] = []
            seen: set[str] = set()
            for node in path.nodes:
                ids = evidence_map.var_chunk_ids.get(node, [])
                for cid in ids:
                    if cid not in seen:
                        seen.add(cid)
                        chunk_pool.append(cid)
                    if len(chunk_pool) >= max_per_path:
                        break
                if len(chunk_pool) >= max_per_path:
                    break
            if not chunk_pool:
                continue
            try:
                chunks = self.graphrag.fetch_chunks(query.school, chunk_pool[:max_per_path])
                path.text_excerpts = [c["excerpt"] for c in chunks if c.get("excerpt")]
            except Exception:
                path.text_excerpts = []

    def _gather_graphrag(self, query: CausalQuery) -> GraphRAGResult | None:
        """One narrow GraphRAG call per high-relevance variable; union the
        entities (dedup by name) and relations. Falls back to a single
        broad query if there are no 4⭐+ vars for this school.

        Also passes a `target` hint to /query so target-relevant chunks
        get a score boost. Maps CausalQuery.target_asset to hindcast's
        target taxonomy (XAU / USD_JPY / etc.).
        """
        if self.graphrag is None:
            return None

        # Map CausalQuery target_asset → hindcast target hint for /query.
        # The hint biases (not filters) chunk retrieval toward
        # target-relevant material.
        target_hint = _asset_to_target_hint(query.target_asset)

        starred = [
            v
            for v in self.dag.variables.values()
            if v.school_relevance.get(query.school, 0) >= 4 and v.search_terms
        ]
        if not starred:
            try:
                return self.graphrag.query(
                    school=query.school,
                    query=f"{query.school} school analysis of {query.target_asset} {query.horizon}",
                    target=target_hint,
                )
            except Exception:
                return None

        seen_names: set[str] = set()
        merged_entities: list[dict] = []
        merged_relations: list[dict] = []
        seen_rel = set()
        for var in starred:
            q_text = " ".join(var.search_terms[:4])
            try:
                r = self.graphrag.query(
                    school=query.school, query=q_text, target=target_hint
                )
            except Exception:
                continue
            for e in r.entities:
                name = e.get("name")
                if name and name not in seen_names:
                    seen_names.add(name)
                    merged_entities.append(e)
            for rel in r.relations:
                key = (rel.get("source"), rel.get("target"), rel.get("type"))
                if key not in seen_rel:
                    seen_rel.add(key)
                    merged_relations.append(rel)

        # pboc_school augmentation: for China-linked targets, pull
        # supplementary evidence from the 5th subgraph (PBoC policy docs +
        # Chinese macro news). This subgraph is NOT a reasoning agent — it
        # only adds policy-grounded entities/relations for USD/CNH (primary)
        # and copper/oil (China demand side). Doesn't touch the 4-school DAG.
        if target_hint in ("USD_CNH", "LME_COPPER", "WTI"):
            try:
                pboc = self.graphrag.query(
                    school="pboc_school",
                    query=f"中国 货币政策 人民币汇率 {query.target_asset}",
                    target=target_hint,
                )
                for e in pboc.entities:
                    name = e.get("name")
                    if name and name not in seen_names:
                        seen_names.add(name)
                        merged_entities.append(e)
                for rel in pboc.relations:
                    key = (rel.get("source"), rel.get("target"), rel.get("type"))
                    if key not in seen_rel:
                        seen_rel.add(key)
                        merged_relations.append(rel)
            except Exception:
                pass

        # Augment with the school's complete CONTRADICTS set + type/chunk
        # maps. Multi-query misses concept-concept contradictions that
        # don't live near any structural variable's search_terms.
        try:
            contras = self.graphrag.fetch_contradicts(query.school)
            ent_types = contras.get("entity_types", {}) or {}
            ent_chunks = contras.get("entity_chunk_counts", {}) or {}
            existing_names = {e.get("name") for e in merged_entities}
            for name, t in ent_types.items():
                if name in existing_names:
                    continue
                count = ent_chunks.get(name, 0)
                # Use entity-scoped placeholder chunk IDs so they union
                # correctly without overlapping real chunks.
                placeholder_ids = [f"_aux_{name}_{i}" for i in range(min(count, 100))]
                merged_entities.append(
                    {
                        "id": _slugify_for_aux(name),
                        "name": name,
                        "type": t,
                        "school": query.school,
                        "description": "",
                        "chunk_ids": placeholder_ids,
                    }
                )
                existing_names.add(name)
            for c in contras.get("contradicts_raw", []) or []:
                key = (c.get("source"), c.get("target"), "CONTRADICTS")
                if key in seen_rel:
                    continue
                seen_rel.add(key)
                merged_relations.append(
                    {
                        "source": c.get("source", ""),
                        "target": c.get("target", ""),
                        "type": "CONTRADICTS",
                        "context": c.get("context", ""),
                    }
                )
        except Exception:
            pass

        return GraphRAGResult(
            school=query.school,
            answer="",
            entities=merged_entities,
            relations=merged_relations,
        )

    def retrieve(
        self,
        query: CausalQuery,
        target_direction: str = "up",
        debug: bool = False,
    ) -> tuple[CausalEvidence, RetrievalDebug | None]:
        # Step 1: GraphRAG subgraph recall — one narrow query per starred
        # variable, then union the returned entities. This avoids the
        # token-overlap collapse where a single long query gets dominated
        # by the school name token.
        graphrag_result = self._gather_graphrag(query) if self.graphrag is not None else None

        # W2: turn GraphRAG result into structured per-variable evidence.
        evidence_map = compute_evidence(graphrag_result, self.dag)

        # Step 2: DAG path enumeration. Source candidates are
        # significant-by-magnitude variables UNION GraphRAG-evidenced ones.
        sig_ids = set(self.dag.significant_variables(query.structural_state))
        evidenced_ids = {v for v, s in evidence_map.var_scores.items() if s > 0}
        source_ids = sorted(sig_ids | evidenced_ids)
        target_id = _target_node_id(query.target_asset, query.horizon)
        raw_paths = self.dag.enumerate_paths(
            source_ids=source_ids,
            target_id=target_id,
            school=query.school,
        )

        # Step 3: hard constraint filter.
        report = apply_hard_constraints(
            raw_paths, query, self.dag, self.rules, target_direction=target_direction
        )

        # Step 4: soft constraint rerank — S5 pulls in GraphRAG evidence.
        scored: list[tuple[CausalPath, float]] = []
        for path in report.kept:
            s = score_soft(
                path, query, self.dag, self.docs_by_id, self.rules,
                var_evidence=evidence_map.var_scores or None,
            )
            path.raw_score = s
            scored.append((path, s))
        scored.sort(key=lambda x: x[1], reverse=True)

        # Step 5: forced injection + packaging.
        supports = [p for p, _ in scored[: query.top_k]]
        supports = _ensure_starred_coverage(
            supports, scored, self.dag, query, self.rules.forced_min_starred
        )
        contradicts = _build_contradicts(query, self.dag, self.rules.forced_min_contradicts)

        # W2-1: attach text_excerpts to each support path from chunks the
        # GraphRAG indexed for this school. Avoids hallucinated quotations
        # in the downstream agent prompt.
        self._attach_text_excerpts(supports, evidence_map, query)

        # W2-2: union school default docs into each path's cited_docs.
        # Many universal edges have empty cited_docs; without this 4
        # schools end up with overlapping doc lists. school_default_docs
        # are static per-school doc IDs (e.g., austrian → Mises/Hayek/Rothbard).
        default_docs = self.dag.school_default_docs.get(query.school, [])
        for p in supports:
            existing = set(p.cited_docs)
            for d in default_docs:
                if d not in existing:
                    p.cited_docs.append(d)
                    existing.add(d)

        evidence = CausalEvidence(
            supports=supports,
            contradicts=contradicts,
            structural_top_signals=_dedup([n for p in supports for n in p.nodes if n in self.dag.variables])[:5],
            historical_precedents=_dedup([c for p in supports for c in p.evidence_cases])[:5],
            is_counterfactual=(query.mode == "counterfactual"),
            provenance={
                "school": query.school,
                "query_hash": _hash_query(query),
                "retrieved_at": time.time(),
                "graphrag_used": graphrag_result is not None,
                "evidence_vars_hit": len(evidence_map.var_scores),
            },
            graphrag_var_evidence=dict(evidence_map.var_scores),
            graphrag_contradicts=[
                {"source": s, "target": t, "context": ctx}
                for s, t, ctx in evidence_map.contradicts_pairs[:10]
            ],
        )

        dbg = (
            RetrievalDebug(
                raw_paths=raw_paths,
                validation=report,
                scored=scored,
                graphrag=graphrag_result,
                school_evidence=evidence_map,
            )
            if debug
            else None
        )
        return evidence, dbg


# ───────────────────────── helpers ──────────────────────────


def _target_node_id(asset: str, horizon: str) -> str:
    safe = asset.replace("/", "_")
    return f"path__{safe}__{horizon}"


_ASSET_TO_TARGET = {
    "XAU/USD": "XAU",
    "USD/JPY": "USD_JPY",
    "USD/CNH": "USD_CNH",
    "US_10Y": "US_10Y",
    "US_2Y": "US_2Y",
    "FED_FUNDS_RATE": "FED_FUNDS_RATE",
    "WTI": "WTI",
    "BRENT": "WTI",
    "COPPER": "LME_COPPER",
    "LME_COPPER": "LME_COPPER",
}


def _asset_to_target_hint(asset: str) -> str | None:
    """Map CausalQuery.target_asset → hindcast target taxonomy used by
    chunk-tagger. Returns None if no mapping exists (= no boost applied)."""
    return _ASSET_TO_TARGET.get(asset)


def _format_graphrag_query(query: CausalQuery, direction: str, dag: "CausalDAG | None" = None) -> str:
    """Build a query string that's rich in retrieval tokens.

    The Query API's retrieval is substring-based, so we must include the
    actual vocabulary the corpus uses (search_terms on each variable). Pull
    seed terms from variables that are 4-5⭐ relevant to this school AND
    appear in the structural_state input. Limit total terms to keep the
    query focused.
    """
    seed_terms: list[str] = []
    if dag is not None:
        for var_id, value in query.structural_state.items():
            var = dag.variables.get(var_id)
            if var is None:
                continue
            stars = var.school_relevance.get(query.school, 0)
            if stars < 4:
                continue
            for t in var.search_terms[:2]:  # top 2 terms per var
                seed_terms.append(t)
    seed_blob = ", ".join(seed_terms[:12])
    return (
        f"{query.school} school analysis of {query.target_asset} {query.horizon} {direction}. "
        f"Key concepts: {seed_blob}."
    )


def _hash_query(query: CausalQuery) -> str:
    blob = json.dumps(query.model_dump(), sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()[:12]


def _dedup(xs: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for x in xs:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def _ensure_starred_coverage(
    supports: list[CausalPath],
    scored: list[tuple[CausalPath, float]],
    dag: CausalDAG,
    query: CausalQuery,
    min_starred: int,
) -> list[CausalPath]:
    """F1: ensure ≥ min_starred 4⭐+ variables are represented in supports."""
    starred_seen: set[str] = set()
    for path in supports:
        for node in path.nodes:
            var = dag.variables.get(node)
            if var and var.school_relevance.get(query.school, 0) >= 4:
                starred_seen.add(node)
    if len(starred_seen) >= min_starred:
        return supports

    pool = [p for p, _ in scored if p not in supports]
    for candidate in pool:
        new_starred = {
            n
            for n in candidate.nodes
            if (var := dag.variables.get(n))
            and var.school_relevance.get(query.school, 0) >= 4
            and n not in starred_seen
        }
        if new_starred:
            supports.append(candidate)
            starred_seen |= new_starred
        if len(starred_seen) >= min_starred:
            break
    return supports


def _build_contradicts(
    query: CausalQuery, dag: CausalDAG, min_n: int
) -> list[CausalPath]:
    """F2: for each rival school, enumerate ≥ 1 path that arrives at the
    SAME target but uses an edge with opposite aggregate sign."""
    rivals = [s for s in ["austrian", "monetarist", "keynesian", "rational_expectations"] if s != query.school]
    target_id = _target_node_id(query.target_asset, query.horizon)
    out: list[CausalPath] = []
    for rival in rivals:
        source_ids = dag.significant_variables(query.structural_state)
        rival_paths = dag.enumerate_paths(source_ids, target_id, school=rival)
        for path in rival_paths:
            path.school = rival  # type: ignore[assignment]
            out.append(path)
            break  # one per rival school is enough
        if len(out) >= min_n:
            break
    return out


def _slugify_for_aux(name: str) -> str:
    import re

    s = re.sub(r"[^\w\s-]", "", name.strip().lower())
    s = re.sub(r"\s+", "_", s)
    return f"aux_{s[:50] or 'anon'}"


def _load_docs_index() -> dict[str, int]:
    """Lazy mini-index from causal_dag.json (optional 'documents' section).

    Returns {doc_id: year}; empty dict if absent."""
    path = DATA_DIR / "causal_dag.json"
    if not path.exists():
        return {}
    blob = json.loads(path.read_text())
    return {d["id"]: d["year"] for d in blob.get("documents", [])}
