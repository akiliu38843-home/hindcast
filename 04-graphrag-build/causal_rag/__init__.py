"""CausalRAG — 逻辑约束检索层（建于 04 GraphRAG 之上）。

See 05-CausalRAG-逻辑约束检索.md for design.
"""

from .causal_dag import CausalDAG
from .constraints import SchoolRules
from .graphrag_client import GraphRAGClient
from .retriever import CausalRetriever
from .schemas import (
    CausalEdge,
    CausalEvidence,
    CausalPath,
    CausalQuery,
    HistoryCase,
    Mechanism,
    StructuralVariable,
)
from .school_evidence import SchoolEvidence, compute_evidence

__all__ = [
    "CausalDAG",
    "CausalEdge",
    "CausalEvidence",
    "CausalPath",
    "CausalQuery",
    "CausalRetriever",
    "GraphRAGClient",
    "HistoryCase",
    "Mechanism",
    "SchoolRules",
    "StructuralVariable",
]
