"""Factual RAG — Level 0/1/2 macro data layer feeding causal_rag + hindcast.

See INTEGRATION_GUIDE.md §"factual_rag" for full HTTP API + usage.
"""

from .schema import FactValue, Registry, StateSnapshot, TimeSeries, VariableSpec

__all__ = ["FactValue", "Registry", "StateSnapshot", "TimeSeries", "VariableSpec"]
