"""Factual RAG schemas — Level 0 / 1 / 2 fact bundles.

Level 0 — exogenous inputs (CPI, unemployment, GPR, SDN counts).
Level 1 — central bank policy rates (system's pricing anchor).
Level 2 — observed asset prices (sovereign yields, FX, commodities, gold).

A `FactValue` is one (var_id, value, asof_date) triple with source
provenance. The high-level `StateSnapshot` bundles all three levels for
a single date so a downstream agent gets "the world at time T" in one
HTTP call.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Level = Literal["L0_exogenous", "L1_cb_rate", "L2_asset_observation"]
Frequency = Literal["daily", "weekly", "monthly", "quarterly", "annual"]
Source = Literal["fred", "gpr", "ofac", "yahoo", "ecb", "manual"]


class FactValue(BaseModel):
    var_id: str = Field(..., description="Internal id, e.g. 'fed_funds_rate' or 'us_cpi_yoy'")
    value: float | None = Field(None, description="None if missing / not yet released")
    asof: str = Field(..., description="YYYY-MM-DD; for monthly+ data, the last day of the period")
    source: Source
    series_id: str | None = Field(None, description="Native source series id (e.g. FRED 'DFF')")
    level: Level
    units: str = Field("pct", description="pct / index / count / bn_usd / per_oz_usd / etc.")
    frequency: Frequency
    fetched_at: str = Field(..., description="ISO8601 of when this datum was pulled")
    transform: str | None = Field(None, description="e.g. 'yoy_pct' or '30d_avg' if not raw")


class TimeSeries(BaseModel):
    var_id: str
    level: Level
    units: str
    frequency: Frequency
    source: Source
    series_id: str | None = None
    values: list[FactValue]   # ordered by asof ascending


class StateSnapshot(BaseModel):
    """All three levels resolved for a single date + the event window.

    Use `as_dag_state()` to convert into the dict[var_id, float] shape that
    causal_rag's CausalQuery.structural_state expects.

    `recent_events` is the 30-day political/policy/geopolitical event
    window — what's been happening in the world around `asof`. Hindcast's
    event_mod.py and the 4-school prompts can read it for free instead of
    asking the user to type news.
    """

    asof: str
    level_0: dict[str, FactValue] = Field(default_factory=dict)
    level_1: dict[str, FactValue] = Field(default_factory=dict)
    level_2: dict[str, FactValue] = Field(default_factory=dict)
    recent_events: list[dict] = Field(
        default_factory=list,
        description="EventRecord dicts in [asof-30d, asof], dated desc. "
                    "Source: factual_rag.events module.",
    )

    def as_dag_state(self, var_map: dict[str, str] | None = None) -> dict[str, float]:
        """Flatten to {dag_var_id: value} for causal_rag.

        Optionally rename via `var_map`: e.g.
            {"us_cpi_yoy": "A2_proxy", "fed_funds_rate": "B1_proxy"}
        Only non-None values included.
        """
        out: dict[str, float] = {}
        for facts in (self.level_0, self.level_1, self.level_2):
            for vid, fv in facts.items():
                if fv.value is None:
                    continue
                k = (var_map or {}).get(vid, vid)
                out[k] = fv.value
        return out


class VariableSpec(BaseModel):
    """Static description loaded from variable_registry.json."""

    var_id: str
    label: str
    level: Level
    source: Source
    series_id: str | None = None
    transform: str | None = None
    units: str = "pct"
    frequency: Frequency = "daily"
    notes: str = ""


class Registry(BaseModel):
    variables: dict[str, VariableSpec]

    def by_level(self, level: Level) -> dict[str, VariableSpec]:
        return {k: v for k, v in self.variables.items() if v.level == level}

    def by_source(self, source: Source) -> dict[str, VariableSpec]:
        return {k: v for k, v in self.variables.items() if v.source == source}
