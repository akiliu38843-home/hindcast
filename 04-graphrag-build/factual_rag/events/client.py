"""High-level events client.

Wraps source adapters + tagger + cache. Used by API and refresh cron.

    refresh_source(source)     pull RSS, tag, dedup-append to cache
    refresh_all()              all 5 sources
    query(start, end, source, tag, keyword) → list[EventRecord]
    near(asof, lookback_days)  events in [asof - N, asof]
"""

from __future__ import annotations

import datetime as dt

from . import cache, tagger
from .schema import EventRecord, EventSource
from .sources import REGISTRY as SOURCE_REGISTRY


def refresh_source(source: EventSource, limit: int = 50) -> dict:
    mod = SOURCE_REGISTRY.get(source)
    if mod is None:
        return {"source": source, "status": "unknown_source"}
    try:
        raw = mod.fetch_recent(limit=limit)
    except Exception as e:
        return {"source": source, "status": f"error:{type(e).__name__}"}
    tagged = tagger.tag_all(raw)
    added = cache.append(tagged)
    return {"source": source, "status": "ok", "fetched": len(raw), "added": added}


def refresh_all(limit: int = 50) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for source in SOURCE_REGISTRY:
        out[source] = refresh_source(source, limit=limit)
    return out


def query(
    start: str | None = None,
    end: str | None = None,
    source: EventSource | None = None,
    tag_filter: str | None = None,
    keyword: str | None = None,
    limit: int = 50,
) -> list[EventRecord]:
    return cache.load(source=source, start=start, end=end, tag=tag_filter, keyword=keyword, limit=limit)


def near(asof: str, lookback_days: int = 30, limit: int = 20) -> list[EventRecord]:
    """Events in [asof - lookback_days, asof] — the 'event window'."""
    end_d = dt.date.fromisoformat(asof)
    start_d = end_d - dt.timedelta(days=lookback_days)
    return query(start=start_d.isoformat(), end=end_d.isoformat(), limit=limit)


def backfill_window(asof: str, lookback_days: int = 30, limit: int = 40) -> dict:
    """One-shot historical backfill for a backtest anchor window, from a
    real data platform (no hand-writing).

    Routing by date:
      ≥ 2017-01    → GDELT 2.0 DOC API (article-level, themed)
      1979-04…2017 → GDELT 1.0 Events DB (CAMEO-coded structured events)
      < 1979-04    → empty (no free structured source exists — by design)

    Pulls events in [asof - lookback_days, asof], tags + appends to cache.
    Returns {fetched, added, window, source}.
    """
    end_d = dt.date.fromisoformat(asof)
    start_d = end_d - dt.timedelta(days=lookback_days)
    win = f"{start_d}..{end_d}"

    if end_d < dt.date(1979, 4, 1):
        return {"fetched": 0, "added": 0, "window": win, "source": "none",
                "note": "pre-1979-04: no free structured event DB exists"}

    if end_d.year >= 2017:
        from .sources import gdelt as g2
        raw = g2.fetch_window(start_d.isoformat(), end_d.isoformat(), limit=limit)
        src = "gdelt2"
    else:
        from .sources import gdelt1 as g1
        raw = g1.fetch_window(start_d.isoformat(), end_d.isoformat(), limit=limit)
        src = "gdelt1"

    tagged = tagger.tag_all(raw)
    added = cache.append(tagged)
    return {"fetched": len(raw), "added": added, "window": win, "source": src}
