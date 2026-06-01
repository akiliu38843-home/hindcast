"""Auto-discover new frontier papers and stage them for review.

Designed to be run on a weekly cron / launchd schedule. Each run:

  1. Reads what's already in corpus/<school>/*.metadata.json (the doc_ids
     find_papers.py records on download).
  2. Calls OpenAlex search per school via SCHOOL_QUERIES.
  3. Filters candidates that are
       - not already in corpus
       - cited_by >= MIN_CITATIONS
       - year >= MIN_YEAR
       - PDF URL from a known-working OA source
  4. Writes a manifest to corpus/_pending/YYYY-MM-DD/<school>.json
  5. If --auto-ingest, downloads + runs pdf_to_md + add_frontmatter +
     build_index for those papers, but DOES NOT touch
     causal_dag.json::school_default_docs (human approval gate).
  6. If --auto-promote (rare, requires --auto-ingest), also patches
     school_default_docs.

Usage:
    # dry-run (default): just report what would happen
    ./venv/bin/python scripts/auto_discover.py

    # actually fetch + index, but don't promote
    ./venv/bin/python scripts/auto_discover.py --auto-ingest

    # full automation (use with care)
    ./venv/bin/python scripts/auto_discover.py --auto-ingest --auto-promote
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import time
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "corpus"
PENDING_DIR = CORPUS / "_pending"

# Reuse the same queries as find_papers.py (single source of truth)
sys.path.insert(0, str(Path(__file__).parent))
from find_papers import SCHOOL_QUERIES, SCHOOL_KEYWORDS, _query, _normalize, _relevance, download_one

# Quality gate
MIN_CITATIONS = 50
MIN_YEAR = 2015
TOP_PER_SCHOOL_PER_RUN = 3

# Trusted OA sources — PDF download known to work via curl/requests without
# a browser session. Domain substring match.
TRUSTED_OA_HOSTS = (
    "nber.org",
    "federalreserve.gov",
    "brookings.edu",
    "imf.org",
    "stlouisfed.org",
    "philadelphiafed.org",
    "newyorkfed.org",
    "minneapolisfed.org",
    "arxiv.org",
    "levyinstitute.org",
    "mises.org",
    "iea.org.uk",
)


@dataclass
class DiscoveryReport:
    timestamp: str
    schools: dict[str, dict] = field(default_factory=dict)

    def add(self, school: str, **kwargs) -> None:
        self.schools[school] = kwargs


def _existing_doc_ids() -> set[str]:
    """Scan corpus/<school>/*.metadata.json to find what doc_ids we have."""
    out: set[str] = set()
    for school_dir in CORPUS.iterdir():
        if not school_dir.is_dir() or school_dir.name.startswith("_"):
            continue
        for meta in school_dir.glob("*.metadata.json"):
            try:
                blob = json.loads(meta.read_text())
                if blob.get("doc_id"):
                    out.add(blob["doc_id"])
            except Exception:
                continue
        # Also consider doc_ids from existing markdown frontmatter (for the
        # legacy/hand-curated papers without sidecars)
        for md in school_dir.glob("*.md"):
            text = md.read_text()
            if text.startswith("---\n"):
                end = text.find("\n---\n", 4)
                if end > 0:
                    for line in text[4:end].splitlines():
                        m = re.match(r"doc_id:\s*(\S+)", line)
                        if m:
                            out.add(m.group(1))
                            break
    return out


def _is_trusted_pdf(url: str | None) -> bool:
    if not url:
        return False
    return any(host in url for host in TRUSTED_OA_HOSTS)


def _guess_doc_id(paper: dict) -> str:
    """Mirror find_papers.py's filename → doc_id logic."""
    surname = ((paper.get("authors") or ["unknown"])[0] or "unknown").split()[-1].lower()
    title_part = (paper.get("title") or "untitled")[:40].lower().replace(" ", "_").replace("/", "_")
    year = paper.get("year") or "na"
    stem = f"{surname}_{title_part}_{year}"
    return "".join(c for c in stem if c.isalnum() or c in "._-")[:80]


def discover_school_new(
    school: str,
    existing_doc_ids: set[str],
    min_citations: int,
    min_year: int,
    top_n: int,
) -> list[dict]:
    queries = SCHOOL_QUERIES.get(school, [])
    keywords = SCHOOL_KEYWORDS.get(school, [])
    seen_ids: set[str] = set()
    candidates: list[dict] = []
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
            candidates.append(n)
        time.sleep(0.4)

    # Apply quality gate
    filtered: list[dict] = []
    for p in candidates:
        if p["relevance"] < 1:
            continue
        if (p.get("cited_by") or 0) < min_citations:
            continue
        if (p.get("year") or 0) < min_year:
            continue
        if not _is_trusted_pdf(p.get("pdf_url")):
            continue
        guess_id = _guess_doc_id(p)
        if guess_id in existing_doc_ids:
            continue
        p["guessed_doc_id"] = guess_id
        filtered.append(p)

    # Rank: relevance > citations > recency
    import math
    def _score(p: dict) -> float:
        rel = p["relevance"]
        c = p["cited_by"] or 0
        year = p.get("year") or 1900
        return rel * 1000 + math.log10(1 + c) * 50 + max(0, year - 2000) * 0.5

    filtered.sort(key=_score, reverse=True)
    return filtered[:top_n]


def run_auto_ingest(papers_per_school: dict[str, list[dict]]) -> dict:
    """Download + pdf_to_md + add_frontmatter + build_index for each. Returns per-school summary."""
    import subprocess
    summary: dict[str, list[str]] = {}
    for school, papers in papers_per_school.items():
        downloaded: list[str] = []
        for p in papers:
            wid = (p.get("openalex_id") or "").rsplit("/", 1)[-1]
            if not wid:
                continue
            try:
                download_one(wid, school)
                downloaded.append(wid)
            except SystemExit as e:
                print(f"  ⚠ download failed {wid}: {e}", file=sys.stderr)
            except Exception as e:
                print(f"  ⚠ download error {wid}: {e}", file=sys.stderr)
        if not downloaded:
            summary[school] = []
            continue
        # Bulk steps (idempotent)
        subprocess.run([sys.executable, str(ROOT / "scripts/pdf_to_md.py")], check=True, cwd=ROOT)
        subprocess.run([sys.executable, str(ROOT / "scripts/add_frontmatter.py")], check=True, cwd=ROOT)
        subprocess.run(
            [sys.executable, "-m", "graphrag_local.build_index", school, "--max-chunks-per-doc", "30"],
            check=True, cwd=ROOT,
        )
        # Tell the running Query API to drop its in-memory cache for this
        # school so subsequent /query calls see the new entities/relations
        # immediately. Best-effort — if the API isn't running, ignore.
        try:
            r = requests.post(
                "http://127.0.0.1:8001/reload",
                params={"school": school},
                timeout=5,
                proxies={"http": "", "https": ""},
            )
            if r.ok:
                print(f"  ✓ Query API reloaded {school}")
        except Exception as e:
            print(f"  · Query API reload skipped ({e!s})")
        summary[school] = downloaded
    return summary


def patch_school_default_docs(papers_per_school: dict[str, list[dict]]) -> None:
    """Append new doc_ids to school_default_docs in causal_dag.json.
    Only runs when --auto-promote is set. Idempotent."""
    dag_file = ROOT / "causal_rag" / "data" / "causal_dag.json"
    blob = json.loads(dag_file.read_text())
    defaults = blob.setdefault("school_default_docs", {})
    for school, papers in papers_per_school.items():
        bucket = defaults.setdefault(school, [])
        for p in papers:
            did = p.get("guessed_doc_id") or _guess_doc_id(p)
            if did not in bucket:
                bucket.append(did)
                print(f"  + school_default_docs.{school} += {did}")
    dag_file.write_text(json.dumps(blob, ensure_ascii=False, indent=2))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--auto-ingest", action="store_true", help="actually download + index (default dry-run)")
    ap.add_argument("--auto-promote", action="store_true", help="also add doc_ids to school_default_docs")
    ap.add_argument("--min-citations", type=int, default=MIN_CITATIONS)
    ap.add_argument("--min-year", type=int, default=MIN_YEAR)
    ap.add_argument("--top-per-school", type=int, default=TOP_PER_SCHOOL_PER_RUN)
    ap.add_argument("--schools", nargs="+", default=list(SCHOOL_QUERIES.keys()))
    args = ap.parse_args(argv)

    if args.auto_promote and not args.auto_ingest:
        sys.exit("--auto-promote requires --auto-ingest (can't promote what isn't indexed)")

    today = datetime.date.today().isoformat()
    pending_run_dir = PENDING_DIR / today
    pending_run_dir.mkdir(parents=True, exist_ok=True)

    existing = _existing_doc_ids()
    print(f"== Auto-discover {today} ==")
    print(f"  existing doc_ids in corpus: {len(existing)}")
    print(f"  quality gate: cited >= {args.min_citations}, year >= {args.min_year}")
    print(f"  trusted PDF hosts: {len(TRUSTED_OA_HOSTS)}")
    print(f"  top per school: {args.top_per_school}")
    print(f"  mode: {'auto-ingest + promote' if args.auto_promote else ('auto-ingest' if args.auto_ingest else 'dry-run')}")
    print()

    per_school: dict[str, list[dict]] = {}
    for school in args.schools:
        papers = discover_school_new(
            school, existing, args.min_citations, args.min_year, args.top_per_school
        )
        per_school[school] = papers
        print(f"── {school} ({len(papers)} new) ──")
        for p in papers:
            tag = f"[{p.get('year')}, cited {p['cited_by']}, rel {p['relevance']}]"
            print(f"  {tag:32s} {p['title'][:65]}")
            print(f"    {p.get('openalex_id', '').rsplit('/', 1)[-1]:14s} {p.get('pdf_url', '')[:80]}")
        # Save manifest per school
        manifest = pending_run_dir / f"{school}.json"
        manifest.write_text(json.dumps(papers, ensure_ascii=False, indent=2))
        print(f"  → manifest: {manifest.relative_to(ROOT)}")
        print()

    if args.auto_ingest:
        print("── Running ingestion pipeline ──")
        summary = run_auto_ingest(per_school)
        for s, dlist in summary.items():
            print(f"  {s}: {len(dlist)} ingested  {dlist}")
        if args.auto_promote:
            print()
            print("── Patching school_default_docs ──")
            patch_school_default_docs(per_school)

    print()
    if not args.auto_ingest:
        print("Next: review manifests in", pending_run_dir.relative_to(ROOT))
        print("Then run with --auto-ingest to download + index, or use ingest_paper.sh for hand-pick.")
    elif not args.auto_promote:
        print("Indexed but NOT yet in school_default_docs.")
        print("Review the new entities via /query, then run scripts/promote_papers.sh <date>")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
