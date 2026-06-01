"""High-level factual RAG client.

Reads variable_registry.json + per-source adapters + cache. Exposes:

    refresh(var_id)            → re-pull from source if cache stale
    refresh_all(level=None)    → refresh many at once
    get_latest(var_id)         → FactValue or None
    value_at(var_id, asof)     → FactValue at-or-before that date
    get_snapshot(asof=None)    → StateSnapshot bundling L0+L1+L2

Used by api.py (HTTP) and refresh.py (cron).
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from . import cache
from .schema import FactValue, Registry, StateSnapshot, TimeSeries, VariableSpec
from .sources import REGISTRY as SOURCE_REGISTRY

DATA_DIR = Path(__file__).resolve().parent / "data"


def load_registry() -> Registry:
    blob = json.loads((DATA_DIR / "variable_registry.json").read_text())
    return Registry(
        variables={k: VariableSpec(**v) for k, v in blob["variables"].items()}
    )


def refresh(spec: VariableSpec, force: bool = False) -> TimeSeries | None:
    """Pull this variable's series from its source and save to cache."""
    if not force and not cache.is_stale(spec.var_id, spec.frequency):
        return cache.load_series(spec.var_id)
    mod = SOURCE_REGISTRY.get(spec.source)
    if mod is None:
        return None
    try:
        ts = mod.fetch_series(spec)
        if ts.values:
            cache.save_series(ts)
        else:
            cache._touch_meta(spec.var_id, status="empty")
        return ts
    except Exception as e:
        cache._touch_meta(spec.var_id, status=f"error:{type(e).__name__}")
        return None


def refresh_all(registry: Registry | None = None, level: str | None = None, force: bool = False) -> dict[str, str]:
    registry = registry or load_registry()
    out: dict[str, str] = {}
    for var_id, spec in registry.variables.items():
        if level and spec.level != level:
            continue
        ts = refresh(spec, force=force)
        if ts and ts.values:
            out[var_id] = f"ok ({len(ts.values)} obs)"
        elif ts:
            out[var_id] = "empty"
        else:
            out[var_id] = "error"
    return out


def get_latest(var_id: str) -> FactValue | None:
    return cache.latest(var_id)


def value_at(var_id: str, asof: str) -> FactValue | None:
    return cache.value_at(var_id, asof)


def get_snapshot(
    asof: str | None = None,
    registry: Registry | None = None,
    include_events: bool = True,
    event_lookback_days: int = 30,
    event_limit: int = 20,
) -> StateSnapshot:
    """Bundle all 3 levels + 30-day event window into one snapshot.

    If asof is None, returns latest available per variable + recent events.
    """
    registry = registry or load_registry()
    target_asof = asof or dt.date.today().isoformat()
    snap = StateSnapshot(asof=target_asof)
    bucket_map = {
        "L0_exogenous": snap.level_0,
        "L1_cb_rate": snap.level_1,
        "L2_asset_observation": snap.level_2,
    }
    for var_id, spec in registry.variables.items():
        fv = value_at(var_id, target_asof) if asof else get_latest(var_id)
        if fv is None:
            continue
        bucket_map[spec.level][var_id] = fv

    if include_events:
        # Lazy import — events module is optional. If it's not available
        # (or its cache is empty) the snapshot still works without events.
        try:
            from .events import client as events_client
            recent = events_client.near(
                asof=target_asof, lookback_days=event_lookback_days, limit=event_limit
            )
            snap.recent_events = [e.model_dump() for e in recent]
        except Exception:
            snap.recent_events = []

    return snap
