"""FastAPI server exposing factual_rag over HTTP.

Endpoints:
    GET  /health                              service info + cache freshness
    GET  /registry                            list all variables
    GET  /latest?var_id=fed_funds_rate        single var, latest value
    GET  /value?var_id=...&asof=YYYY-MM-DD    single var, at-or-before
    GET  /series?var_id=...&start=...&end=... full TimeSeries
    GET  /state/current                       all-levels snapshot, latest
    GET  /state/asof?date=YYYY-MM-DD          all-levels snapshot, historical
    POST /refresh?var_id=...                  force re-pull one variable
    POST /refresh-all?level=L0_exogenous      force re-pull (optionally by level)

Run:
    NO_PROXY='*' ./venv/bin/uvicorn factual_rag.api:app --port 8002
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException

from . import cache, client

app = FastAPI(title="Hindcast Factual RAG")


@app.get("/health")
def health() -> dict:
    reg = client.load_registry()
    meta = cache.all_meta()
    by_status: dict[str, int] = {}
    for entry in meta.values():
        s = entry.get("status", "unknown")
        by_status[s] = by_status.get(s, 0) + 1
    return {
        "ok": True,
        "variables_registered": len(reg.variables),
        "variables_cached": len(meta),
        "by_status": by_status,
    }


@app.get("/registry")
def registry() -> dict:
    reg = client.load_registry()
    return {"variables": {k: v.model_dump() for k, v in reg.variables.items()}}


@app.get("/latest")
def latest(var_id: str) -> dict:
    fv = client.get_latest(var_id)
    if fv is None:
        raise HTTPException(404, f"no cached value for {var_id} — try /refresh first")
    return fv.model_dump()


@app.get("/value")
def value_at_date(var_id: str, asof: str) -> dict:
    fv = client.value_at(var_id, asof)
    if fv is None:
        raise HTTPException(404, f"no observation for {var_id} at or before {asof}")
    return fv.model_dump()


@app.get("/series")
def series(var_id: str, start: str | None = None, end: str | None = None) -> dict:
    ts = cache.load_series(var_id)
    if ts is None:
        raise HTTPException(404, f"no cached series for {var_id}")
    out = ts.model_dump()
    if start or end:
        import datetime as dt
        sd = dt.date.fromisoformat(start) if start else None
        ed = dt.date.fromisoformat(end) if end else None
        out["values"] = [
            v for v in out["values"]
            if (sd is None or dt.date.fromisoformat(v["asof"]) >= sd)
            and (ed is None or dt.date.fromisoformat(v["asof"]) <= ed)
        ]
    return out


@app.get("/state/current")
def state_current() -> dict:
    snap = client.get_snapshot()
    return snap.model_dump()


@app.get("/state/asof")
def state_asof(date: str) -> dict:
    snap = client.get_snapshot(asof=date)
    return snap.model_dump()


@app.post("/refresh")
def refresh_one(var_id: str, force: bool = True) -> dict:
    reg = client.load_registry()
    spec = reg.variables.get(var_id)
    if spec is None:
        raise HTTPException(404, f"unknown var_id {var_id}")
    ts = client.refresh(spec, force=force)
    if ts is None:
        return {"var_id": var_id, "status": "error"}
    return {"var_id": var_id, "status": "ok", "n_obs": len(ts.values)}


@app.post("/refresh-all")
def refresh_all(level: str | None = None, force: bool = True) -> dict:
    return client.refresh_all(level=level, force=force)


# ─────────────────────────  Events layer  ─────────────────────────


@app.get("/events")
def events_query(
    start: str | None = None,
    end: str | None = None,
    source: str | None = None,
    tag: str | None = None,
    keyword: str | None = None,
    limit: int = 50,
) -> dict:
    from .events import client as events_client

    rows = events_client.query(
        start=start, end=end, source=source, tag_filter=tag,
        keyword=keyword, limit=limit,
    )
    return {"count": len(rows), "events": [r.model_dump() for r in rows]}


@app.get("/events/near")
def events_near(asof: str, lookback_days: int = 30, limit: int = 20) -> dict:
    from .events import client as events_client

    rows = events_client.near(asof=asof, lookback_days=lookback_days, limit=limit)
    return {"count": len(rows), "events": [r.model_dump() for r in rows]}


@app.post("/events/backfill")
def events_backfill(asof: str, lookback_days: int = 30, limit: int = 30) -> dict:
    """One-shot GDELT historical backfill for a backtest anchor window.
    2017+ pulls real GDELT news; pre-2017 is a no-op (curated
    historical_seed already covers those anchors)."""
    from .events import client as events_client

    return events_client.backfill_window(
        asof=asof, lookback_days=lookback_days, limit=limit
    )


@app.post("/events/refresh")
def events_refresh(source: str | None = None) -> dict:
    from .events import client as events_client

    if source:
        return events_client.refresh_source(source)
    return events_client.refresh_all()


@app.get("/events/stats")
def events_stats() -> dict:
    from .events import cache as events_cache
    return events_cache.stats()
