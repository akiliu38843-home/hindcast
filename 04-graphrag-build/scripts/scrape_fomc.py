"""Scrape FOMC minutes from federalreserve.gov.

Strategy:
  - Walk yearly calendar pages (fomccalendars.htm has only 2 years; older
    years live at /monetarypolicy/fomchistorical{YYYY}.htm)
  - For each meeting, GET fomcminutes{YYYYMMDD}.htm
  - Strip HTML → plain text → concatenate-per-year → save as
    corpus/monetarist/fomc_minutes_{YYYY}.md
  - frontmatter sidecar so add_frontmatter.py can pick it up

Default: last 10 years (2016-2026). Use --years to extend.

Run:
    ./venv/bin/python scripts/scrape_fomc.py --years 2016-2026
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import requests

CORPUS = Path(__file__).resolve().parent.parent / "corpus" / "monetarist"

CALENDAR_RECENT = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
CALENDAR_HISTORICAL = "https://www.federalreserve.gov/monetarypolicy/fomchistorical{year}.htm"
MINUTES_URL = "https://www.federalreserve.gov/monetarypolicy/fomcminutes{date}.htm"

UA = "Hindcast-FactualRAG/0.1"


def _get(url: str) -> str | None:
    try:
        r = requests.get(url, timeout=30, headers={"User-Agent": UA})
        if r.status_code == 200 and len(r.text) > 500:
            return r.text
    except Exception:
        pass
    return None


def _extract_minutes_dates(html: str) -> list[str]:
    """Find all `fomcminutesYYYYMMDD.htm` URLs in the page."""
    return list(set(re.findall(r"fomcminutes(\d{8})\.htm", html)))


def _strip_html(html: str) -> str:
    """Crude HTML → text. Sufficient for Fed's plain-style pages."""
    # Drop scripts/styles
    html = re.sub(r"<script[^>]*>.*?</script>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r"<style[^>]*>.*?</style>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    # Replace tags with whitespace
    html = re.sub(r"<[^>]+>", " ", html)
    html = re.sub(r"&nbsp;", " ", html)
    html = re.sub(r"&amp;", "&", html)
    html = re.sub(r"&[a-z]+;", " ", html)
    html = re.sub(r"\s+", " ", html)
    return html.strip()


def scrape_year(year: int) -> list[tuple[str, str]]:
    """Return [(YYYYMMDD, text)] for each minutes meeting in that year."""
    # Try recent calendar first, then historical
    sources = [_get(CALENDAR_RECENT), _get(CALENDAR_HISTORICAL.format(year=year))]
    all_html = "\n".join(s for s in sources if s)
    dates = sorted(d for d in _extract_minutes_dates(all_html) if d.startswith(str(year)))

    out: list[tuple[str, str]] = []
    for d in dates:
        url = MINUTES_URL.format(date=d)
        html = _get(url)
        if not html:
            continue
        text = _strip_html(html)
        if len(text) < 2000:    # likely a stub / re-redirect
            continue
        out.append((d, text))
        time.sleep(0.5)  # be polite
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", default="2016-2026", help="e.g. 2016-2026")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    lo, hi = args.years.split("-")
    years = list(range(int(lo), int(hi) + 1))
    print(f"Scraping FOMC minutes for {len(years)} years: {years[0]}–{years[-1]}")

    CORPUS.mkdir(parents=True, exist_ok=True)
    total = 0
    for y in years:
        out_path = CORPUS / f"fomc_minutes_{y}.md"
        meta_path = CORPUS / f"fomc_minutes_{y}.metadata.json"
        if out_path.exists() and out_path.stat().st_size > 10000:
            print(f"  {y}: skip (already have)")
            continue
        meetings = scrape_year(y)
        if not meetings:
            print(f"  {y}: no minutes found")
            continue
        # Concatenate all year's minutes into one .md
        chunks: list[str] = [f"# FOMC Minutes {y}\n"]
        for d, text in meetings:
            chunks.append(f"\n\n## Meeting {d}\n\n{text[:50000]}")  # cap per meeting to avoid runaway
        body = "\n".join(chunks)
        if args.dry_run:
            print(f"  {y}: would write {len(meetings)} meetings, {len(body)} bytes")
            continue
        out_path.write_text(body)
        meta = {
            "school": "monetarist",
            "doc_id": f"fomc_minutes_{y}",
            "title": f"FOMC Minutes {y} (concatenated)",
            "author": "Federal Reserve Open Market Committee",
            "year": y,
            "source": "fed_scrape",
            "meetings": len(meetings),
        }
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
        print(f"  {y}: {len(meetings)} meetings → {out_path.name} ({len(body)} bytes)")
        total += len(meetings)
        time.sleep(0.5)

    print(f"\nDone. Total {total} meetings scraped across {len(years)} years.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
