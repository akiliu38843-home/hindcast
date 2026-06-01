"""Diagnostic — does CausalRAG produce good evidence for hindcast's 8 backtest cases?

For each (case × school × horizon) tuple, run CausalRAG with no LLM and
dump:
  - # support paths
  - top_signals (which structural variables surfaced)
  - cited_docs union
  - # text_excerpts populated
  - # graphrag_contradicts surfaced
  - which hard-constraint dropped the most paths

The hindcast project's 8 backtest cases are listed in 00-README.md §"v0.5
W3 hard gate". Map each to a history_cases.json id:

    1971 Nixon            → 1971_nixon_shock
    1973 Oil Embargo      → 1973_oil_crisis
    1979 Volcker          → 1979_volcker_shock        (added in W3-A)
    1992 ERM              → 1992_erm_crisis           (added in W3-A)
    2008 Lehman           → 2008_lehman_qe
    2018 Trade War        → 2018_us_china_trade
    2020 COVID            → 2020_covid_qe_infinity    (added in W3-A)
    2022 Russia           → 2022_swift_sanctions

The 3 hindcast failure points (1992 / 2018 T+5 / 2020 T+5) should now have
non-trivial supports — that's the test for whether the W3-A history-case
expansion did its job.

Prereq: Query API on :8001.

Run:
    NO_PROXY='*' ./venv/bin/python -m causal_rag.examples.e05_diagnostic_8cases
"""

from __future__ import annotations

import os
from collections import Counter

os.environ.setdefault("NO_PROXY", "*")

from ..graphrag_client import GraphRAGClient
from ..retriever import CausalRetriever
from ..schemas import CausalQuery

CASES_8 = [
    "1971_nixon_shock",
    "1973_oil_crisis",
    "1979_volcker_shock",
    "1992_erm_crisis",
    "2008_lehman_qe",
    "2018_us_china_trade",
    "2020_covid_qe_infinity",
    "2022_swift_sanctions",
]
SCHOOLS = ["austrian", "monetarist", "keynesian", "rational_expectations"]
HORIZONS = ["T+5", "T+20"]

# hindcast's 3 known failure points — flag them in the report
HINDCAST_FAILED = {
    ("1992_erm_crisis", "T+5"),
    ("1992_erm_crisis", "T+20"),
    ("2018_us_china_trade", "T+5"),
    ("2020_covid_qe_infinity", "T+5"),
}


def _diagnose_one(retriever: CausalRetriever, case_id: str, school: str, horizon: str) -> dict:
    case = retriever.dag.history_cases[case_id]
    q = CausalQuery(
        school=school,
        structural_state=case.structural_snapshot,
        target_asset="XAU/USD",
        horizon=horizon,
    )
    ev, dbg = retriever.retrieve(q, debug=True)
    drop_counts = Counter(reason for _, reason in dbg.validation.dropped)
    excerpts_n = sum(1 for p in ev.supports if p.text_excerpts)
    return {
        "raw_paths": len(dbg.raw_paths),
        "kept": len(dbg.validation.kept),
        "supports": len(ev.supports),
        "top_drop_reason": drop_counts.most_common(1)[0][0] if drop_counts else "—",
        "top_signals": ev.structural_top_signals,
        "cited_docs_n": len(set(d for p in ev.supports for d in p.cited_docs)),
        "excerpts_n": excerpts_n,
        "contradicts_n": len(ev.graphrag_contradicts),
    }


def main() -> None:
    client = GraphRAGClient(endpoint="http://127.0.0.1:8001", timeout=30)
    if not client.healthcheck():
        print("⚠  Query API not running on :8001")
        return

    r = CausalRetriever(graphrag=client)

    print(f"{'case':28s} {'school':22s} {'h':4s} {'sup':>4s} {'kept':>5s} {'raw':>4s} {'sigs':>5s} {'docs':>5s} {'exc':>4s} {'ctr':>4s} drop_reason  flag")
    print("─" * 130)

    weak: list[tuple[str, str, str]] = []
    for case in CASES_8:
        for school in SCHOOLS:
            for h in HORIZONS:
                d = _diagnose_one(r, case, school, h)
                flag = "❌ hindcast-FAIL" if (case, h) in HINDCAST_FAILED else ""
                weak_flag = " ⚠️ weak" if d["supports"] < 2 else ""
                if d["supports"] < 2:
                    weak.append((case, school, h))
                print(
                    f"{case:28s} {school:22s} {h:4s} "
                    f"{d['supports']:>4d} {d['kept']:>5d} {d['raw_paths']:>4d} "
                    f"{len(d['top_signals']):>5d} {d['cited_docs_n']:>5d} {d['excerpts_n']:>4d} {d['contradicts_n']:>4d}  "
                    f"{d['top_drop_reason']:<22s} {flag}{weak_flag}"
                )
        print()

    print("─" * 130)
    print(f"\nDiagnostic summary:")
    print(f"  Total (case × school × horizon): {len(CASES_8) * len(SCHOOLS) * len(HORIZONS)}")
    print(f"  Weak (< 2 supports): {len(weak)}")
    if weak:
        for c, s, h in weak[:15]:
            print(f"    {c:28s} {s:22s} {h}")
        if len(weak) > 15:
            print(f"    ... +{len(weak) - 15} more")

    print(f"\n  Hindcast failure points (per 00-README): ")
    for case, h in sorted(HINDCAST_FAILED):
        coverage = [
            (school, _diagnose_one(r, case, school, h)["supports"])
            for school in SCHOOLS
        ]
        avg_sup = sum(s for _, s in coverage) / len(coverage)
        print(f"    {case:28s} {h:4s}  avg supports across 4 schools = {avg_sup:.1f}")


if __name__ == "__main__":
    main()
