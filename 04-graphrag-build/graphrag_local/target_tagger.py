"""Post-hoc target tagger — walk indexed chunks, classify by keyword rules,
set chunk.applicable_targets in graph.json.

Rule-based (not LLM): each target has ~10-20 distinctive keywords. Match
chunk text (lowercased substring) against each target's keyword set. Any
chunk that hits ≥ 2 keywords from a target's set gets that target tag.
The 2-keyword threshold avoids false positives on single common words.

Hindcast prediction targets (from HINDCAST_TO_RAG_REQUEST_2026-05-15.md):

  XAU             gold spot
  USD_JPY         JPY exchange rate
  USD_CNH         CNH exchange rate
  US_10Y          long-end Treasury yield
  US_2Y           short-end Treasury yield
  FED_FUNDS_RATE  Fed policy rate
  WTI             oil
  LME_COPPER      copper

Usage:
    ./venv/bin/python -m graphrag_local.target_tagger --school monetarist
    ./venv/bin/python -m graphrag_local.target_tagger --all
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from .schema import SchoolIndex

INDEX_DIR = Path(__file__).resolve().parent / "indices"


TARGET_KEYWORDS: dict[str, list[str]] = {
    "XAU": [
        "gold", "ounce", "bullion", "lbma", "comex", "sound money",
        "gold standard", "gold reserves", "abct", "austrian business cycle",
        "fiat", "mises", "hayek", "rothbard", "menger",
    ],
    "FED_FUNDS_RATE": [
        "fomc", "fed funds", "federal funds rate", "policy rate", "target rate",
        "taylor rule", "powell", "bernanke", "yellen", "greenspan", "volcker",
        "zero lower bound", "zlb", "neutral rate", "dual mandate",
        "open market operations", "discount rate", "rate decision",
    ],
    "US_2Y": [
        "2-year", "two-year treasury", "short-end", "front end",
        "fed funds expectations", "rate path", "policy expectation",
    ],
    "US_10Y": [
        "10-year", "ten-year treasury", "long-end", "term premium",
        "yield curve", "duration risk", "bond risk premia", "term structure",
        "cochrane", "piazzesi", "fama-bliss",
    ],
    "USD_JPY": [
        "yen", "jpy", "boj", "bank of japan", "kuroda", "ueda",
        "carry trade", "brunnermeier", "plaza accord", "louvre accord",
        "qqe", "yield curve control", "ycc", "ZIRP",
    ],
    "USD_CNH": [
        "yuan", "renminbi", "rmb", "cnh", "cny", "pboc",
        "people's bank of china", "central parity", "8/11 reform",
        "yi gang", "currency manipulation", "managed float",
    ],
    "WTI": [
        "oil", "crude", "petroleum", "opec", "shale", "barrel",
        "wti", "brent", "hamilton oil", "yergin", "adelman",
        "saudi arabia", "spr", "strategic petroleum reserve",
    ],
    "LME_COPPER": [
        "copper", "lme", "shfe", "industrial metal",
        "doctor copper", "roache", "pmi", "china demand",
        "stockpile", "concentrator", "smelter",
    ],
}


def _tag_one_chunk(text: str) -> list[str]:
    text_l = text.lower()
    hits: list[str] = []
    for target, keywords in TARGET_KEYWORDS.items():
        match_count = sum(1 for kw in keywords if kw in text_l)
        if match_count >= 2:
            hits.append(target)
    return hits


def tag_school(school: str, verbose: bool = True) -> dict:
    school_dir = INDEX_DIR / school
    graph_file = school_dir / "graph.json"
    if not graph_file.exists():
        return {"school": school, "status": "no_index"}

    blob = json.loads(graph_file.read_text())
    index = SchoolIndex.model_validate(blob)

    target_counts: dict[str, int] = {t: 0 for t in TARGET_KEYWORDS}
    chunks_with_any: int = 0
    total = len(index.chunks)

    for chunk_id, chunk in index.chunks.items():
        targets = _tag_one_chunk(chunk.text)
        chunk.applicable_targets = targets
        if targets:
            chunks_with_any += 1
        for t in targets:
            target_counts[t] += 1

    graph_file.write_text(json.dumps(index.model_dump(), ensure_ascii=False, indent=2))

    if verbose:
        print(f"── {school} ──")
        print(f"  total chunks: {total}")
        print(f"  tagged with any target: {chunks_with_any} ({100*chunks_with_any/max(total,1):.0f}%)")
        for t, n in sorted(target_counts.items(), key=lambda x: -x[1]):
            if n > 0:
                print(f"    {t:18s} {n:>4d} chunks")
    return {
        "school": school, "status": "ok",
        "total": total, "tagged": chunks_with_any, "by_target": target_counts,
    }


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--school", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args(argv)

    schools = list(args.school)
    if args.all:
        schools = ["austrian", "monetarist", "keynesian", "rational_expectations"]
    if not schools:
        ap.print_help()
        return 1

    for s in schools:
        tag_school(s)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
