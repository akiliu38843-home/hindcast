"""CausalRAG — Pydantic schemas.

对应 05-CausalRAG-逻辑约束检索.md §5。
所有数据结构在这里集中定义，retriever / constraints / validators 共享。
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

School = Literal["austrian", "monetarist", "keynesian", "rational_expectations"]
SchoolOrUniversal = Literal[
    "austrian", "monetarist", "keynesian", "rational_expectations", "universal"
]
Sign = Literal["+", "-"]
Direction = Literal["up", "down", "stable"]
Mode = Literal["steady_state", "shock_modulation", "counterfactual"]


class StructuralVariable(BaseModel):
    id: str = Field(..., description="A1 / B1 / ... per v0.4 §3.2.1")
    name: str
    value: float
    direction: Direction
    school_relevance: dict[School, int] = Field(
        default_factory=dict, description="1-5 stars per v0.4 §3.2.2"
    )
    search_terms: list[str] = Field(
        default_factory=list,
        description="Lowercase tokens / phrases used to match this variable against GraphRAG entity names",
    )


class Mechanism(BaseModel):
    id: str
    name: str
    schools: list[School]


class AssetPath(BaseModel):
    id: str
    asset: str
    horizon: Literal["T+1", "T+5", "T+20"]


class HistoryCase(BaseModel):
    id: str
    date: str
    label: str
    structural_snapshot: dict[str, float]
    actual_path: dict[str, float] | None = None


class Document(BaseModel):
    id: str
    title: str
    author: str
    year: int
    school: School


class CausalEdge(BaseModel):
    source_id: str
    target_id: str
    sign: Sign
    school: SchoolOrUniversal = "universal"
    evidence_cases: list[str] = Field(default_factory=list)
    cited_docs: list[str] = Field(default_factory=list)


class CausalPath(BaseModel):
    nodes: list[str]
    edges: list[CausalEdge]
    aggregate_sign: Sign
    school: School
    evidence_cases: list[str] = Field(default_factory=list)
    cited_docs: list[str] = Field(default_factory=list)
    text_excerpts: list[str] = Field(
        default_factory=list,
        description="Short passages from the school's corpus that support this path, "
        "rendered into the agent prompt to anchor citations in real text.",
    )
    raw_score: float = 0.0


class CausalEvidence(BaseModel):
    supports: list[CausalPath]
    contradicts: list[CausalPath]
    structural_top_signals: list[str]
    historical_precedents: list[str]
    is_counterfactual: bool = False
    provenance: dict = Field(default_factory=dict)
    # GraphRAG-extracted CONTRADICTS relations (concept name pairs from
    # literature text, distinct from DAG-based rival-school paths).
    graphrag_contradicts: list[dict] = Field(default_factory=list)
    # Per-variable evidence scores from the school's corpus (0-1).
    graphrag_var_evidence: dict[str, float] = Field(default_factory=dict)


class CausalQuery(BaseModel):
    school: School
    structural_state: dict[str, float]
    event_signal: dict[str, float] | None = None
    target_asset: str = "XAU/USD"
    horizon: Literal["T+1", "T+5", "T+20"] = "T+5"
    mode: Mode = "steady_state"
    top_k: int = 5
