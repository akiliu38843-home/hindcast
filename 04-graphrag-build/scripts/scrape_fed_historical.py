"""Backfill historical FOMC statements into the events layer.

The RSS adapter (fed_fomc) only returns the latest ~20 press releases.
For backtest windows at 2008 / 2018 / 2020 / 2022 we need the actual FOMC
rate-decision statements from those dates.

federalreserve.gov structure:
  - fomchistorical{YYYY}.htm    → lists fomcminutesYYYYMMDD.htm (meeting dates)
  - fomccalendars.htm           → recent 2 years' meeting dates
  - newsevents/pressreleases/monetary{YYYYMMDD}a.htm → the STATEMENT
    (concise rate-decision text — what we want as an event)

Output: appended into factual_rag/events/cache/<...> under source=fed_fomc,
tagged + idempotent (re-runs add 0).

Run (from 04-graphrag-build/):
    ./venv/bin/python scripts/scrape_fed_historical.py --years 2003-2026
    ./venv/bin/python scripts/scrape_fed_historical.py --years 2007-2009  # just GFC
"""

from __future__ import annotations

import argparse
import re
import sys
import time

import requests

sys.path.insert(0, ".")
from factual_rag.events import cache, tagger
from factual_rag.events.schema import EventRecord
from factual_rag.events.sources._common import event_id, fetched_now

UA = "Hindcast-FactualRAG/0.1"
CAL_RECENT = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
CAL_HIST = "https://www.federalreserve.gov/monetarypolicy/fomchistorical{y}.htm"
STMT = "https://www.federalreserve.gov/newsevents/pressreleases/monetary{d}a.htm"


def _get(url: str) -> str | None:
    try:
        r = requests.get(url, timeout=30, headers={"User-Agent": UA})
        return r.text if r.status_code == 200 and len(r.text) > 400 else None
    except Exception:
        return None


def _meeting_dates(year: int) -> list[str]:
    """YYYYMMDD strings for that year's FOMC meetings (from minutes links)."""
    html = "\n".join(
        h for h in (_get(CAL_RECENT), _get(CAL_HIST.format(y=year))) if h
    )
    dates = set(re.findall(r"fomcminutes(\d{8})\.htm", html))
    return sorted(d for d in dates if d.startswith(str(year)))


def _strip(html: str) -> str:
    html = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.DOTALL | re.I)
    html = re.sub(r"<[^>]+>", " ", html)
    html = re.sub(r"&nbsp;|&amp;|&[a-z]+;", " ", html)
    return re.sub(r"\s+", " ", html).strip()


def _headline(date: str, body: str) -> str:
    b = body.lower()
    yyyy, mm, dd = date[:4], date[4:6], date[6:8]
    if "raise" in b or "increase" in b and "target" in b:
        action = "raises target range"
    elif "lower" in b or ("reduce" in b and "target" in b) or "cut" in b:
        action = "lowers target range"
    elif "maintain" in b or "keep" in b or "unchanged" in b:
        action = "maintains target range"
    else:
        action = "policy statement"
    return f"FOMC {action} ({yyyy}-{mm}-{dd})"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", default="2003-2026")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    lo, hi = (int(x) for x in args.years.split("-"))
    years = range(lo, hi + 1)
    print(f"FOMC statement backfill {lo}–{hi}")

    records: list[EventRecord] = []
    now = fetched_now()
    for y in years:
        dates = _meeting_dates(y)
        if not dates:
            print(f"  {y}: no meeting dates found")
            continue
        got = 0
        for d in dates:
            html = _get(STMT.format(d=d))
            if not html:
                continue
            body = _strip(html)[:4000]
            if len(body) < 400:
                continue
            iso = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
            hl = _headline(d, body)
            records.append(
                EventRecord(
                    event_id=event_id(iso, "fed_fomc", hl),
                    date=iso,
                    source="fed_fomc",
                    headline=hl,
                    body=body,
                    url=STMT.format(d=d),
                    tags=[],
                    signal_impacts={},
                    fetched_at=now,
                )
            )
            got += 1
            time.sleep(0.4)
        print(f"  {y}: {got} statements")

    if not records:
        print("nothing fetched")
        return 1

    tagged = tagger.tag_all(records)
    print(f"\nTotal fetched: {len(tagged)} FOMC statements")
    if args.dry_run:
        for r in tagged[:6]:
            print(f"  [{r.date}] {r.headline}  tags={r.tags}")
        print("(dry-run — not written)")
        return 0
    added = cache.append(tagged)
    print(f"✓ appended {added} new events (source=fed_fomc, idempotent)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
