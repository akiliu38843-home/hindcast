"""Event-layer schemas — political / policy / geopolitical events that move
macro variables. Parallel to FactValue (numeric data layer).

An EventRecord is one (date, headline, source, body, tags) tuple. The
`signal_impacts` field is the bridge to numeric variables — "this event
likely pushes B1↓ and C3↑" — so downstream agents can reason without
re-reading prose.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

EventSource = Literal[
    "fed_fomc",      # Federal Reserve press releases
    "ecb_press",     # ECB press releases
    "ustr",          # US Trade Representative
    "ofac_actions",  # OFAC recent actions (SPA — v0.2)
    "boe",           # Bank of England news (SPA — v0.2)
    "gdelt",         # GDELT 2.0 worldwide news aggregator
    "manual",        # human-entered (compat with hindcast event_mod.py)
    "historical_seed",  # curated factual events for backtest anchors (pre-RSS era)
]

EventTag = Literal[
    "rate_decision",     # central bank rate change / hold
    "qe_change",         # QE / QT / balance sheet announcement
    "forward_guidance",  # CB speech / signaling
    "cb_speech",
    "sanctions",         # new sanctions / SDN additions
    "tariff",            # tariff imposition / negotiation
    "trade_action",      # 301 / 232 / 201 / other trade actions
    "geopolitical",      # war / conflict / summit / treaty
    "election",
    "fiscal_policy",     # budget / stimulus / debt ceiling
    "regulatory",        # rule change / enforcement
    "disaster",          # earthquake / hurricane / pandemic
    "speech",            # generic official speech
]


class EventRecord(BaseModel):
    event_id: str = Field(..., description="hash(date + source + headline[:40])")
    date: str = Field(..., description="YYYY-MM-DD; event publication date")
    source: EventSource
    headline: str
    body: str = Field(
        "", description="Full body / summary if available, otherwise empty"
    )
    url: str = ""
    tags: list[EventTag] = Field(default_factory=list)
    signal_impacts: dict[str, str] = Field(
        default_factory=dict,
        description="Hint: {var_id: '+'/'-'/'++'} for which Level 0/1/2 vars this event nudges",
    )
    fetched_at: str = ""


class EventQuery(BaseModel):
    """Query params for /events endpoint."""
    start: str | None = None       # YYYY-MM-DD
    end: str | None = None         # YYYY-MM-DD
    source: EventSource | None = None
    tag: EventTag | None = None
    keyword: str | None = None     # case-insensitive substring in headline+body
    limit: int = 50
