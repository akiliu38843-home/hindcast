"""Minimal local-LLM GraphRAG for Hindcast.

A purpose-built, free alternative to Microsoft GraphRAG that:
  - uses Ollama (local) instead of OpenAI for entity/relation extraction
  - emits the {answer, entities, relations} schema that
    `causal_rag.GraphRAGClient` consumes
  - skips embeddings entirely in v0.1 (entity-name substring match)
"""

from .schema import Entity, Relation, SchoolIndex

__all__ = ["Entity", "Relation", "SchoolIndex"]
