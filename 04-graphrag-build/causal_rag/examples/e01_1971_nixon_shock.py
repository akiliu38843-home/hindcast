"""End-to-end example — Austrian agent on the 1971 Nixon Shock backtest.

This is the W3 hard-gate scenario: we ask CausalRAG to retrieve evidence
for "XAU/USD T+5 up" using the 1971 structural snapshot, in steady-state
mode. The expected output: paths centered on `m_credit_loss` driven by
A2 / B1, anchored by HistoryCase `1971_nixon_shock`.

Run from repo root:
    python -m causal_rag.examples.e01_1971_nixon_shock
"""

from __future__ import annotations

import json

from ..retriever import CausalRetriever
from ..schemas import CausalQuery


def main() -> None:
    retriever = CausalRetriever()
    case = retriever.dag.history_cases["1971_nixon_shock"]

    query = CausalQuery(
        school="austrian",
        structural_state=case.structural_snapshot,
        target_asset="XAU/USD",
        horizon="T+5",
        mode="steady_state",
        top_k=5,
    )
    evidence, debug = retriever.retrieve(query, target_direction="up", debug=True)

    print("=" * 64)
    print(f"School:                {query.school}")
    print(f"Mode:                  {query.mode}")
    print(f"Target:                {query.target_asset} {query.horizon}")
    print(f"Raw paths enumerated:  {len(debug.raw_paths)}")
    print(f"After hard filters:    {len(debug.validation.kept)}")
    print(f"Dropped reasons:       {[r for _, r in debug.validation.dropped]}")
    print(f"Support paths (top-K): {len(evidence.supports)}")
    print(f"Contradicts paths:     {len(evidence.contradicts)}")
    print("-" * 64)
    print("structural_top_signals:", evidence.structural_top_signals)
    print("historical_precedents: ", evidence.historical_precedents)
    print("-" * 64)
    for i, path in enumerate(evidence.supports, 1):
        print(f"[{i}] {'→'.join(path.nodes)}  ({path.aggregate_sign})  score={path.raw_score:.3f}")
        print(f"     cases: {path.evidence_cases}")
    print("-" * 64)
    print("verdict_skeleton =", json.dumps({
        "school": query.school,
        "as_of": case.date,
        "asset": query.target_asset,
        "horizon": query.horizon,
        "top_signals": evidence.structural_top_signals,
        "historical_precedents": evidence.historical_precedents,
        "is_counterfactual": evidence.is_counterfactual,
    }, indent=2))


if __name__ == "__main__":
    main()
