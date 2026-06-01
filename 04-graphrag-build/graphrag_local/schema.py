"""Minimal GraphRAG schemas — entities, relations, chunks, index."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

School = Literal[
    "austrian",
    "monetarist",
    "keynesian",
    "rational_expectations",
    "pboc_school",  # 5th subgraph: PBoC policy docs + Chinese econ news (supplementary corpus, not a reasoning agent)
    "institutional_pe",  # 6th subgraph: Institutional political economy (open substitute corpus; analyst-as-context per 21-ADR)
]
EntityType = Literal["concept", "person", "document", "history_case", "data_signal"]
RelationType = Literal["PROPOSES", "CITED_BY", "PREDICTS", "EXPLAINS", "CONTRADICTS"]


class Entity(BaseModel):
    id: str
    name: str
    type: EntityType
    school: School
    description: str = ""
    chunk_ids: list[str] = Field(default_factory=list)


class Relation(BaseModel):
    source: str
    target: str
    type: RelationType
    school: School
    context: str = ""
    chunk_id: str = ""


class Chunk(BaseModel):
    id: str
    school: School
    doc_id: str
    text: str
    token_estimate: int
    applicable_targets: list[str] = Field(
        default_factory=list,
        description="Hindcast prediction targets this chunk is relevant for "
                    "(e.g. ['XAU', 'FED_FUNDS_RATE', 'USD_JPY']). Tagged "
                    "post-hoc by target_tagger.py via keyword rules.",
    )


class SchoolIndex(BaseModel):
    school: School
    entities: dict[str, Entity] = Field(default_factory=dict)
    relations: list[Relation] = Field(default_factory=list)
    chunks: dict[str, Chunk] = Field(default_factory=dict)

    def merge_entity(self, e: Entity) -> None:
        existing = self.entities.get(e.id)
        if existing is None:
            self.entities[e.id] = e
            return
        # union chunk_ids; prefer longer description
        existing.chunk_ids = sorted(set(existing.chunk_ids) | set(e.chunk_ids))
        if len(e.description) > len(existing.description):
            existing.description = e.description
