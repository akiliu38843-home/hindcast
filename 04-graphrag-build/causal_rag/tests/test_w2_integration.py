"""W2 integration tests — verify GraphRAG evidence actually influences
CausalRAG path scoring (load-bearing wiring, not decorative).

These tests require the Query API to be running with the monetarist or
austrian index loaded. Skip if unreachable.

    NO_PROXY='*' pytest causal_rag/tests/test_w2_integration.py
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("NO_PROXY", "*")

from causal_rag.graphrag_client import GraphRAGClient
from causal_rag.retriever import CausalRetriever
from causal_rag.schemas import CausalQuery
from causal_rag.school_evidence import compute_evidence


def _client_or_skip() -> GraphRAGClient:
    c = GraphRAGClient(endpoint="http://127.0.0.1:8001", timeout=15)
    if not c.healthcheck():
        pytest.skip("Query API not running on :8001")
    return c


def _q(school: str, case_id: str) -> tuple[CausalQuery, CausalRetriever]:
    r = CausalRetriever()
    case = r.dag.history_cases[case_id]
    q = CausalQuery(
        school=school,
        structural_state=case.structural_snapshot,
        target_asset="XAU/USD",
        horizon="T+5",
    )
    return q, r


def test_evidence_nonempty_for_indexed_school():
    """Multi-query should populate var_evidence for any indexed school."""
    client = _client_or_skip()
    r = CausalRetriever(graphrag=client)
    case = r.dag.history_cases["1971_nixon_shock"]
    q = CausalQuery(
        school="austrian", structural_state=case.structural_snapshot,
        target_asset="XAU/USD", horizon="T+5",
    )
    ev, _ = r.retrieve(q)
    # Austrian corpus discusses CBI / reserve currency at minimum, so we
    # expect at least one var to have evidence.
    assert ev.graphrag_var_evidence, "GraphRAG should surface ≥ 1 variable in evidence"
    assert any(v > 0 for v in ev.graphrag_var_evidence.values())


def test_score_changes_when_graphrag_attached():
    """For at least one path, raw_score should rise when GraphRAG is
    attached vs DAG-only — that's the test that wiring is load-bearing."""
    client = _client_or_skip()
    q, r_solo = _q("austrian", "1971_nixon_shock")
    ev_solo, dbg_solo = r_solo.retrieve(q, debug=True)

    r_full = CausalRetriever(graphrag=client)
    ev_full, dbg_full = r_full.retrieve(q, debug=True)

    score_solo = {tuple(p.nodes): p.raw_score for p, _ in dbg_solo.scored}
    score_full = {tuple(p.nodes): p.raw_score for p, _ in dbg_full.scored}

    common = set(score_solo) & set(score_full)
    assert common, "should have at least one shared path between modes"
    boosted = [p for p in common if score_full[p] > score_solo[p] + 1e-6]
    assert boosted, (
        f"no path benefited from GraphRAG; evidence_map={ev_full.graphrag_var_evidence}; "
        f"this suggests the s5 weight or evidence aggregation is broken"
    )


def test_contradicts_pairs_surfaced():
    """GraphRAG CONTRADICTS relations should land in evidence.graphrag_contradicts."""
    client = _client_or_skip()
    r = CausalRetriever(graphrag=client)
    case = r.dag.history_cases["1971_nixon_shock"]
    q = CausalQuery(
        school="austrian", structural_state=case.structural_snapshot,
        target_asset="XAU/USD", horizon="T+5",
    )
    ev, _ = r.retrieve(q)
    # Austrian corpus has CONTRADICTS edges (ABCT vs others), so we expect ≥ 1.
    assert ev.graphrag_contradicts, "expected ≥ 1 CONTRADICTS pair from austrian corpus"
    for c in ev.graphrag_contradicts:
        assert {"source", "target", "context"} <= set(c.keys())


def test_no_graphrag_path_still_works():
    """Without a GraphRAG client, retrieval still returns a valid evidence
    bundle (var_evidence empty but other fields present)."""
    q, r = _q("austrian", "1971_nixon_shock")
    ev, _ = r.retrieve(q)
    assert isinstance(ev.graphrag_var_evidence, dict)
    assert ev.graphrag_var_evidence == {}
    assert ev.graphrag_contradicts == []
    assert ev.supports  # DAG-only still produces supports


def test_evidence_provenance_recorded():
    client = _client_or_skip()
    r = CausalRetriever(graphrag=client)
    case = r.dag.history_cases["1971_nixon_shock"]
    q = CausalQuery(
        school="austrian", structural_state=case.structural_snapshot,
        target_asset="XAU/USD", horizon="T+5",
    )
    ev, _ = r.retrieve(q)
    assert ev.provenance.get("graphrag_used") is True
    assert ev.provenance.get("evidence_vars_hit", 0) >= 1
