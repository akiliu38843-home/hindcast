"""ECB press releases adapter.

Feed: https://www.ecb.europa.eu/rss/press.html  (file is RSS despite .html ext)
Covers monetary policy decisions, Lagarde press conferences, governing council.
"""

from __future__ import annotations

from ..schema import EventRecord
from ._common import event_id, fetch_rss, fetched_now, to_iso_date, _strip_html

FEED_URL = "https://www.ecb.europa.eu/rss/press.html"


def fetch_recent(limit: int = 50) -> list[EventRecord]:
    entries = fetch_rss(FEED_URL)
    out: list[EventRecord] = []
    now = fetched_now()
    for e in entries[:limit]:
        title = (e.get("title") or "").strip()
        if not title:
            continue
        date = to_iso_date(e.get("published_parsed") or e.get("updated_parsed"))
        body = _strip_html(e.get("summary") or e.get("description") or "")[:2000]
        url = e.get("link") or ""
        out.append(
            EventRecord(
                event_id=event_id(date, "ecb_press", title),
                date=date,
                source="ecb_press",
                headline=title,
                body=body,
                url=url,
                tags=[],
                signal_impacts={},
                fetched_at=now,
            )
        )
    return out
