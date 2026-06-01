"""Yahoo Finance adapter — XAU/USD, BTC/USD, FX, oil, commodities.

No API key. Uses the `yfinance` library which handles Yahoo's crumb cookie
(the legacy v7 download endpoint was deprecated mid-2023).

Series IDs are Yahoo tickers:
  GC=F        gold futures (continuous)
  BTC-USD     Bitcoin
  CNH=X       USD/CNH offshore
  CL=F        WTI crude futures
"""

from __future__ import annotations

import datetime as dt

import requests

try:
    import yfinance as yf
    _YF_AVAILABLE = True
except ImportError:
    _YF_AVAILABLE = False

from ..schema import FactValue, TimeSeries, VariableSpec


def fetch_series(
    spec: VariableSpec,
    start: str | None = None,
    end: str | None = None,
    limit: int = 10000,
) -> TimeSeries:
    if not _YF_AVAILABLE:
        return TimeSeries(
            var_id=spec.var_id, level=spec.level, units=spec.units,
            frequency=spec.frequency, source="yahoo", series_id=spec.series_id, values=[],
        )

    start_d = dt.date.fromisoformat(start) if start else dt.date(2010, 1, 1)
    end_d = dt.date.fromisoformat(end) if end else dt.date.today()

    rows: list[tuple[dt.date, float]] = []
    try:
        df = yf.download(
            spec.series_id,
            start=start_d.isoformat(),
            end=(end_d + dt.timedelta(days=1)).isoformat(),
            progress=False,
            auto_adjust=True,
            threads=False,
        )
        if df is None or df.empty:
            return TimeSeries(
                var_id=spec.var_id, level=spec.level, units=spec.units,
                frequency=spec.frequency, source="yahoo", series_id=spec.series_id, values=[],
            )
        close_col = "Close" if "Close" in df.columns else df.columns[-1]
        # yfinance returns MultiIndex if you pass a list; for single ticker
        # it's flat. Defensive: drop a level if present.
        try:
            series = df[close_col]
            if hasattr(series, "columns"):
                series = series.iloc[:, 0]
        except Exception:
            series = df.iloc[:, -1]
        for idx, val in series.items():
            try:
                d = idx.date() if hasattr(idx, "date") else dt.date.fromisoformat(str(idx)[:10])
                v = float(val)
                if v != v:  # NaN
                    continue
                rows.append((d, v))
            except Exception:
                continue
    except Exception:
        return TimeSeries(
            var_id=spec.var_id, level=spec.level, units=spec.units,
            frequency=spec.frequency, source="yahoo", series_id=spec.series_id, values=[],
        )

    fetched_at = dt.datetime.utcnow().isoformat(timespec="seconds") + "Z"
    values = [
        FactValue(
            var_id=spec.var_id, value=v, asof=d.isoformat(),
            source="yahoo", series_id=spec.series_id,
            level=spec.level, units=spec.units, frequency=spec.frequency,
            fetched_at=fetched_at, transform=spec.transform,
        )
        for d, v in rows[-limit:]
    ]
    return TimeSeries(
        var_id=spec.var_id, level=spec.level, units=spec.units,
        frequency=spec.frequency, source="yahoo", series_id=spec.series_id, values=values,
    )


def fetch_latest(spec: VariableSpec) -> FactValue | None:
    today = dt.date.today()
    ts = fetch_series(spec, start=(today - dt.timedelta(days=10)).isoformat())
    return ts.values[-1] if ts.values else None
