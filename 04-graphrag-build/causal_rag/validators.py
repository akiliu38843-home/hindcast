"""CausalRAG — 硬约束验证 orchestrator。

把 H1-H5 串成一次过滤，返回 (kept, dropped_with_reason)。
"""

from __future__ import annotations

from dataclasses import dataclass

from .causal_dag import CausalDAG
from .constraints import (
    SchoolRules,
    h1_school_identity,
    h2_direction_consistent,
    h3_has_history_case,
    h4_temporal_compatibility,
)
from .schemas import CausalPath, CausalQuery


@dataclass
class ValidationReport:
    kept: list[CausalPath]
    dropped: list[tuple[CausalPath, str]]


def apply_hard_constraints(
    paths: list[CausalPath],
    query: CausalQuery,
    dag: CausalDAG,
    rules: SchoolRules,
    target_direction: str = "up",
) -> ValidationReport:
    kept: list[CausalPath] = []
    dropped: list[tuple[CausalPath, str]] = []

    for path in paths:
        if not h1_school_identity(path, query):
            dropped.append((path, "H1_school_identity"))
            continue
        if not h2_direction_consistent(path, query, target_direction):
            dropped.append((path, "H2_direction"))
            continue
        if not h3_has_history_case(path):
            dropped.append((path, "H3_no_history_case"))
            continue
        if not h4_temporal_compatibility(path, query, dag, rules.temporal_tau):
            dropped.append((path, "H4_temporal_drift"))
            continue
        kept.append(path)

    return ValidationReport(kept=kept, dropped=dropped)
