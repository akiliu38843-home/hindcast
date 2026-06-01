"""Entity normalization — collapse fragments, drop stopwords, rewrite relations.

Runs offline on graphrag_local/indices/<school>/graph.json. Always backs up
the original to graph.raw.json (only on first run) before overwriting.

CLI:
    ./venv/bin/python -m graphrag_local.normalize --all --dry-run
    ./venv/bin/python -m graphrag_local.normalize --all
    ./venv/bin/python -m graphrag_local.normalize austrian monetarist

After applying, restart the Query API to pick up the new graph.json
(the in-process cache is loaded once per school on first /query).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from .schema import Entity, Relation, SchoolIndex

DATA_DIR = Path(__file__).parent / "data"
INDEX_DIR = Path(__file__).parent / "indices"


# ───────────────────────── alias loading ──────────────────────────


@dataclass
class Aliases:
    persons: dict[str, str]  # alias_lower → canonical name
    concepts: dict[str, str]
    stopword_concepts: set[str]
    stopword_persons: set[str]
    drop_patterns: list[re.Pattern]

    @classmethod
    def load(cls, path: Path | None = None) -> "Aliases":
        path = path or DATA_DIR / "aliases.json"
        blob = json.loads(path.read_text())

        def _flat(section: dict[str, list[str]]) -> dict[str, str]:
            out: dict[str, str] = {}
            for canonical, aliases in (section or {}).items():
                out[canonical.lower()] = canonical
                for a in aliases:
                    out[a.lower()] = canonical
            return out

        return cls(
            persons=_flat(blob.get("persons", {})),
            concepts=_flat(blob.get("concepts", {})),
            stopword_concepts={s.lower() for s in blob.get("_stopword_concepts", [])},
            stopword_persons={s.lower() for s in blob.get("_stopword_persons", [])},
            drop_patterns=[re.compile(p) for p in blob.get("_drop_name_patterns", [])],
        )


# ───────────────────────── normalization ──────────────────────────


@dataclass
class NormalizationReport:
    merges: list[tuple[str, str]] = field(default_factory=list)  # (from, to)
    dropped_entities: list[tuple[str, str, str]] = field(default_factory=list)  # (name, type, reason)
    dropped_relations: list[tuple[str, str, str, str]] = field(default_factory=list)  # (src, tgt, type, reason)
    deduped_relations: int = 0

    def summary(self) -> str:
        return (
            f"merges={len(self.merges)} "
            f"dropped_entities={len(self.dropped_entities)} "
            f"dropped_relations={len(self.dropped_relations)} "
            f"deduped_relations={self.deduped_relations}"
        )


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip()).strip(".,;:")


def _slugify(name: str) -> str:
    s = re.sub(r"[^\w\s-]", "", name.strip().lower())
    s = re.sub(r"\s+", "_", s)
    return s[:60] or "anon"


def _should_drop(name: str, type_: str, aliases: Aliases) -> str | None:
    """Return drop reason or None."""
    n = _norm(name).lower()
    if not n:
        return "empty"
    for pat in aliases.drop_patterns:
        if pat.match(n):
            return f"matches_pattern:{pat.pattern}"
    if type_ == "concept" and n in aliases.stopword_concepts:
        return "stopword_concept"
    if type_ == "person" and n in aliases.stopword_persons:
        return "stopword_person"
    return None


def _canonical_name(name: str, type_: str, aliases: Aliases) -> str:
    """Return the canonical name for a (name, type) pair. Falls back to
    the original if no alias matches."""
    n = _norm(name).lower()
    if type_ == "person":
        return aliases.persons.get(n, name)
    if type_ == "concept":
        return aliases.concepts.get(n, name)
    return name


def _auto_merge_persons(index: SchoolIndex, aliases: Aliases) -> dict[str, str]:
    """Heuristic: within same school, if two persons share last name AND
    same first-letter of first name, merge the shorter into the longer.

    Skips entries already covered by the alias dict.
    """
    auto: dict[str, str] = {}
    persons = [e for e in index.entities.values() if e.type == "person"]
    by_last: dict[str, list[Entity]] = defaultdict(list)
    for p in persons:
        toks = _norm(p.name).split()
        if not toks:
            continue
        last = toks[-1].lower().strip(".,;")
        by_last[last].append(p)

    for last, group in by_last.items():
        if len(group) < 2:
            continue
        # Group by first-letter of first token (where first token isn't a
        # single initial like "M.")
        signature_groups: dict[str, list[Entity]] = defaultdict(list)
        for p in group:
            toks = _norm(p.name).split()
            if len(toks) == 1:
                # bare last name → matches any first-initial group with
                # only ONE distinct first-name candidate
                signature_groups["_bare"].append(p)
            else:
                first = toks[0].rstrip(".,;:")
                # strip 'von', 'van', 'de' particles
                if first.lower() in ("von", "van", "de") and len(toks) >= 3:
                    first = toks[1].rstrip(".,;:")
                sig = first[0].lower() if first else "_x"
                signature_groups[sig].append(p)

        # If only one non-bare signature, bare names merge into the
        # canonical one. If multiple non-bare signatures exist (different
        # people), leave bare unmerged (ambiguous).
        non_bare = {k: v for k, v in signature_groups.items() if k != "_bare"}
        bare = signature_groups.get("_bare", [])
        if bare and len(non_bare) == 1:
            target_group = next(iter(non_bare.values()))
            canonical = max(target_group, key=lambda e: len(e.name))
            for p in bare:
                if p.name != canonical.name:
                    auto[p.name.lower()] = canonical.name
        # Within each non-bare signature, merge shorter into longest
        for sig, members in non_bare.items():
            if len(members) < 2:
                continue
            longest = max(members, key=lambda e: len(e.name))
            for p in members:
                if p.name != longest.name:
                    auto[p.name.lower()] = longest.name

    # Don't overwrite explicit alias decisions
    for key in list(auto.keys()):
        if key in aliases.persons:
            del auto[key]
    return auto


def normalize(
    index: SchoolIndex, aliases: Aliases
) -> tuple[SchoolIndex, NormalizationReport]:
    report = NormalizationReport()

    # Build full name map: name.lower() → canonical name
    auto_persons = _auto_merge_persons(index, aliases)

    def resolve(name: str, type_: str) -> str:
        n_lower = _norm(name).lower()
        # Explicit alias first
        if type_ == "person":
            if n_lower in aliases.persons:
                return aliases.persons[n_lower]
            if n_lower in auto_persons:
                return auto_persons[n_lower]
            return name
        if type_ == "concept":
            return aliases.concepts.get(n_lower, name)
        return name

    # ─── Pass 1: entities ─────────────────────────────────────────────
    new_entities: dict[str, Entity] = {}
    name_type_to_canon: dict[tuple[str, str], str] = {}  # (orig name lower, type) → canonical

    for old_id, e in index.entities.items():
        drop = _should_drop(e.name, e.type, aliases)
        if drop:
            report.dropped_entities.append((e.name, e.type, drop))
            continue
        canonical = resolve(e.name, e.type)
        # Also drop if the canonical name is itself a stopword
        drop2 = _should_drop(canonical, e.type, aliases)
        if drop2:
            report.dropped_entities.append((e.name, e.type, f"canonical→{drop2}"))
            continue
        name_type_to_canon[(e.name.lower(), e.type)] = canonical
        if canonical != e.name:
            report.merges.append((e.name, canonical))

        new_slug = _slugify(canonical)
        existing = new_entities.get(new_slug)
        if existing is None:
            new_entities[new_slug] = Entity(
                id=new_slug,
                name=canonical,
                type=e.type,
                school=e.school,
                description=e.description,
                chunk_ids=list(e.chunk_ids),
            )
        else:
            existing.chunk_ids = sorted(set(existing.chunk_ids) | set(e.chunk_ids))
            if len(e.description) > len(existing.description):
                existing.description = e.description

    # ─── Pass 2: relations ────────────────────────────────────────────
    # Build a name → type lookup (using post-norm entities) so we can
    # resolve relation endpoints. Relation source/target are stored as
    # names, not ids.
    name_to_type: dict[str, str] = {}
    for e in new_entities.values():
        name_to_type[e.name.lower()] = e.type

    new_relations: list[Relation] = []
    seen = set()
    for rel in index.relations:
        # Try to resolve as person, then concept, then keep as-is.
        src = rel.source
        tgt = rel.target
        # Prefer the type registered with this endpoint, if known.
        for endpoint_attr in ("source", "target"):
            v = getattr(rel, endpoint_attr)
            v_lower = _norm(v).lower()
            if v_lower in aliases.persons:
                v = aliases.persons[v_lower]
            elif v_lower in aliases.concepts:
                v = aliases.concepts[v_lower]
            elif v_lower in auto_persons:
                v = auto_persons[v_lower]
            if endpoint_attr == "source":
                src = v
            else:
                tgt = v

        # Drop if either endpoint became a stopword.
        if (
            _should_drop(src, name_to_type.get(src.lower(), "concept"), aliases)
            or _should_drop(tgt, name_to_type.get(tgt.lower(), "concept"), aliases)
        ):
            report.dropped_relations.append((rel.source, rel.target, rel.type, "stopword endpoint"))
            continue
        if src == tgt:
            report.dropped_relations.append((rel.source, rel.target, rel.type, "self_loop_after_merge"))
            continue
        key = (src.lower(), tgt.lower(), rel.type)
        if key in seen:
            report.deduped_relations += 1
            continue
        seen.add(key)
        new_relations.append(
            Relation(
                source=src,
                target=tgt,
                type=rel.type,
                school=rel.school,
                context=rel.context,
                chunk_id=rel.chunk_id,
            )
        )

    new_index = SchoolIndex(
        school=index.school,
        entities=new_entities,
        relations=new_relations,
        chunks=index.chunks,
    )
    return new_index, report


# ───────────────────────── CLI ──────────────────────────


def _run_school(school: str, aliases: Aliases, dry_run: bool) -> None:
    school_dir = INDEX_DIR / school
    graph_file = school_dir / "graph.json"
    if not graph_file.exists():
        print(f"skip {school}: no graph.json")
        return

    blob = json.loads(graph_file.read_text())
    index = SchoolIndex.model_validate(blob)
    new_index, report = normalize(index, aliases)

    print(f"== {school} ==")
    print(f"  entities : {len(index.entities):5d} → {len(new_index.entities):5d}  ({len(index.entities) - len(new_index.entities)} fewer)")
    print(f"  relations: {len(index.relations):5d} → {len(new_index.relations):5d}  ({len(index.relations) - len(new_index.relations)} fewer)")
    print(f"  {report.summary()}")
    if report.merges:
        print(f"  example merges:")
        for fr, to in report.merges[:8]:
            print(f"    {fr!r:48s} → {to!r}")
    if report.dropped_entities:
        print(f"  example drops:")
        for name, type_, reason in report.dropped_entities[:5]:
            print(f"    [{type_}] {name!r:32s}  ({reason})")

    if dry_run:
        print("  (dry-run, no files written)")
        return

    raw_backup = school_dir / "graph.raw.json"
    if not raw_backup.exists():
        raw_backup.write_text(graph_file.read_text())
        print(f"  backed up original → graph.raw.json")
    graph_file.write_text(
        json.dumps(new_index.model_dump(), ensure_ascii=False, indent=2)
    )
    report_file = school_dir / "normalization_report.json"
    report_file.write_text(
        json.dumps(
            {
                "summary": report.summary(),
                "merges": [{"from": a, "to": b} for a, b in report.merges],
                "dropped_entities": [
                    {"name": n, "type": t, "reason": r}
                    for n, t, r in report.dropped_entities
                ],
                "dropped_relations": [
                    {"source": s, "target": t, "type": tp, "reason": rs}
                    for s, t, tp, rs in report.dropped_relations
                ],
                "deduped_relations": report.deduped_relations,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    print(f"  saved → graph.json  (report at normalization_report.json)")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("schools", nargs="*", help="austrian/monetarist/keynesian/rational_expectations")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    schools = list(args.schools)
    if args.all:
        schools = ["austrian", "monetarist", "keynesian", "rational_expectations"]
    if not schools:
        ap.print_help()
        return 1

    aliases = Aliases.load()
    for s in schools:
        _run_school(s, aliases, args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
