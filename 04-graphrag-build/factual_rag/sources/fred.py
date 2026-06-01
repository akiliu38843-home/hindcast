"""FRED API adapter — St Louis Fed Federal Reserve Economic Data.

API key required (free at fredaccount.stlouisfed.org). Looked up in this
order:
  1. env FRED_API_KEY
  2. .env file in factual_rag/

Endpoints used:
  /fred/series/observations  — time series values
  /fred/series                — series metadata (optional, for sanity)

Transforms supported:
  - yoy_pct       (year-over-year % change of level series)
  - none / raw    (return as-is)
"""

from __future__ import annotations

import datetime as dt
import os
from pathlib import Path
from typing import Iterable

import requests

from ..schema import FactValue, TimeSeries, VariableSpec

FRED_BASE = "https://api.stlouisfed.org/fred"


def _load_api_key() -> str | None:
    key = os.environ.get("FRED_API_KEY")
    if key:
        return key.strip()
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line.startswith("FRED_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def _http_get(path: str, params: dict) -> dict:
    key = _load_api_key()
    if not key:
        raise RuntimeError(
            "FRED_API_KEY missing. Set env var or put it in factual_rag/.env"
        )
    params = {**params, "api_key": key, "file_type": "json"}
    resp = requests.get(
        FRED_BASE + path,
        params=params,
        timeout=30,
        headers={"User-Agent": "Hindcast-FactualRAG/0.1"},
    )
    resp.raise_for_status()
    return resp.json()


def _yoy_pct(observations: list[dict]) -> list[dict]:
    """Compute year-over-year % change. Walks observations in ascending date.
    For each entry, looks up the value ~365 days earlier (best match within
    last 12 months) and computes (curr / prior - 1) * 100."""
    by_date: dict[str, float] = {}
    parsed: list[tuple[dt.date, float | None]] = []
    for o in observations:
        try:
            d = dt.date.fromisoformat(o["date"])
        except Exception:
            continue
        v = o.get("value")
        try:
            fv = float(v) if v not in (".", None, "") else None
        except Exception:
            fv = None
        parsed.append((d, fv))
        if fv is not None:
            by_date[d.isoformat()] = fv

    out: list[dict] = []
    for d, fv in parsed:
        if fv is None:
            out.append({"date": d.isoformat(), "value": None})
            continue
        # Look back ~365 days; tolerate ±30 days
        target = d - dt.timedelta(days=365)
        best_prior = None
        for delta in range(0, 31):
            for sign in (-1, 1):
                cand = target + dt.timedelta(days=sign * delta)
                key = cand.isoformat()
                if key in by_date:
                    best_prior = by_date[key]
                    break
            if best_prior is not None:
                break
        if best_prior is None or best_prior == 0:
            out.append({"date": d.isoformat(), "value": None})
        else:
            yoy = (fv / best_prior - 1) * 100
            out.append({"date": d.isoformat(), "value": round(yoy, 4)})
    return out


def fetch_series(
    spec: VariableSpec,
    start: str | None = None,
    end: str | None = None,
    limit: int = 30000,   # Covers ~80 years of daily data; 10k truncated DFF
) -> TimeSeries:
    """Pull a FRED series into our TimeSeries shape."""
    params: dict[str, str | int] = {
        "series_id": spec.series_id,
        "sort_order": "asc",
        "limit": limit,
    }
    if start:
        params["observation_start"] = start
    if end:
        params["observation_end"] = end
    payload = _http_get("/series/observations", params)
    observations = payload.get("observations", [])

    transformed = observations
    if spec.transform == "yoy_pct":
        transformed = _yoy_pct(observations)

    fetched_at = dt.datetime.utcnow().isoformat(timespec="seconds") + "Z"
    values: list[FactValue] = []
    for o in transformed:
        v = o.get("value")
        try:
            fv: float | None = float(v) if v not in (".", None, "", "NaN") else None
        except Exception:
            fv = None
        values.append(
            FactValue(
                var_id=spec.var_id,
                value=fv,
                asof=o["date"],
                source="fred",
                series_id=spec.series_id,
                level=spec.level,
                units=spec.units,
                frequency=spec.frequency,
                fetched_at=fetched_at,
                transform=spec.transform,
            )
        )

    return TimeSeries(
        var_id=spec.var_id,
        level=spec.level,
        units=spec.units,
        frequency=spec.frequency,
        source="fred",
        series_id=spec.series_id,
        values=values,
    )


def fetch_latest(spec: VariableSpec) -> FactValue | None:
    """Convenience: just the most-recent observation."""
    params: dict[str, str | int] = {
        "series_id": spec.series_id,
        "sort_order": "desc",
        "limit": 1,
    }
    payload = _http_get("/series/observations", params)
    observations = payload.get("observations", [])
    if not observations:
        return None
    o = observations[0]
    v = o.get("value")
    try:
        fv: float | None = float(v) if v not in (".", None, "") else None
    except Exception:
        fv = None
    # For yoy transform we'd need a longer window; latest-only doesn't apply
    # so we return raw value.
    return FactValue(
        var_id=spec.var_id,
        value=fv,
        asof=o["date"],
        source="fred",
        series_id=spec.series_id,
        level=spec.level,
        units=spec.units,
        frequency=spec.frequency,
        fetched_at=dt.datetime.utcnow().isoformat(timespec="seconds") + "Z",
        transform=None,
    )


# ─────────────────────────  #2 阶段1：ALFRED vintage（加法，不动上方 revised 路径）
def fetch_observations_vintage(
    series_id: str, asof: str, obs_start: str, obs_end: str | None = None,
) -> list[dict]:
    """ALFRED point-in-time：返回 `asof` 当日**已发布**的 vintage 观测。

    realtime_start=realtime_end=asof → ALFRED 给出"asof 当时现行"的那个版本
    （首发布/当时值），非最新修订值。**不触碰 fetch_series（revised 路径原样）**——
    纯加法，仅供 vintage 轨。返回原始 observations [{date,value,...}]。
    """
    payload = _http_get("/series/observations", {
        "series_id": series_id,
        "sort_order": "asc",
        "limit": 100000,
        "realtime_start": asof,
        "realtime_end": asof,
        "observation_start": obs_start,
        "observation_end": obs_end or asof,
    })
    return payload.get("observations", [])
