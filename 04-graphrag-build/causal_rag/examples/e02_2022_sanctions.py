"""End-to-end example — 4 schools head-to-head on 2022 SWIFT sanctions.

Used to validate test T6 (4-school divergence). Each school is run
independently against the same structural snapshot; the resulting
support-path node sets should have Jaccard < 0.6 pairwise.

Run from repo root:
    python -m causal_rag.examples.e02_2022_sanctions
"""

from __future__ import annotations

from itertools import combinations

from ..retriever import CausalRetriever
from ..schemas import CausalQuery, School

SCHOOLS: list[School] = ["austrian", "monetarist", "keynesian", "rational_expectations"]


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / max(len(a | b), 1)


def main() -> None:
    retriever = CausalRetriever()
    case = retriever.dag.history_cases["2022_swift_sanctions"]

    results: dict[str, set[str]] = {}
    for school in SCHOOLS:
        query = CausalQuery(
            school=school,
            structural_state=case.structural_snapshot,
            target_asset="XAU/USD",
            horizon="T+5",
            mode="steady_state",
            top_k=5,
        )
        evidence, _ = retriever.retrieve(query, target_direction="up")
        nodes = {n for p in evidence.supports for n in p.nodes}
        results[school] = nodes
        print(f"[{school:>22}] support_nodes = {sorted(nodes)}")

    print("\nPairwise Jaccard (≤ 0.6 means schools diverge enough):")
    for a, b in combinations(SCHOOLS, 2):
        j = jaccard(results[a], results[b])
        flag = "✅" if j < 0.6 else "⚠"
        print(f"  {flag} {a} ↔ {b}: {j:.2f}")


if __name__ == "__main__":
    main()
