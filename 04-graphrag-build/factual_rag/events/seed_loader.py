"""Curated historical event seed — fills the pre-RSS-era gap.

RSS adapters (fed/ecb/ustr/boe/gdelt) only return the latest ~20-50 items,
so backtest event windows at historical anchors (1971 Nixon … 2022 Russia)
are empty. This module hand-curates the well-documented key events in the
±30-day window around each of hindcast's 8 backtest anchors.

These are FACTUAL, widely-documented macro events (not opinions). Source is
tagged `historical_seed`. Loaded into the same month-bucketed JSONL cache
the RSS path uses, so `client.near(asof=...)` works uniformly.

Run:
    ./venv/bin/python -m factual_rag.events.seed_loader            # load into cache
    ./venv/bin/python -m factual_rag.events.seed_loader --dry-run  # preview
"""

from __future__ import annotations

import argparse
import sys

from . import cache
from .schema import EventRecord
from .sources._common import event_id, fetched_now

# (date, headline, body, tags, signal_impacts)
# Windows are ±~30d around each anchor. Facts are well-documented public
# record. signal_impacts uses the same var_id taxonomy as the tagger.
_SEED: list[tuple[str, str, str, list[str], dict[str, str]]] = [
    # Intentionally EMPTY.
    #
    # Historical events now come from real data platforms, not hand-writing:
    #   ≥ 2017       → GDELT 2.0 DOC API        (factual_rag/events/sources/gdelt.py)
    #   1979-04…2017 → GDELT 1.0 Events DB      (factual_rag/events/sources/gdelt1.py)
    #   2003+        → Fed FOMC statement scrape (scripts/scrape_fed_historical.py)
    #
    # pre-1979-04 (1971 Nixon shock / 1973 oil embargo): NO free structured
    # event database goes back that far (GDELT 1.0 starts 1979-04; Reuters/
    # Bloomberg historical archives are paywalled). Left genuinely blank by
    # design rather than hand-curated. Run client.backfill_window(asof) to
    # pull platform data for any anchor >= 1979-04.
]


def build_records() -> list[EventRecord]:
    now = fetched_now()
    out: list[EventRecord] = []
    for date, headline, body, tags, impacts in _SEED:
        out.append(
            EventRecord(
                event_id=event_id(date, "historical_seed", headline),
                date=date,
                source="historical_seed",
                headline=headline,
                body=body,
                url="",
                tags=tags,  # type: ignore[arg-type]
                signal_impacts=impacts,
                fetched_at=now,
            )
        )
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    records = build_records()
    print(f"Historical seed: {len(records)} curated events across 8 backtest anchors")
    by_year: dict[str, int] = {}
    for r in records:
        y = r.date[:4]
        by_year[y] = by_year.get(y, 0) + 1
    for y in sorted(by_year):
        print(f"  {y}: {by_year[y]} events")

    if args.dry_run:
        print("\n(dry-run — not written)")
        for r in records[:5]:
            print(f"  [{r.date}] {r.headline[:70]}")
        return 0

    added = cache.append(records)
    print(f"\n✓ Loaded {added} new events into cache (idempotent — re-runs add 0)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
