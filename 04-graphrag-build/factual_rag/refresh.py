"""Cron entry — refresh factual_rag cache (numeric + events).

Designed to be run from launchd / cron. Refreshes both:
  - Numeric variables (FRED / Yahoo / GPR / OFAC) — TTL-aware
  - Event RSS feeds (Fed / ECB / USTR / OFAC / BoE) — always fresh fetch

Logs to stdout (launchd captures to logs/factual-refresh.out.log).

Usage:
    ./venv/bin/python -m factual_rag.refresh                  # both layers, TTL-aware
    ./venv/bin/python -m factual_rag.refresh --force          # ignore TTL on numeric
    ./venv/bin/python -m factual_rag.refresh --level L1_cb_rate
    ./venv/bin/python -m factual_rag.refresh --no-events      # numeric only
    ./venv/bin/python -m factual_rag.refresh --events-only    # events only
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys

import requests

from . import client


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="ignore TTL, refetch all")
    ap.add_argument("--level", default=None, help="L0_exogenous | L1_cb_rate | L2_asset_observation")
    ap.add_argument("--no-events", action="store_true", help="skip events refresh")
    ap.add_argument("--events-only", action="store_true", help="skip numeric refresh")
    args = ap.parse_args(argv)

    started = dt.datetime.utcnow()
    print(f"== factual_rag refresh {started.isoformat()}Z ==")
    print(f"  force={args.force} level={args.level or '(all)'}")
    print(f"  events: {'skipped' if args.no_events else 'included'}")
    print()

    err_total = 0

    if not args.events_only:
        reg = client.load_registry()
        n_total = len(reg.variables) if not args.level else sum(
            1 for v in reg.variables.values() if v.level == args.level
        )
        print(f"── Numeric layer: {n_total} variables ──")
        res = client.refresh_all(registry=reg, level=args.level, force=args.force)
        ok = sum(1 for v in res.values() if v.startswith("ok"))
        empty = sum(1 for v in res.values() if v == "empty")
        err = sum(1 for v in res.values() if v == "error")
        for vid, st in res.items():
            print(f"  {vid:30s} {st}")
        print(f"  → ok={ok} empty={empty} err={err}")
        err_total += err
        print()

    if not args.no_events:
        try:
            from .events import client as events_client
            print("── Event layer: 5 RSS sources ──")
            er = events_client.refresh_all(limit=50)
            for src, info in er.items():
                line = f"  {src:15s} {info.get('status', '?'):8s}"
                if "fetched" in info:
                    line += f" fetched={info['fetched']} added={info['added']}"
                print(line)
                if info.get("status", "").startswith("error"):
                    err_total += 1
        except Exception as e:
            print(f"  events refresh failed: {e!s}")
            err_total += 1
        print()

    elapsed = (dt.datetime.utcnow() - started).total_seconds()
    print(f"== done in {elapsed:.1f}s — total errors={err_total} ==")

    return 0 if err_total == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
