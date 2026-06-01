"""GDELT DOC 2.0 adapter — geopolitical / macro news article aggregator.

Source: https://api.gdeltproject.org/api/v2/doc/doc
Free, no key. Rate limit: 1 request / 5 seconds.

GDELT indexes worldwide news 24/7. We query it on 6 macro-relevant topics
to fill the gap our authoritative-source RSS (Fed/ECB/USTR) can't cover —
specifically wars, regional crises, election aftermaths, OPEC moves,
shipping disruptions, etc.

For each topic we fire one query (5s gap required) and dedup by URL
across topics. Returns EventRecords.

Note: GDELT artlist doesn't include `tone` directly in the response —
that's only via `mode=tonechart` or separate calls. For v0.1 we rely on
the tagger (rule-based regex on title) to assign tags. Tone-based
filtering can be added in v0.2 if needed.
"""

from __future__ import annotations

import datetime as dt
import time
import urllib.parse

import requests

from ..schema import EventRecord
from ._common import event_id, fetched_now

API_BASE = "https://api.gdeltproject.org/api/v2/doc/doc"
RATE_LIMIT_SECONDS = 5.5  # GDELT requires 5s; pad a bit

# Curated queries — keywords mapped to our tag taxonomy. GDELT's query
# parser rejects "too common" terms when combined with OR / multi-quoted
# strings; single-keyword form is more reliable.
TOPIC_QUERIES: list[tuple[str, str]] = [
    # (gdelt_query_string, hint_for_tagger)
    ('tariff sourcelang:eng', "tariff"),
    ('sanctions sourcelang:eng', "sanctions"),
    ('"Federal Reserve" sourcelang:eng', "rate_decision"),
    ('"European Central Bank" sourcelang:eng', "rate_decision"),
    ('invasion sourcelang:eng', "geopolitical"),
    ('"debt ceiling" sourcelang:eng', "fiscal_policy"),
]


def _parse_seendate(s: str) -> str:
    """20260514T123000Z → 2026-05-14"""
    try:
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    except Exception:
        return dt.date.today().isoformat()


def _one_query(
    query: str,
    limit: int,
    start: str | None = None,
    end: str | None = None,
) -> list[dict]:
    params: dict[str, str] = {
        "query": query,
        "mode": "artlist",
        "format": "json",
        "maxrecords": str(min(limit, 75)),
    }
    if start and end:
        # GDELT DOC 2.0 historical window (coverage: 2017+).
        # Format YYYYMMDDHHMMSS.
        params["startdatetime"] = start.replace("-", "") + "000000"
        params["enddatetime"] = end.replace("-", "") + "235959"
    else:
        params["timespan"] = "7d"
    url = API_BASE + "?" + urllib.parse.urlencode(params)
    try:
        r = requests.get(
            url, timeout=20, headers={"User-Agent": "Hindcast-FactualRAG/0.1"}
        )
        if r.status_code != 200 or not r.text.startswith("{"):
            return []
        return r.json().get("articles", []) or []
    except Exception:
        return []


def fetch_recent(limit: int = 30) -> list[EventRecord]:
    """Query 6 topics in sequence, respecting the 5s rate limit.

    `limit` is per-topic; total returned is deduped across topics, capped
    at `limit * 6` but practically much less due to overlap.
    """
    seen_urls: set[str] = set()
    out: list[EventRecord] = []
    now = fetched_now()

    for query, _hint in TOPIC_QUERIES:
        articles = _one_query(query, limit=limit)
        for a in articles:
            url = a.get("url") or ""
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            title = (a.get("title") or "").strip()
            if not title:
                continue
            date = _parse_seendate(a.get("seendate", ""))
            domain = a.get("domain") or ""
            country = a.get("sourcecountry") or ""
            body = f"Source: {domain} ({country})"
            out.append(
                EventRecord(
                    event_id=event_id(date, "gdelt", title),
                    date=date,
                    source="gdelt",
                    headline=title,
                    body=body,
                    url=url,
                    tags=[],
                    signal_impacts={},
                    fetched_at=now,
                )
            )
        time.sleep(RATE_LIMIT_SECONDS)

    return out[: limit * 6]


def fetch_window(start: str, end: str, limit: int = 30) -> list[EventRecord]:
    """Historical backfill — query the 6 macro topics for a fixed date
    window [start, end] (YYYY-MM-DD). GDELT DOC 2.0 covers 2017+; older
    windows return empty (use the curated historical_seed for pre-2017).
    """
    seen_urls: set[str] = set()
    out: list[EventRecord] = []
    now = fetched_now()
    for query, _hint in TOPIC_QUERIES:
        articles = _one_query(query, limit=limit, start=start, end=end)
        for a in articles:
            url = a.get("url") or ""
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            title = (a.get("title") or "").strip()
            if not title:
                continue
            date = _parse_seendate(a.get("seendate", ""))
            domain = a.get("domain") or ""
            country = a.get("sourcecountry") or ""
            out.append(
                EventRecord(
                    event_id=event_id(date, "gdelt", title),
                    date=date,
                    source="gdelt",
                    headline=title,
                    body=f"Source: {domain} ({country})",
                    url=url,
                    tags=[],
                    signal_impacts={},
                    fetched_at=now,
                )
            )
        time.sleep(RATE_LIMIT_SECONDS)
    return out[: limit * 6]
