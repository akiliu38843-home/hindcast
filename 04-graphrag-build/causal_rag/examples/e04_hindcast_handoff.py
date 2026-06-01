"""W2 handoff demo — what hindcast main project sees after `HINDCAST_USE_RAG=1`.

Runs the 4 schools against 2022 sanctions snapshot and prints the
CausalEvidence as it would be consumed by hindcast/src/hindcast/rag.py.
Useful for spot-checking text_excerpts quality + cited_docs divergence
before flipping the integration flag.

Prereq: Query API on :8001.

Run:
    NO_PROXY='*' ./venv/bin/python -m causal_rag.examples.e04_hindcast_handoff
"""

from __future__ import annotations

import os
from itertools import combinations

os.environ.setdefault("NO_PROXY", "*")

from ..graphrag_client import GraphRAGClient
from ..retriever import CausalRetriever
from ..schemas import CausalQuery

SCHOOLS = ["austrian", "monetarist", "keynesian", "rational_expectations"]


def main() -> None:
    client = GraphRAGClient(endpoint="http://127.0.0.1:8001", timeout=30)
    if not client.healthcheck():
        print("⚠  Query API not running on :8001")
        return

    r = CausalRetriever(graphrag=client)
    case = r.dag.history_cases["2022_swift_sanctions"]
    print(f"== Hindcast handoff demo == case={case.id} target=XAU/USD T+5\n")

    per_school_docs: dict[str, set[str]] = {}
    for school in SCHOOLS:
        q = CausalQuery(
            school=school, structural_state=case.structural_snapshot,
            target_asset="XAU/USD", horizon="T+5",
        )
        ev, _ = r.retrieve(q)
        docs_set: set[str] = set()
        for p in ev.supports:
            docs_set |= set(p.cited_docs)
        per_school_docs[school] = docs_set

        print(f"── {school} ──")
        print(f"  top_signals       : {ev.structural_top_signals}")
        print(f"  precedents        : {ev.historical_precedents}")
        print(f"  cited_docs (union): {sorted(docs_set)}")
        print(f"  supports ({len(ev.supports)} paths):")
        for i, p in enumerate(ev.supports[:3], 1):
            print(f"    [{i}] {'→'.join(p.nodes)}  ({p.aggregate_sign}, score={p.raw_score:.2f})")
            if p.text_excerpts:
                print(f"        excerpt: {p.text_excerpts[0][:160]}…")
            else:
                print(f"        (no text_excerpts — chunks were auxiliary placeholders)")
        contras_n = len([c for c in ev.graphrag_contradicts])
        print(f"  graphrag_contradicts: {contras_n} filtered pairs")
        print()

    print("── Jaccard matrix (hindcast contract: < 0.5) ──")
    for a, b in combinations(SCHOOLS, 2):
        A = per_school_docs[a]
        B = per_school_docs[b]
        j = len(A & B) / max(len(A | B), 1)
        flag = "✓" if j < 0.5 else "⚠"
        print(f"  {flag} {a:25s} ↔ {b:25s}  Jaccard = {j:.2f}")


if __name__ == "__main__":
    main()
