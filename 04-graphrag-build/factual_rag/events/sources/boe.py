"""Bank of England news adapter.

Feed: https://www.bankofengland.co.uk/news/news-rss
Covers MPC decisions, FPC announcements, Bank Rate changes.
"""

from __future__ import annotations

from ..schema import EventRecord
from ._common import event_id, fetch_rss, fetched_now, to_iso_date, _strip_html

FEED_URL = "https://www.bankofengland.co.uk/news/news-rss"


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
                event_id=event_id(date, "boe", title),
                date=date,
                source="boe",
                headline=title,
                body=body,
                url=url,
                tags=[],
                signal_impacts={},
                fetched_at=now,
            )
        )
    return out
