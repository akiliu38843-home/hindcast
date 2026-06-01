"""Translate a GraphRAGResult into structured per-variable evidence scores.

Used by `retriever.py` to (a) boost source_id ranking in Step 2 and (b) add
the S5 soft constraint in Step 4. The intent: if the school's literature
never mentions CBI, a path rooted at B1 should rank lower than one rooted
at A2 (which the literature DOES mention). This is what makes the
GraphRAG → CausalRAG connection load-bearing rather than decorative.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field

from .causal_dag import CausalDAG
from .contradicts_filter import filter_pairs
from .graphrag_client import GraphRAGResult
from .schemas import StructuralVariable


@dataclass
class SchoolEvidence:
    """Per-variable evidence aggregated from GraphRAG results.

    `score[var_id]` is in [0, 1] and grows with unique-chunk coverage —
    invariant to whether fragmented entity names got merged. Two regimes:
        0          = literature doesn't mention any alias
        0.5 → 1.0  = monotone in # of distinct chunks the matched
                     entities collectively appear in

    The chunk-dominant design is deliberate: after the normalization step
    consolidates "ABCT" + "Austrian Business Cycle Theory" + "Austrian
    Business Cycle Theory." into one node, n_hits drops but chunk coverage
    (which was unioned) stays the same. Anchoring on chunks keeps the
    score stable under normalization.
    """

    var_scores: dict[str, float] = field(default_factory=dict)
    var_hits: dict[str, list[str]] = field(default_factory=dict)  # var_id → matching entity names
    var_chunks: dict[str, int] = field(default_factory=dict)  # var_id → # unique chunks covered
    var_chunk_ids: dict[str, list[str]] = field(default_factory=dict)  # var_id → chunk_ids (real, not aux)
    contradicts_pairs: list[tuple[str, str, str]] = field(default_factory=list)  # (source, target, context)

    def get(self, var_id: str, default: float = 0.0) -> float:
        return self.var_scores.get(var_id, default)


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def compute_evidence(graphrag: GraphRAGResult | None, dag: CausalDAG) -> SchoolEvidence:
    """Walk all entities; for each, check if any var.search_terms appears as
    a substring of the entity name. Aggregate per-variable hits + chunk
    coverage; collapse to [0,1] score."""
    ev = SchoolEvidence()
    if graphrag is None:
        return ev

    by_var: dict[str, set[str]] = defaultdict(set)
    chunk_coverage: dict[str, set[str]] = defaultdict(set)

    for entity in graphrag.entities:
        ename = _norm(entity.get("name", ""))
        if not ename:
            continue
        chunks = entity.get("chunk_ids", []) or []
        for var in dag.variables.values():
            for term in var.search_terms:
                if term and term.lower() in ename:
                    by_var[var.id].add(entity.get("name", ""))
                    for c in chunks:
                        chunk_coverage[var.id].add(c)
                    break

    for var_id, names in by_var.items():
        n_chunks = len(chunk_coverage[var_id])
        if n_chunks == 0:
            score = 0.0
        else:
            # Saturating linear: 1 chunk → 0.50, each extra chunk +0.10,
            # capped at 1.0. So 6 chunks of evidence saturates.
            score = min(1.0, 0.5 + (n_chunks - 1) * 0.1)
        ev.var_scores[var_id] = score
        ev.var_hits[var_id] = sorted(names)
        ev.var_chunks[var_id] = n_chunks
        # Keep only real chunk ids (drop _aux_* placeholders so text fetch
        # doesn't try to look them up).
        real_chunks = [c for c in chunk_coverage[var_id] if not c.startswith("_aux_")]
        ev.var_chunk_ids[var_id] = sorted(real_chunks)

    # Surface CONTRADICTS relations — first apply the heuristic filter so
    # noise pairs ('consumers ⊥ capitalist-entrepreneurs') don't leak into
    # the agent-facing evidence bundle. See contradicts_filter.py for
    # rules. Drops ~75% of pairs in practice; the survivors are
    # theory-grade contradictions.
    raw_pairs = [
        (rel.get("source", ""), rel.get("target", ""), (rel.get("context") or "")[:300])
        for rel in graphrag.relations
        if (rel.get("type") or "").upper() == "CONTRADICTS"
    ]
    ent_type = {e.get("name", ""): e.get("type", "") for e in graphrag.entities}
    ent_chunks = {
        e.get("name", ""): len(e.get("chunk_ids", []) or []) for e in graphrag.entities
    }
    ev.contradicts_pairs = filter_pairs(raw_pairs, ent_type, ent_chunks)

    return ev
