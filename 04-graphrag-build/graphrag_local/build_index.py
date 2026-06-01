"""Build a per-school GraphRAG index by chunking corpus + calling Ollama.

Usage:
    ./venv/bin/python -m graphrag_local.build_index austrian
    ./venv/bin/python -m graphrag_local.build_index --all

Output: graphrag_local/indices/<school>/{graph.json,chunks.json}

Chunk sampling:
    Per-book chunk cap (default 30) keeps total LLM calls tractable. To
    re-run a fuller pass later, raise --max-chunks-per-doc and rerun — the
    indexer is idempotent (already-extracted chunks are skipped).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import yaml

from .chunk import chunk_markdown, strip_frontmatter
from .extract import extract_chunk
from .schema import Entity, Relation, School, SchoolIndex

CORPUS = Path(__file__).resolve().parent.parent / "corpus"
INDEX_DIR = Path(__file__).resolve().parent / "indices"

SCHOOL_LABEL = {
    "austrian": "Austrian School",
    "monetarist": "Monetarist (Friedman-Schwartz)",
    "keynesian": "Keynesian / Post-Keynesian / MMT",
    "rational_expectations": "Rational Expectations / EMH",
    "pboc_school": "PBoC Policy & Chinese Macro (人民银行政策与中国宏观)",
    "institutional_pe": "Institutional Political Economy (North/Ostrom/Acemoglu-Robinson/Olson/Dixit — open substitute corpus)",
}


def _slugify(name: str) -> str:
    s = re.sub(r"[^\w\s-]", "", name.strip().lower())
    s = re.sub(r"\s+", "_", s)
    return s[:60] or "anon"


def load_existing(school_dir: Path) -> SchoolIndex | None:
    graph_file = school_dir / "graph.json"
    if not graph_file.exists():
        return None
    blob = json.loads(graph_file.read_text())
    return SchoolIndex.model_validate(blob)


def save(index: SchoolIndex, school_dir: Path) -> None:
    school_dir.mkdir(parents=True, exist_ok=True)
    (school_dir / "graph.json").write_text(
        json.dumps(index.model_dump(), ensure_ascii=False, indent=2)
    )


def doc_id_from_md(md_path: Path) -> str:
    raw = md_path.read_text()
    meta, _ = strip_frontmatter(raw)
    return meta.get("doc_id") or md_path.stem


def index_school(
    school: School,
    max_chunks_per_doc: int = 30,
    verbose: bool = True,
) -> SchoolIndex:
    school_dir = INDEX_DIR / school
    index = load_existing(school_dir) or SchoolIndex(school=school)
    label = SCHOOL_LABEL[school]
    md_paths = sorted((CORPUS / school).glob("*.md"))
    if verbose:
        print(f"== {school} == ({len(md_paths)} markdown files)")
    for md_path in md_paths:
        doc_id = doc_id_from_md(md_path)
        all_chunks = chunk_markdown(md_path, school, doc_id)
        # Evenly sample to cap LLM calls per book
        step = max(1, len(all_chunks) // max_chunks_per_doc) if len(all_chunks) > max_chunks_per_doc else 1
        sampled = all_chunks[::step][:max_chunks_per_doc]
        if verbose:
            print(f"  {doc_id}: {len(all_chunks)} chunks total, sampling {len(sampled)} (every {step}th)")
        for i, ch in enumerate(sampled):
            if ch.id in index.chunks:
                continue  # idempotent
            t0 = time.time()
            ents, rels = extract_chunk(ch.text, doc_id, school, label)
            secs = time.time() - t0
            if verbose:
                print(f"    [{i+1}/{len(sampled)}] {ch.id} → {len(ents)}e {len(rels)}r ({secs:.1f}s)")
                sys.stdout.flush()
            index.chunks[ch.id] = ch
            for e in ents:
                eid = _slugify(e["name"])
                entity = Entity(
                    id=eid,
                    name=e["name"],
                    type=e["type"] if e["type"] in ("concept", "person", "document", "history_case", "data_signal") else "concept",
                    school=school,
                    description=e.get("description", ""),
                    chunk_ids=[ch.id],
                )
                index.merge_entity(entity)
            for r in rels:
                if r["type"] not in ("PROPOSES", "CITED_BY", "PREDICTS", "EXPLAINS", "CONTRADICTS"):
                    continue
                index.relations.append(
                    Relation(
                        source=r["source"],
                        target=r["target"],
                        type=r["type"],
                        school=school,
                        context=r.get("context", "")[:500],
                        chunk_id=ch.id,
                    )
                )
            # Save after each chunk so a crash doesn't lose progress
            save(index, school_dir)
    if verbose:
        print(f"== {school} done: {len(index.entities)} entities, {len(index.relations)} relations, {len(index.chunks)} chunks indexed")
    return index


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("schools", nargs="*", help="austrian/monetarist/keynesian/rational_expectations")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--max-chunks-per-doc", type=int, default=30)
    args = ap.parse_args(argv)

    targets: list[School] = list(args.schools) if args.schools else []
    if args.all:
        targets = ["austrian", "monetarist", "keynesian", "rational_expectations"]
    if not targets:
        ap.print_help()
        return 1
    for s in targets:
        if s not in SCHOOL_LABEL:
            print(f"unknown school: {s}", file=sys.stderr)
            return 2
        index_school(s, max_chunks_per_doc=args.max_chunks_per_doc)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
