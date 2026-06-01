"""W2 integration showcase — side-by-side CausalRAG with vs without GraphRAG.

Demonstrates that the GraphRAG wiring is load-bearing: same query, but
attaching a GraphRAGClient reshuffles support-path ranking based on which
variables the school's literature actually discusses.

Prerequisites: Query API running on :8001 with at least austrian indexed:
    NO_PROXY='*' ./venv/bin/uvicorn graphrag_local.query_api:app \\
        --host 127.0.0.1 --port 8001

Run:
    NO_PROXY='*' ./venv/bin/python -m causal_rag.examples.e03_w2_comparison
"""

from __future__ import annotations

import os

os.environ.setdefault("NO_PROXY", "*")

from ..graphrag_client import GraphRAGClient
from ..retriever import CausalRetriever
from ..schemas import CausalQuery


def main() -> None:
    case_id = "1971_nixon_shock"
    school = "austrian"

    r_solo = CausalRetriever()
    case = r_solo.dag.history_cases[case_id]
    q = CausalQuery(
        school=school,
        structural_state=case.structural_snapshot,
        target_asset="XAU/USD",
        horizon="T+5",
    )
    ev_solo, dbg_solo = r_solo.retrieve(q, debug=True)

    client = GraphRAGClient(endpoint="http://127.0.0.1:8001", timeout=30)
    if not client.healthcheck():
        print("⚠  Query API not running on :8001 — start uvicorn first.")
        return

    r_full = CausalRetriever(graphrag=client)
    ev_full, dbg_full = r_full.retrieve(q, debug=True)

    score_solo = {tuple(p.nodes): p.raw_score for p, _ in dbg_solo.scored}
    score_full = {tuple(p.nodes): p.raw_score for p, _ in dbg_full.scored}

    print(f"=== W2 comparison: {school} agent, {case_id}, T+5 ===\n")
    print(f"GraphRAG var evidence: {ev_full.graphrag_var_evidence}\n")

    header = f"{'path':50s} | {'DAG-only':>9s} | {'+GraphRAG':>10s} | Δ"
    print(header)
    print("-" * len(header))
    paths = sorted(set(score_solo) | set(score_full))
    for nodes in paths:
        a = score_solo.get(nodes)
        b = score_full.get(nodes)
        if a is not None and b is not None:
            delta = f"{b - a:+.3f}"
        elif b is not None:
            delta = "(new)"
        else:
            delta = "(gone)"
        a_s = f"{a:.3f}" if a is not None else "-"
        b_s = f"{b:.3f}" if b is not None else "-"
        print(f"{'→'.join(nodes):50s} | {a_s:>9s} | {b_s:>10s} | {delta}")

    print()
    print("=== Final supports ranking (with GraphRAG) ===")
    for i, p in enumerate(ev_full.supports[:5], 1):
        print(f"  {i}. {'→'.join(p.nodes)}  score={p.raw_score:.3f}  cases={p.evidence_cases}")

    print()
    print(f"=== GraphRAG-surfaced CONTRADICTS pairs ({len(ev_full.graphrag_contradicts)}) ===")
    seen: set[tuple[str, str]] = set()
    for c in ev_full.graphrag_contradicts:
        key = (c["source"], c["target"])
        if key in seen:
            continue
        seen.add(key)
        print(f"  {c['source'][:40]:40s} ⊥ {c['target'][:40]}")

    print()
    print(f"top_signals (after rerank): {ev_full.structural_top_signals}")
    print(f"historical_precedents:      {ev_full.historical_precedents}")


if __name__ == "__main__":
    main()
