"""Caldara-Iacoviello GPR (Geopolitical Risk) index adapter.

Source: https://www.matteoiacoviello.com/gpr.htm
Monthly + daily data published as .xls files (Excel binary). No API key.

Two variables we surface:
  - gpr_index       (monthly raw GPR)
  - gpr_30d_avg     (daily, trailing 30-day mean)

The site occasionally renames files; we try a few common URL patterns and
keep working as long as one resolves.
"""

from __future__ import annotations

import datetime as dt
import io

import requests

try:
    import xlrd
    _XLRD_AVAILABLE = True
except ImportError:
    _XLRD_AVAILABLE = False

from ..schema import FactValue, TimeSeries, VariableSpec

GPR_MONTHLY_URLS = [
    "https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls",
    "https://www.matteoiacoviello.com/gpr_files/gpr_web_latest.xls",
]
GPR_DAILY_URLS = [
    "https://www.matteoiacoviello.com/gpr_files/data_gpr_daily_recent.xls",
    "https://www.matteoiacoviello.com/gpr_files/gpr_daily_recent.xls",
]


def _try_get(urls: list[str]) -> bytes | None:
    for u in urls:
        try:
            r = requests.get(u, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and len(r.content) > 200:
                return r.content
        except Exception:
            continue
    return None


def _parse_xls(blob: bytes) -> list[tuple[dt.date, float]]:
    """Parse a Caldara-Iacoviello .xls sheet.

    Convention: first sheet, column A = date (Excel serial or 'YYYYmm'
    string), column B (or first non-date numeric column) = GPR value.
    """
    if not _XLRD_AVAILABLE:
        return []
    try:
        book = xlrd.open_workbook(file_contents=blob)
    except Exception:
        return []
    sheet = book.sheet_by_index(0)
    if sheet.nrows < 2:
        return []

    # Heuristic: scan header row for the GPR column
    header = [str(sheet.cell_value(0, c)).strip().lower() for c in range(sheet.ncols)]
    date_col = 0
    gpr_col = 1
    for i, h in enumerate(header):
        if h in ("date", "month", "obs", "obs_date"):
            date_col = i
        elif h == "gpr" or h.startswith("gpr_"):
            gpr_col = i
            break

    rows: list[tuple[dt.date, float]] = []
    for r in range(1, sheet.nrows):
        try:
            raw_date = sheet.cell_value(r, date_col)
            raw_val = sheet.cell_value(r, gpr_col)
            if isinstance(raw_date, float):
                # Excel serial date
                tup = xlrd.xldate_as_tuple(raw_date, book.datemode)
                d = dt.date(tup[0], tup[1], tup[2])
            elif isinstance(raw_date, str):
                # Try YYYYmm or YYYY-MM-DD
                s = raw_date.strip()
                if len(s) == 6 and s.isdigit():
                    d = dt.date(int(s[:4]), int(s[4:]), 1)
                else:
                    d = dt.date.fromisoformat(s[:10])
            else:
                continue
            v = float(raw_val)
            if v != v:  # NaN
                continue
            rows.append((d, v))
        except Exception:
            continue
    return rows


def _thirty_day_avg(rows: list[tuple[dt.date, float]]) -> list[tuple[dt.date, float | None]]:
    """Rolling 30-day mean from a daily series."""
    out: list[tuple[dt.date, float | None]] = []
    for i, (d, _) in enumerate(rows):
        start = d - dt.timedelta(days=30)
        window = [v for (dd, v) in rows[: i + 1] if dd >= start]
        if not window:
            out.append((d, None))
        else:
            out.append((d, sum(window) / len(window)))
    return out


def fetch_series(spec: VariableSpec, start: str | None = None, end: str | None = None, limit: int = 10000) -> TimeSeries:
    if spec.series_id == "gpr":
        blob = _try_get(GPR_MONTHLY_URLS)
    elif spec.series_id == "gpr_daily":
        blob = _try_get(GPR_DAILY_URLS)
    else:
        raise ValueError(f"unknown gpr series_id: {spec.series_id}")
    if blob is None:
        # Endpoint unavailable today — return empty series rather than crash
        return TimeSeries(
            var_id=spec.var_id, level=spec.level, units=spec.units,
            frequency=spec.frequency, source="gpr", series_id=spec.series_id, values=[],
        )

    rows = _parse_xls(blob)
    if start:
        start_d = dt.date.fromisoformat(start)
        rows = [r for r in rows if r[0] >= start_d]
    if end:
        end_d = dt.date.fromisoformat(end)
        rows = [r for r in rows if r[0] <= end_d]

    if spec.transform == "30d_avg":
        smoothed = _thirty_day_avg(rows)
        derived = [(d, v) for d, v in smoothed]
    else:
        derived = [(d, v) for d, v in rows]

    fetched_at = dt.datetime.utcnow().isoformat(timespec="seconds") + "Z"
    values = [
        FactValue(
            var_id=spec.var_id,
            value=v,
            asof=d.isoformat(),
            source="gpr",
            series_id=spec.series_id,
            level=spec.level,
            units=spec.units,
            frequency=spec.frequency,
            fetched_at=fetched_at,
            transform=spec.transform,
        )
        for d, v in derived[-limit:]
    ]
    return TimeSeries(
        var_id=spec.var_id, level=spec.level, units=spec.units,
        frequency=spec.frequency, source="gpr", series_id=spec.series_id, values=values,
    )


def fetch_latest(spec: VariableSpec) -> FactValue | None:
    ts = fetch_series(spec)
    return ts.values[-1] if ts.values else None
