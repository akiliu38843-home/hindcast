"""W2-3 acceptance: 4 schools' cited_docs must diverge with Jaccard < 0.5.

This is the explicit hindcast contract — see 00-README.md §"协作接口":
    "4 学派必须拿到**显著不同**的 cited_docs（Jaccard < 0.5）"

Requires Query API running on :8001 with the 4 indices loaded.
"""

from __future__ import annotations

import os
from itertools import combinations

import pytest

os.environ.setdefault("NO_PROXY", "*")

from causal_rag.graphrag_client import GraphRAGClient
from causal_rag.retriever import CausalRetriever
from causal_rag.schemas import CausalQuery

SCHOOLS = ["austrian", "monetarist", "keynesian", "rational_expectations"]


def _client_or_skip() -> GraphRAGClient:
    c = GraphRAGClient(endpoint="http://127.0.0.1:8001", timeout=15)
    if not c.healthcheck():
        pytest.skip("Query API not running on :8001")
    return c


@pytest.fixture(scope="module")
def per_school_docs() -> dict[str, set[str]]:
    """Run each school's retrieve once for 2022 case and collect cited_docs union."""
    client = _client_or_skip()
    r = CausalRetriever(graphrag=client)
    case = r.dag.history_cases["2022_swift_sanctions"]
    out: dict[str, set[str]] = {}
    for school in SCHOOLS:
        q = CausalQuery(
            school=school, structural_state=case.structural_snapshot,
            target_asset="XAU/USD", horizon="T+5",
        )
        ev, _ = r.retrieve(q)
        docs: set[str] = set()
        for p in ev.supports:
            docs |= set(p.cited_docs)
        out[school] = docs
    return out


def test_each_school_has_docs(per_school_docs):
    for school, docs in per_school_docs.items():
        assert docs, f"{school} has empty cited_docs across all supports"


def test_pairwise_jaccard_below_threshold(per_school_docs):
    """The contract: every pair < 0.5."""
    for a, b in combinations(SCHOOLS, 2):
        A = per_school_docs[a]
        B = per_school_docs[b]
        j = len(A & B) / max(len(A | B), 1)
        assert j < 0.5, f"Jaccard({a}, {b}) = {j:.2f} >= 0.5; docs A={sorted(A)} B={sorted(B)}"


def test_each_school_cites_its_signature_doc(per_school_docs):
    """At least one canonical doc per school is present."""
    canonical = {
        "austrian": {"mises_human_action_1949", "hayek_denationalisation_1976", "rothbard_man_economy_state_1962", "menger_principles_1871"},
        "monetarist": {"friedman_nobel_1976", "friedman_capitalism_freedom_1962"},
        "keynesian": {"keynes_general_theory_1936", "wray_mmt_primer_2012", "minsky_stabilizing_1986"},
        "rational_expectations": {"lucas_critique_1976"},
    }
    for school, must_have_any in canonical.items():
        got = per_school_docs[school]
        intersect = got & must_have_any
        assert intersect, (
            f"{school} cited_docs missing all canonical refs. "
            f"got={sorted(got)} expected≥1 of {sorted(must_have_any)}"
        )


def test_text_excerpts_populated_for_at_least_one_support():
    """At least one path across the 4 schools should have non-empty text_excerpts.

    Asserts the W2-1 wiring is live end-to-end (not just the schema field)."""
    client = _client_or_skip()
    r = CausalRetriever(graphrag=client)
    case = r.dag.history_cases["2022_swift_sanctions"]
    any_excerpt = False
    for school in SCHOOLS:
        q = CausalQuery(
            school=school, structural_state=case.structural_snapshot,
            target_asset="XAU/USD", horizon="T+5",
        )
        ev, _ = r.retrieve(q)
        for p in ev.supports:
            if p.text_excerpts:
                any_excerpt = True
                break
        if any_excerpt:
            break
    assert any_excerpt, "no support path across any school had text_excerpts; W2-1 wiring is broken"
