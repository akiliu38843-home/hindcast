"""Discover frontier papers per school via OpenAlex API.

OpenAlex is free, no API key needed, generous rate limits, has full
metadata for ~250M papers including economics. Filters here:
  - is_oa:true (open access only — we can actually download)
  - works with PDF URL
  - sorts by citation count

For each school, runs a set of targeted queries that map to:
  - The school's foundational concepts
  - The hindcast W3 failure points (1992 / 2018 / 2020 / 2022)

Output: structured shortlist saved to `corpus/_candidates_<school>.json`
plus a console table for human review.

Usage:
    ./venv/bin/python scripts/find_papers.py --school austrian
    ./venv/bin/python scripts/find_papers.py --all
    ./venv/bin/python scripts/find_papers.py --school monetarist --queries "ERM 1992,Black Wednesday"

Then to download a specific candidate:
    ./venv/bin/python scripts/find_papers.py --download <openalex_id> --school austrian
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
from pathlib import Path

import requests

OPENALEX = "https://api.openalex.org/works"

# Curated queries per school. Aimed at:
#  - foundational modern restatements of the school
#  - failure-case-relevant topics
SCHOOL_QUERIES: dict[str, list[str]] = {
    "austrian": [
        '"Austrian business cycle theory"',
        '"Mises Institute" monetary',
        '"sound money" gold standard',
        '"Hayek" currency competition',
        'fractional reserve banking Austrian',
    ],
    "monetarist": [
        '"currency crisis" speculative attack ERM',
        '"quantity theory of money" inflation',
        '"velocity of money" decline',
        '"Friedman rule" monetary policy',
        '"NGDP targeting" nominal',
    ],
    "keynesian": [
        '"Modern Monetary Theory" fiscal',
        '"liquidity trap" zero lower bound',
        '"Minsky moment" financial fragility',
        '"fiscal multiplier" recession',
        '"functional finance" sovereign',
    ],
    "rational_expectations": [
        '"geopolitical risk" index gold',
        '"Lucas critique" policy expectations',
        '"rational expectations" inflation',
        '"event study" monetary policy announcement',
        '"sanctions" financial markets expectations',
    ],
}

# Title/abstract keywords used to compute relevance score. A candidate
# scores N points for each keyword it matches in title or authors. Papers
# scoring 0 are dropped.
SCHOOL_KEYWORDS: dict[str, list[str]] = {
    "austrian": [
        "austrian", "mises", "hayek", "rothbard", "menger", "sound money",
        "business cycle", "fractional reserve", "gold standard", "fiat",
        "credit expansion", "malinvestment", "monetary",
    ],
    "monetarist": [
        "monetary", "friedman", "currency crisis", "speculative attack",
        "quantity theory", "money supply", "velocity", "ERM", "exchange rate",
        "inflation target", "ngdp", "quantitative easing",
    ],
    "keynesian": [
        "keynes", "krugman", "minsky", "fiscal", "multiplier", "liquidity trap",
        "aggregate demand", "modern monetary theory", "mmt", "stimulus",
        "deficit", "functional finance", "depression",
    ],
    "rational_expectations": [
        "rational expectations", "lucas", "sargent", "sims", "event study",
        "geopolitical risk", "expectations", "announcement", "priced",
        "credibility", "policy regime", "anticipated",
    ],
}

CANDIDATES_DIR = Path(__file__).resolve().parent.parent / "corpus" / "_candidates"


def _query(text: str, limit: int = 10) -> list[dict]:
    """One OpenAlex search request, OA-only, sorted by citation count."""
    params = {
        "search": text,
        "per-page": str(limit),
        "filter": "is_oa:true,type:article",
        "sort": "cited_by_count:desc",
    }
    url = OPENALEX + "?" + urllib.parse.urlencode(params)
    r = requests.get(url, timeout=30, headers={"User-Agent": "Hindcast/0.1"})
    r.raise_for_status()
    return r.json().get("results", []) or []


def _normalize(w: dict) -> dict:
    """Strip the OpenAlex response to fields we care about."""
    pdf = (w.get("open_access") or {}).get("oa_url")
    authors = [a["author"]["display_name"] for a in (w.get("authorships") or [])[:5]]
    return {
        "openalex_id": w.get("id"),
        "title": w.get("title", "").strip(),
        "year": w.get("publication_year"),
        "cited_by": w.get("cited_by_count", 0),
        "authors": authors,
        "pdf_url": pdf,
        "doi": w.get("doi"),
        "venue": ((w.get("primary_location") or {}).get("source") or {}).get("display_name"),
    }


def _relevance(p: dict, keywords: list[str]) -> int:
    """Count of keywords matching title or author surnames (lowercase)."""
    haystack = (p.get("title", "") or "").lower()
    for a in p.get("authors", []) or []:
        haystack += " " + (a or "").lower()
    return sum(1 for k in keywords if k in haystack)


def discover(school: str, queries: list[str] | None = None) -> list[dict]:
    queries = queries or SCHOOL_QUERIES.get(school, [])
    keywords = SCHOOL_KEYWORDS.get(school, [])
    seen_ids: set[str] = set()
    out: list[dict] = []
    for q in queries:
        try:
            results = _query(q, limit=10)
        except Exception as e:
            print(f"  ⚠ query failed: {q!r} — {e}", file=sys.stderr)
            continue
        for w in results:
            wid = w.get("id")
            if not wid or wid in seen_ids:
                continue
            seen_ids.add(wid)
            n = _normalize(w)
            n["matched_query"] = q
            n["relevance"] = _relevance(n, keywords)
            out.append(n)
        time.sleep(0.4)  # be nice to the API

    # Drop irrelevant papers (no keyword match).
    out = [p for p in out if p["relevance"] >= 1]

    # Composite score: relevance dominates, citations as tiebreaker.
    def _score(p: dict) -> float:
        rel = p["relevance"]
        c = p["cited_by"] or 0
        year = p.get("year") or 1900
        recency = max(0, year - 2000) / 25.0
        # Relevance is the dominant factor. Then log-citations + recency.
        import math
        return rel * 1000 + math.log10(1 + c) * 50 + recency * 25

    out.sort(key=_score, reverse=True)
    return out


def save_candidates(school: str, papers: list[dict]) -> Path:
    CANDIDATES_DIR.mkdir(parents=True, exist_ok=True)
    path = CANDIDATES_DIR / f"{school}.json"
    path.write_text(json.dumps(papers, ensure_ascii=False, indent=2))
    return path


def print_table(school: str, papers: list[dict], top: int = 12) -> None:
    print(f"\n══ {school} ══  ({len(papers)} relevant candidates after keyword filter)")
    print(f"  {'rel':>3s}  {'year':4s}  {'cited':>6s}  title")
    print(f"  {'-' * 3}  {'-' * 4}  {'-' * 6}  {'-' * 70}")
    for p in papers[:top]:
        title = p["title"][:70].replace("\n", " ")
        rel = p.get("relevance", 0)
        print(f"  {rel:>3}  {p.get('year', '?'):>4}  {p['cited_by']:>6}  {title}")
        if p.get("authors"):
            print(f"            authors: {', '.join(p['authors'][:3])}")
        oa_id = (p.get("openalex_id") or "").rsplit("/", 1)[-1]
        if p["pdf_url"]:
            print(f"            id={oa_id}  pdf={p['pdf_url'][:78]}")


def download_one(openalex_id: str, school: str) -> None:
    """Download a single paper by OpenAlex id into corpus/<school>/."""
    candidates_file = CANDIDATES_DIR / f"{school}.json"
    if not candidates_file.exists():
        sys.exit(f"no candidates file for {school}; run --school {school} first")
    papers = json.loads(candidates_file.read_text())
    # Accept either full URL ("https://openalex.org/W123") or bare id ("W123")
    p = next(
        (
            x for x in papers
            if x["openalex_id"] == openalex_id
            or (x["openalex_id"] or "").rsplit("/", 1)[-1] == openalex_id
        ),
        None,
    )
    if not p:
        sys.exit(f"id {openalex_id} not in candidates")
    if not p["pdf_url"]:
        sys.exit(f"no pdf_url for {openalex_id}")
    target_dir = Path(__file__).resolve().parent.parent / "corpus" / school
    safe_name = (
        (p.get("authors") or ["unknown"])[0].split()[-1].lower()
        + "_"
        + (p["title"][:40].lower().replace(" ", "_").replace("/", "_"))
        + f"_{p.get('year') or 'na'}.pdf"
    )
    safe_name = "".join(c for c in safe_name if c.isalnum() or c in "._-")[:80]
    out_path = target_dir / safe_name
    print(f"downloading {openalex_id} → {out_path}")
    r = requests.get(
        p["pdf_url"], timeout=120,
        headers={"User-Agent": "Mozilla/5.0"},
        allow_redirects=True,
    )
    r.raise_for_status()
    if r.content[:5] != b"%PDF-":
        sys.exit(f"response is not a PDF (got {r.content[:30]!r}). Some publisher may need a different URL.")
    out_path.write_bytes(r.content)
    # Also write a .metadata.json sidecar so add_frontmatter.py can find
    # YAML fields without a hardcoded map — this is what makes the
    # "OpenAlex → corpus → GraphRAG" pipeline truly self-service for
    # frontier papers.
    stem = out_path.stem
    sidecar_meta = {
        "school": school,
        "doc_id": stem,
        "title": p.get("title", ""),
        "author": ", ".join(p.get("authors") or []) or "unknown",
        "year": p.get("year") or 0,
        "source": "openalex",
        "openalex_id": p.get("openalex_id"),
        "doi": p.get("doi"),
        "venue": p.get("venue"),
        "cited_by": p.get("cited_by"),
        "matched_query": p.get("matched_query"),
    }
    meta_path = out_path.with_suffix(".metadata.json")
    meta_path.write_text(json.dumps(sidecar_meta, ensure_ascii=False, indent=2))
    print(f"✓ saved {len(r.content)} bytes  (+ metadata sidecar)")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--school", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--queries", help="comma-separated custom queries; overrides defaults")
    ap.add_argument("--download", help="OpenAlex id to download (after a discovery run)")
    ap.add_argument("--top", type=int, default=12, help="rows to print per school")
    args = ap.parse_args(argv)

    if args.download:
        if not args.school or len(args.school) != 1:
            sys.exit("--download requires --school <single>")
        download_one(args.download, args.school[0])
        return 0

    schools = list(args.school)
    if args.all:
        schools = list(SCHOOL_QUERIES.keys())
    if not schools:
        ap.print_help()
        return 1

    custom = args.queries.split(",") if args.queries else None

    for s in schools:
        if s not in SCHOOL_QUERIES:
            print(f"unknown school: {s}", file=sys.stderr)
            continue
        papers = discover(s, queries=custom)
        save_candidates(s, papers)
        print_table(s, papers, top=args.top)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
