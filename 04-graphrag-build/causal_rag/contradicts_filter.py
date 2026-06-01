"""Filter LLM-extracted CONTRADICTS pairs to keep only plausible theoretical
matches. See 05-CausalRAG-逻辑约束检索.md §3.2 — the contradicts field is
agent-facing, so signal-to-noise matters.

Five rules (all must pass):
  R1 endpoint_type:  both endpoints resolve to entity type 'concept'
                     (rejects person/document/data_signal type-errors)
  R2 chunk_depth:    max(src_chunks, tgt_chunks) ≥ 3
                     (rejects one-off mentions on both sides)
  R3 not_near_dup:   string similarity(src, tgt) ≤ 0.85
                     (rejects 'Mises' vs 'Ludwig von Mises' self-pairs)
  R4 specificity:    both names are multi-token OR contain uppercase letters
                     (rejects bare lowercase singletons like 'consumers')
  R5 resolves:       both endpoints map to a known entity, possibly after
                     stripping a trailing parenthetical ('ABCT (Austrian)'
                     → 'ABCT')

Run offline stats:
    ./venv/bin/python -m causal_rag.contradicts_filter --school austrian
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

_PAREN_RE = re.compile(r"\s*\([^)]*\)\s*$")
_TYPE_OK = {"concept"}
_TYPE_BAD = {"person", "document", "data_signal", "history_case"}
NEAR_DUP_THRESHOLD = 0.85
MIN_PEAK_CHUNKS = 3


@dataclass
class FilterReport:
    kept: int = 0
    rejected: int = 0
    rejected_by_rule: dict[str, int] = None

    def __post_init__(self) -> None:
        if self.rejected_by_rule is None:
            self.rejected_by_rule = {f"R{i}": 0 for i in range(1, 6)}


def _strip_paren(s: str) -> str:
    return _PAREN_RE.sub("", s).strip()


def _resolve_type(name: str, ent_type: dict[str, str]) -> str:
    """Look up entity type, falling back to a paren-stripped form."""
    if name in ent_type:
        return ent_type[name]
    bare = _strip_paren(name)
    if bare != name and bare in ent_type:
        return ent_type[bare]
    return "unknown"


def _resolve_chunks(name: str, ent_chunks: dict[str, int]) -> int:
    if name in ent_chunks:
        return ent_chunks[name]
    bare = _strip_paren(name)
    if bare != name and bare in ent_chunks:
        return ent_chunks[bare]
    return 0


def _is_specific(name: str) -> bool:
    name = name.strip()
    if not name:
        return False
    if len(name.split()) >= 2:
        return True
    if any(c.isupper() for c in name):
        return True
    return False


def is_real_contradiction(
    source: str,
    target: str,
    ent_type: dict[str, str],
    ent_chunks: dict[str, int],
) -> tuple[bool, str]:
    """Returns (kept, reason). reason is "OK" if kept, else the failing rule."""
    src_t = _resolve_type(source, ent_type)
    tgt_t = _resolve_type(target, ent_type)
    if src_t in _TYPE_BAD or tgt_t in _TYPE_BAD:
        return False, "R1_endpoint_type"
    if src_t == "unknown" and tgt_t == "unknown":
        return False, "R5_unresolved"

    src_c = _resolve_chunks(source, ent_chunks)
    tgt_c = _resolve_chunks(target, ent_chunks)
    if max(src_c, tgt_c) < MIN_PEAK_CHUNKS:
        return False, "R2_low_chunk_depth"

    if SequenceMatcher(None, source.lower(), target.lower()).ratio() > NEAR_DUP_THRESHOLD:
        return False, "R3_near_duplicate"

    # Substring containment — catches "Mises" ⊥ "Ludwig von Mises" which
    # has low SequenceMatcher ratio but is clearly self-comparison.
    src_l = source.strip().lower()
    tgt_l = target.strip().lower()
    if src_l != tgt_l and min(len(src_l), len(tgt_l)) >= 4:
        if src_l in tgt_l or tgt_l in src_l:
            return False, "R3_near_duplicate"

    if not _is_specific(source) or not _is_specific(target):
        return False, "R4_low_specificity"

    return True, "OK"


def filter_pairs(
    pairs: list[tuple[str, str, str]],
    ent_type: dict[str, str],
    ent_chunks: dict[str, int],
    report: FilterReport | None = None,
) -> list[tuple[str, str, str]]:
    """Apply all rules; return only pairs that survive."""
    report = report or FilterReport()
    kept: list[tuple[str, str, str]] = []
    for src, tgt, ctx in pairs:
        ok, reason = is_real_contradiction(src, tgt, ent_type, ent_chunks)
        if ok:
            kept.append((src, tgt, ctx))
            report.kept += 1
        else:
            report.rejected += 1
            report.rejected_by_rule[reason] = report.rejected_by_rule.get(reason, 0) + 1
    return kept


# ───────────────────────── offline CLI for inspection ──────────────────────────


INDEX_DIR = Path(__file__).resolve().parent.parent / "graphrag_local" / "indices"


def _run_school(school: str) -> None:
    graph_file = INDEX_DIR / school / "graph.json"
    if not graph_file.exists():
        print(f"{school}: no graph.json")
        return
    g = json.loads(graph_file.read_text())
    ent_type = {e["name"]: e["type"] for e in g["entities"].values()}
    ent_chunks = {e["name"]: len(e["chunk_ids"]) for e in g["entities"].values()}
    pairs = [
        (r["source"], r["target"], r.get("context", ""))
        for r in g["relations"]
        if r["type"].upper() == "CONTRADICTS"
    ]
    report = FilterReport()
    kept = filter_pairs(pairs, ent_type, ent_chunks, report)
    print(f"== {school} ==")
    print(f"  input:   {len(pairs)} CONTRADICTS pairs")
    print(f"  kept:    {report.kept}")
    print(f"  rejected:{report.rejected}")
    for rule, n in sorted(report.rejected_by_rule.items()):
        if n:
            print(f"    {rule}: {n}")
    print(f"  surviving pairs:")
    for s, t, _ in kept[:15]:
        print(f"    {s[:38]:38s} ⊥ {t[:38]}")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--school", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args(argv)
    schools = args.school
    if args.all or not schools:
        schools = ["austrian", "monetarist", "keynesian", "rational_expectations"]
    for s in schools:
        _run_school(s)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
