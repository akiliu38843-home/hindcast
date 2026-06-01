"""OFAC Recent Actions adapter — scrape the HTML page since no RSS exists.

Source: https://ofac.treasury.gov/recent-actions
Each row on the page is one designation / general license / FAQ update.
"""

from __future__ import annotations

import datetime as dt
import re

import requests

from ..schema import EventRecord
from ._common import event_id, fetched_now

PAGE_URL = "https://ofac.treasury.gov/recent-actions"


def fetch_recent(limit: int = 50) -> list[EventRecord]:
    try:
        r = requests.get(
            PAGE_URL, timeout=30,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if r.status_code != 200:
            return []
        html = r.text
    except Exception:
        return []

    # OFAC's HTML rows have a pattern: a date + a link wrapping the headline.
    # Regex pattern is brittle but adequate for v0.1.
    out: list[EventRecord] = []
    now = fetched_now()
    # Match rows: <time datetime="YYYY-MM-DD">...</time> ... <a href="...">title</a>
    row_re = re.compile(
        r'<time[^>]*datetime="(\d{4}-\d{2}-\d{2})"[^>]*>.*?</time>.*?'
        r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        re.DOTALL,
    )
    for m in row_re.finditer(html):
        if len(out) >= limit:
            break
        date = m.group(1)
        url = m.group(2)
        title = re.sub(r"<[^>]+>", "", m.group(3)).strip()
        if not title or len(title) < 8:
            continue
        if url.startswith("/"):
            url = "https://ofac.treasury.gov" + url
        out.append(
            EventRecord(
                event_id=event_id(date, "ofac_actions", title),
                date=date,
                source="ofac_actions",
                headline=title,
                body="",
                url=url,
                tags=[],
                signal_impacts={},
                fetched_at=now,
            )
        )
    return out
