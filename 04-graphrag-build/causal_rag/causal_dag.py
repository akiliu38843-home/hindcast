"""CausalRAG — 因果 DAG 加载 + 路径枚举。

DAG 的三层结构（StructuralVariable → Mechanism → AssetPath）见
05-CausalRAG-逻辑约束检索.md §2。
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from .schemas import (
    AssetPath,
    CausalEdge,
    CausalPath,
    HistoryCase,
    Mechanism,
    Sign,
    StructuralVariable,
)

DATA_DIR = Path(__file__).parent / "data"


def _combine_signs(signs: list[Sign]) -> Sign:
    """`+ + - = -`, `- - = +`, etc."""
    neg = sum(1 for s in signs if s == "-")
    return "-" if neg % 2 == 1 else "+"


class CausalDAG:
    """In-memory DAG built from causal_dag.json + history_cases.json."""

    def __init__(
        self,
        variables: dict[str, StructuralVariable],
        mechanisms: dict[str, Mechanism],
        asset_paths: dict[str, AssetPath],
        edges: list[CausalEdge],
        history_cases: dict[str, HistoryCase],
        school_default_docs: dict[str, list[str]] | None = None,
    ) -> None:
        self.variables = variables
        self.mechanisms = mechanisms
        self.asset_paths = asset_paths
        self.edges = edges
        self.history_cases = history_cases
        self.school_default_docs = school_default_docs or {}

        self._out: dict[str, list[CausalEdge]] = defaultdict(list)
        for edge in edges:
            self._out[edge.source_id].append(edge)

    @classmethod
    def load(
        cls,
        dag_file: Path | None = None,
        history_file: Path | None = None,
    ) -> CausalDAG:
        dag_file = dag_file or DATA_DIR / "causal_dag.json"
        history_file = history_file or DATA_DIR / "history_cases.json"

        dag_blob = json.loads(dag_file.read_text())
        history_blob = json.loads(history_file.read_text())

        variables = {
            v["id"]: StructuralVariable(**v) for v in dag_blob["structural_variables"]
        }
        # Tolerate `{"_comment": "..."}` divider entries that humans leave
        # in the JSON arrays for sectioning. They lack the required keys so
        # we skip them silently (applied to mechanisms / asset_paths / edges).
        mechanisms = {
            m["id"]: Mechanism(**m) for m in dag_blob["mechanisms"] if "id" in m
        }
        asset_paths = {
            a["id"]: AssetPath(**a) for a in dag_blob["asset_paths"] if "id" in a
        }
        edges = [
            CausalEdge(**e)
            for e in dag_blob["edges"]
            if "source_id" in e and "target_id" in e
        ]
        history_cases = {h["id"]: HistoryCase(**h) for h in history_blob["cases"]}

        school_default_docs = {
            k: v
            for k, v in (dag_blob.get("school_default_docs") or {}).items()
            if isinstance(v, list)
        }

        return cls(
            variables,
            mechanisms,
            asset_paths,
            edges,
            history_cases,
            school_default_docs,
        )

    def enumerate_paths(
        self,
        source_ids: list[str],
        target_id: str,
        school: str,
        max_depth: int = 4,
    ) -> list[CausalPath]:
        """Step 2 of the retrieval flow: DAG path enumeration.

        Walks DRIVES → PRODUCES edges from each source to target.
        Edges with school=universal or school=<school> are followed; other
        school-specific edges are skipped (a Keynesian-only edge does not
        appear in an Austrian agent's enumeration).
        """
        results: list[CausalPath] = []

        def _allowed(edge: CausalEdge) -> bool:
            return edge.school in ("universal", school)

        def _dfs(node: str, trail_nodes: list[str], trail_edges: list[CausalEdge]) -> None:
            if len(trail_edges) > max_depth:
                return
            if node == target_id and trail_edges:
                aggregate = _combine_signs([e.sign for e in trail_edges])
                evidence = sorted({c for e in trail_edges for c in e.evidence_cases})
                cited = sorted({d for e in trail_edges for d in e.cited_docs})
                results.append(
                    CausalPath(
                        nodes=list(trail_nodes),
                        edges=list(trail_edges),
                        aggregate_sign=aggregate,
                        school=school,
                        evidence_cases=evidence,
                        cited_docs=cited,
                    )
                )
                return
            for edge in self._out.get(node, []):
                if not _allowed(edge):
                    continue
                if edge.target_id in trail_nodes:  # cycle guard
                    continue
                _dfs(
                    edge.target_id,
                    trail_nodes + [edge.target_id],
                    trail_edges + [edge],
                )

        for src in source_ids:
            if src not in self.variables:
                continue
            _dfs(src, [src], [])
        return results

    def significant_variables(
        self, structural_state: dict[str, float], baseline: dict[str, float] | None = None
    ) -> list[str]:
        """Pick variables whose current value materially deviates from
        baseline (or |value| above a heuristic threshold if no baseline)."""
        baseline = baseline or {}
        out: list[str] = []
        for var_id, value in structural_state.items():
            if var_id not in self.variables:
                continue
            ref = baseline.get(var_id, value)
            delta = abs(value - ref)
            # Heuristic: ≥ 5% delta OR absent baseline keeps everything that
            # was passed in.
            if delta >= 0.05 or var_id not in baseline:
                out.append(var_id)
        return out
