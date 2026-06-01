"""Simple JSON-on-disk cache for fact values.

Layout:
    factual_rag/cache/<var_id>/series.json
        = the full TimeSeries last fetched
    factual_rag/cache/_meta.json
        = {var_id: {last_fetched_at, status}}

Cache TTL is per-variable based on its frequency:
    daily       6 hours
    weekly      1 day
    monthly     1 day
    quarterly   1 day
    annual      7 days
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from .schema import FactValue, Frequency, TimeSeries

CACHE_DIR = Path(__file__).resolve().parent / "cache"

TTL_SECONDS: dict[Frequency, int] = {
    "daily": 6 * 3600,
    "weekly": 24 * 3600,
    "monthly": 24 * 3600,
    "quarterly": 24 * 3600,
    "annual": 7 * 24 * 3600,
}


def _series_path(var_id: str) -> Path:
    return CACHE_DIR / var_id / "series.json"


def _meta_path() -> Path:
    return CACHE_DIR / "_meta.json"


def load_series(var_id: str) -> TimeSeries | None:
    p = _series_path(var_id)
    if not p.exists():
        return None
    try:
        return TimeSeries.model_validate(json.loads(p.read_text()))
    except Exception:
        return None


def save_series(ts: TimeSeries) -> None:
    p = _series_path(ts.var_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(ts.model_dump(), ensure_ascii=False, indent=2))
    _touch_meta(ts.var_id, status="ok")


def _touch_meta(var_id: str, status: str) -> None:
    mp = _meta_path()
    mp.parent.mkdir(parents=True, exist_ok=True)
    if mp.exists():
        try:
            meta = json.loads(mp.read_text())
        except Exception:
            meta = {}
    else:
        meta = {}
    meta[var_id] = {
        "last_fetched_at": dt.datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "status": status,
    }
    mp.write_text(json.dumps(meta, ensure_ascii=False, indent=2))


def is_stale(var_id: str, frequency: Frequency) -> bool:
    """Return True if last_fetched_at older than TTL for this frequency,
    or if no cache exists."""
    mp = _meta_path()
    if not mp.exists():
        return True
    try:
        meta = json.loads(mp.read_text())
    except Exception:
        return True
    entry = meta.get(var_id)
    if not entry:
        return True
    ts = entry.get("last_fetched_at")
    if not ts:
        return True
    try:
        last = dt.datetime.fromisoformat(ts.rstrip("Z"))
    except Exception:
        return True
    age = (dt.datetime.utcnow() - last).total_seconds()
    return age > TTL_SECONDS.get(frequency, 24 * 3600)


def all_meta() -> dict:
    mp = _meta_path()
    if not mp.exists():
        return {}
    try:
        return json.loads(mp.read_text())
    except Exception:
        return {}


def value_at(var_id: str, asof: str) -> FactValue | None:
    """Pick the most-recent observation at or before `asof` from cache."""
    ts = load_series(var_id)
    if not ts:
        return None
    target = dt.date.fromisoformat(asof)
    best: FactValue | None = None
    for v in ts.values:
        try:
            d = dt.date.fromisoformat(v.asof)
        except Exception:
            continue
        if d > target:
            continue
        if v.value is None:
            continue
        if best is None or dt.date.fromisoformat(best.asof) < d:
            best = v
    return best


def latest(var_id: str) -> FactValue | None:
    ts = load_series(var_id)
    if not ts:
        return None
    for v in reversed(ts.values):
        if v.value is not None:
            return v
    return None
