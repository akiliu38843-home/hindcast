"""OFAC SDN list adapter — count + recent-additions delta.

Source: https://sanctionslistservice.ofac.treas.gov/changes/latest (full
list ZIP/CSV). For v0.1 we go a simpler route — pull the daily-published
SDN.CSV and count rows (each row = one entity).

Series IDs:
  SDN_LIST       cumulative count of designated entities (level)
  SDN_DELTA      30-day rolling count of NEW designations
"""

from __future__ import annotations

import csv
import datetime as dt
import io

import requests

from ..schema import FactValue, TimeSeries, VariableSpec

# OFAC publishes the full SDN list as SDN.CSV. The header sometimes appears
# without an explicit date column; entities have an "_id" but no
# designation date in this file. For a true daily history we'd need to pull
# /changes/. v0.1 uses the snapshot as today's count, and falls back
# gracefully if the URL changes.
SDN_LIST_URLS = [
    "https://www.treasury.gov/ofac/downloads/sdn.csv",
    "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.CSV",
]


def _try_get(urls: list[str]) -> bytes | None:
    for u in urls:
        try:
            r = requests.get(u, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and len(r.content) > 1000:
                return r.content
        except Exception:
            continue
    return None


def fetch_series(spec: VariableSpec, start: str | None = None, end: str | None = None, limit: int = 10000) -> TimeSeries:
    blob = _try_get(SDN_LIST_URLS)
    fetched_at = dt.datetime.utcnow().isoformat(timespec="seconds") + "Z"
    today = dt.date.today().isoformat()

    if blob is None:
        return TimeSeries(
            var_id=spec.var_id, level=spec.level, units=spec.units,
            frequency=spec.frequency, source="ofac", series_id=spec.series_id, values=[],
        )

    text = blob.decode("utf-8", errors="replace")
    # SDN.CSV has no header line — each row is one entity record.
    # Just count non-empty lines.
    lines = [ln for ln in text.splitlines() if ln.strip()]
    count = len(lines)

    if spec.series_id == "SDN_LIST":
        value: float | None = float(count)
    elif spec.series_id == "SDN_DELTA":
        # We don't have history in this single snapshot. v0.1 returns
        # None; v0.2 will use /changes/ feed for true delta.
        value = None
    else:
        value = None

    fv = FactValue(
        var_id=spec.var_id, value=value, asof=today,
        source="ofac", series_id=spec.series_id,
        level=spec.level, units=spec.units, frequency=spec.frequency,
        fetched_at=fetched_at, transform=spec.transform,
    )
    return TimeSeries(
        var_id=spec.var_id, level=spec.level, units=spec.units,
        frequency=spec.frequency, source="ofac", series_id=spec.series_id, values=[fv],
    )


def fetch_latest(spec: VariableSpec) -> FactValue | None:
    ts = fetch_series(spec)
    return ts.values[-1] if ts.values else None
