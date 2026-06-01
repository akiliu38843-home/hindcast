"""Shared RSS-fetching plumbing for all event source adapters."""

from __future__ import annotations

import datetime as dt
import hashlib
import re

import feedparser
import requests

USER_AGENT = "Hindcast-FactualRAG/0.1"
HTTP_TIMEOUT = 30


def fetch_rss(url: str) -> list[dict]:
    """Pull an RSS/Atom feed and return its entries as plain dicts.

    Handles redirects and 404 by returning empty list.
    """
    try:
        r = requests.get(
            url, timeout=HTTP_TIMEOUT,
            headers={"User-Agent": USER_AGENT}, allow_redirects=True,
        )
        if r.status_code != 200 or not r.content:
            return []
        parsed = feedparser.parse(r.content)
        return [dict(e) for e in parsed.entries]
    except Exception:
        return []


def _strip_html(s: str) -> str:
    """Crude HTML strip — preserve text, collapse whitespace."""
    if not s:
        return ""
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"&\w+;", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def event_id(date: str, source: str, headline: str) -> str:
    """Stable hash for dedup."""
    seed = f"{date}|{source}|{headline[:80]}"
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:16]


def to_iso_date(struct_time) -> str:
    """Convert feedparser's struct_time (or string) to YYYY-MM-DD."""
    if struct_time is None:
        return dt.date.today().isoformat()
    try:
        if hasattr(struct_time, "tm_year"):
            return dt.date(struct_time.tm_year, struct_time.tm_mon, struct_time.tm_mday).isoformat()
        if isinstance(struct_time, str):
            return dt.date.fromisoformat(struct_time[:10]).isoformat()
    except Exception:
        pass
    return dt.date.today().isoformat()


def fetched_now() -> str:
    return dt.datetime.utcnow().isoformat(timespec="seconds") + "Z"
