"""Tests for the hard / soft constraints — maps to 05 doc §7 acceptance suite.

Run:  pytest causal_rag/tests/
"""

from __future__ import annotations

from causal_rag.causal_dag import CausalDAG
from causal_rag.constraints import (
    SchoolRules,
    h1_school_identity,
    h2_direction_consistent,
    h3_has_history_case,
    h4_temporal_compatibility,
    s1_school_relevance,
    score_soft,
)
from causal_rag.schemas import CausalEdge, CausalPath, CausalQuery


def _dag() -> CausalDAG:
    return CausalDAG.load()


def _rules() -> SchoolRules:
    return SchoolRules.load()


def _query(school="austrian", mode="steady_state") -> CausalQuery:
    dag = _dag()
    case = dag.history_cases["2022_swift_sanctions"]
    return CausalQuery(
        school=school,
        structural_state=case.structural_snapshot,
        target_asset="XAU/USD",
        horizon="T+5",
        mode=mode,
    )


def test_h1_rejects_foreign_school_edge():
    """T1: Austrian agent must reject edges marked school=keynesian."""
    foreign = CausalPath(
        nodes=["B2", "m_fiscal_squeeze", "path__XAU_USD__T+5"],
        edges=[
            CausalEdge(source_id="B2", target_id="m_fiscal_squeeze", sign="+", school="keynesian"),
            CausalEdge(source_id="m_fiscal_squeeze", target_id="path__XAU_USD__T+5", sign="+", school="keynesian"),
        ],
        aggregate_sign="+",
        school="austrian",
    )
    assert h1_school_identity(foreign, _query()) is False


def test_h2_aggregate_sign_well_formed():
    """T2: aggregate sign must be + or - (never empty)."""
    path = CausalPath(
        nodes=["B1", "m_credit_loss", "path__XAU_USD__T+5"],
        edges=[
            CausalEdge(source_id="B1", target_id="m_credit_loss", sign="-", school="universal"),
            CausalEdge(source_id="m_credit_loss", target_id="path__XAU_USD__T+5", sign="+", school="universal"),
        ],
        aggregate_sign="-",
        school="austrian",
    )
    assert h2_direction_consistent(path, _query()) is True


def test_h3_drops_path_without_history():
    """T3: a path with no EVIDENCES is dropped."""
    naked = CausalPath(
        nodes=["A2", "m_credit_loss", "path__XAU_USD__T+5"],
        edges=[
            CausalEdge(source_id="A2", target_id="m_credit_loss", sign="+", school="universal"),
            CausalEdge(source_id="m_credit_loss", target_id="path__XAU_USD__T+5", sign="+", school="universal"),
        ],
        aggregate_sign="+",
        school="austrian",
        evidence_cases=[],
    )
    assert h3_has_history_case(naked) is False


def test_h4_blocks_temporally_distant_case():
    """T4: 2026 query referencing 1971 should fail H4 because A1 0.58 vs 0.71."""
    dag = _dag()
    path = CausalPath(
        nodes=["A1", "m_reserve_subst", "path__XAU_USD__T+5"],
        edges=[
            CausalEdge(source_id="A1", target_id="m_reserve_subst", sign="-", school="universal"),
            CausalEdge(source_id="m_reserve_subst", target_id="path__XAU_USD__T+5", sign="+", school="universal"),
        ],
        aggregate_sign="-",
        school="austrian",
        evidence_cases=["1971_nixon_shock"],
    )
    # Tight τ — 1971 (A1=0.71) vs current (A1=0.58) is too far on this var.
    assert h4_temporal_compatibility(path, _query(), dag, tau=0.05) is False


def test_h4_passes_in_counterfactual_mode():
    """T7: counterfactual mode bypasses H4 (but evidence gets is_counterfactual tag)."""
    dag = _dag()
    q = _query(mode="counterfactual")
    path = CausalPath(
        nodes=["A1", "m_reserve_subst", "path__XAU_USD__T+5"],
        edges=[
            CausalEdge(source_id="A1", target_id="m_reserve_subst", sign="-", school="universal"),
            CausalEdge(source_id="m_reserve_subst", target_id="path__XAU_USD__T+5", sign="+", school="universal"),
        ],
        aggregate_sign="-",
        school="austrian",
        evidence_cases=["1971_nixon_shock"],
    )
    assert h4_temporal_compatibility(path, q, dag, tau=0.05) is True


def test_s1_austrian_favors_a2():
    """S1: Austrian school relevance for A2 (Fed/GDP) is 5⭐."""
    dag = _dag()
    path = CausalPath(
        nodes=["A2", "m_credit_loss", "path__XAU_USD__T+5"],
        edges=[],
        aggregate_sign="+",
        school="austrian",
    )
    score = s1_school_relevance(path, _query(), dag)
    assert score > 0.5


def test_score_soft_is_bounded():
    dag = _dag()
    rules = _rules()
    path = CausalPath(
        nodes=["A2", "m_credit_loss", "path__XAU_USD__T+5"],
        edges=[],
        aggregate_sign="+",
        school="austrian",
        evidence_cases=["1971_nixon_shock", "2008_lehman_qe"],
        cited_docs=["mises_human_action_1949"],
    )
    score = score_soft(path, _query(), dag, {"mises_human_action_1949": 1949}, rules)
    assert 0.0 <= score <= 1.5  # weighted sum, not strictly ≤ 1
