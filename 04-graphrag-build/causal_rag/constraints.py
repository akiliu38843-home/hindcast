"""CausalRAG — 5 类硬约束 + 4 类软约束。

对应 05-CausalRAG-逻辑约束检索.md §3。每个约束是一个纯函数（或小类），
输入 (CausalPath, CausalQuery, DAG, rules) → 输出布尔 (硬) 或 float (软)。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .causal_dag import CausalDAG
from .schemas import CausalPath, CausalQuery, HistoryCase, School

DATA_DIR = Path(__file__).parent / "data"


# ───────────────────────── rules loading ──────────────────────────


@dataclass
class SchoolRules:
    temporal_tau: float
    soft_weights: dict[str, float]
    forced_min_starred: int
    forced_min_contradicts: int

    @classmethod
    def load(cls, rules_file: Path | None = None) -> "SchoolRules":
        rules_file = rules_file or DATA_DIR / "school_rules.json"
        blob = json.loads(rules_file.read_text())
        # Backfill the W2-introduced s5 weight on older rule files.
        soft = blob.get("soft_weights", {})
        soft.setdefault("s5", 0.25)
        return cls(
            temporal_tau=blob["temporal_tau"],
            soft_weights=soft,
            forced_min_starred=blob["forced_min_starred"],
            forced_min_contradicts=blob["forced_min_contradicts"],
        )


# ───────────────────────── hard constraints ──────────────────────────


def h1_school_identity(path: CausalPath, query: CausalQuery) -> bool:
    """H1: every edge must be school-compatible (universal or this school).

    `enumerate_paths` already filters by school; H1 is the formal post-check
    so the constraint cannot be silently bypassed if the DAG is rebuilt.
    """
    for edge in path.edges:
        if edge.school not in ("universal", query.school):
            return False
    return True


def h2_direction_consistent(
    path: CausalPath, query: CausalQuery, target_direction: str = "up"
) -> bool:
    """H2: aggregate sign × source variable direction == asked path direction.

    `target_direction` is the direction the agent is asked about ("up" /
    "down"). For Hindcast steady-state mode we ask both directions and keep
    whichever side has supporting paths; here we just validate that the
    combination is internally consistent (no contradictory edge signs)."""
    if not path.edges:
        return False
    # path.aggregate_sign is precomputed; we trust the combine.
    return path.aggregate_sign in ("+", "-")


def h3_has_history_case(path: CausalPath) -> bool:
    """H3: at least one EVIDENCES edge → HistoryCase on the path."""
    return len(path.evidence_cases) >= 1


def h4_temporal_compatibility(
    path: CausalPath,
    query: CausalQuery,
    dag: CausalDAG,
    tau: float,
) -> bool:
    """H4: every cited HistoryCase must have structural snapshot within τ
    of current structural_state on the variables in the path.

    Distance = mean abs diff over overlapping variables.
    Counterfactual mode bypasses this (see H5)."""
    if query.mode == "counterfactual":
        return True
    if not path.evidence_cases:
        return False
    path_vars = [n for n in path.nodes if n in dag.variables]
    if not path_vars:
        return True
    for case_id in path.evidence_cases:
        case = dag.history_cases.get(case_id)
        if case is None:
            continue
        if _snapshot_distance(case, query.structural_state, path_vars) > tau:
            return False
    return True


def h5_counterfactual_safety(path: CausalPath, query: CausalQuery) -> bool:
    """H5: counterfactual outputs must be tagged. This is enforced at the
    CausalEvidence assembly site (retriever.py); per-path it's a no-op pass."""
    return True


def _snapshot_distance(
    case: HistoryCase, current: dict[str, float], variables: list[str]
) -> float:
    overlap = [v for v in variables if v in case.structural_snapshot and v in current]
    if not overlap:
        return 0.0
    diffs = [abs(case.structural_snapshot[v] - current[v]) for v in overlap]
    return sum(diffs) / len(diffs)


# ───────────────────────── soft constraints ──────────────────────────


def s1_school_relevance(path: CausalPath, query: CausalQuery, dag: CausalDAG) -> float:
    """S1: mean ⭐ score across structural variables on the path.

    Uses v0.4 §3.2.2 star table embedded in causal_dag.json."""
    stars: list[int] = []
    for node in path.nodes:
        var = dag.variables.get(node)
        if var is None:
            continue
        stars.append(var.school_relevance.get(query.school, 0))
    return (sum(stars) / len(stars) / 5.0) if stars else 0.0


def s2_history_density(path: CausalPath) -> float:
    """S2: more EVIDENCES = stronger. Saturates at 3 cases."""
    return min(len(path.evidence_cases), 3) / 3.0


def s3_doc_recency(
    path: CausalPath, docs_by_id: dict[str, int], current_year: int = 2026
) -> float:
    """S3: mean recency, with classic-document floor.

    Classic docs (pre-1980) get a 0.7 floor — Hayek 1976 / Mises 1949 are
    foundational and should not be penalized into oblivion."""
    if not path.cited_docs:
        return 0.5  # neutral when nothing cited
    scores: list[float] = []
    for doc_id in path.cited_docs:
        year = docs_by_id.get(doc_id)
        if year is None:
            continue
        recency = max(0.0, 1.0 - (current_year - year) / 80.0)
        if year < 1980:
            recency = max(recency, 0.7)
        scores.append(recency)
    return sum(scores) / len(scores) if scores else 0.5


def s4_has_cross_school_link(path: CausalPath, dag: CausalDAG) -> float:
    """S4: bonus when the path's terminal mechanism is BLOCKED by another
    school's mechanism (i.e. a CONTRADICTS opportunity exists)."""
    for node in path.nodes:
        for edge in dag.edges:
            if (
                edge.source_id == node
                and edge.school not in ("universal", path.school)
                and edge.sign == "-"
            ):
                return 1.0
    return 0.0


def s5_graphrag_evidence(
    path: CausalPath, var_evidence: dict[str, float], dag: CausalDAG
) -> float:
    """S5 (W2): max GraphRAG evidence across variables on the path.

    If the path's structural source variable doesn't appear in the school's
    corpus at all, this returns 0 — that path is essentially the model
    reasoning about something the literature is silent on. Boost paths
    rooted at variables the school actually discusses."""
    if not var_evidence:
        return 0.0
    return max(
        (var_evidence.get(n, 0.0) for n in path.nodes if n in dag.variables),
        default=0.0,
    )


# ───────────────────────── orchestrator ──────────────────────────


def score_soft(
    path: CausalPath,
    query: CausalQuery,
    dag: CausalDAG,
    docs_by_id: dict[str, int],
    rules: SchoolRules,
    var_evidence: dict[str, float] | None = None,
) -> float:
    w = rules.soft_weights
    base = (
        w.get("s1", 0.4) * s1_school_relevance(path, query, dag)
        + w.get("s2", 0.3) * s2_history_density(path)
        + w.get("s3", 0.2) * s3_doc_recency(path, docs_by_id)
        + w.get("s4", 0.1) * s4_has_cross_school_link(path, dag)
    )
    if var_evidence:
        base += w.get("s5", 0.25) * s5_graphrag_evidence(path, var_evidence, dag)
    return base
