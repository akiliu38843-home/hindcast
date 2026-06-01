"""Step 2 of 04-EXECUTION — add YAML frontmatter to each converted .md.

Maps filename → metadata block. Prepends a `---\n...\n---\n` header if not
already present. Idempotent. Files without an entry in METADATA_MAP get a
minimal stub (school inferred from parent directory).

Run from 04-graphrag-build/:
    ./venv/bin/python scripts/add_frontmatter.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

CORPUS = Path(__file__).resolve().parent.parent / "corpus"

# Filename → metadata. doc_id is what CausalRAG's causal_dag.json references
# in cited_docs, so keep these in sync.
METADATA_MAP: dict[str, dict] = {
    # Austrian
    "human_action_mises.md": {
        "school": "austrian", "author": "Ludwig von Mises",
        "title": "Human Action", "year": 1949,
        "doc_id": "mises_human_action_1949",
    },
    "principles_menger.md": {
        "school": "austrian", "author": "Carl Menger",
        "title": "Principles of Economics", "year": 1871,
        "doc_id": "menger_principles_1871",
    },
    "theory_of_money_mises.md": {
        "school": "austrian", "author": "Ludwig von Mises",
        "title": "The Theory of Money and Credit", "year": 1912,
        "doc_id": "mises_theory_of_money_1912",
    },
    "man_economy_state_rothbard.md": {
        "school": "austrian", "author": "Murray Rothbard",
        "title": "Man, Economy, and State", "year": 1962,
        "doc_id": "rothbard_man_economy_state_1962",
    },
    "denationalisation_money_hayek.md": {
        "school": "austrian", "author": "F.A. Hayek",
        "title": "Denationalisation of Money", "year": 1976,
        "doc_id": "hayek_denationalisation_1976",
    },
    # Monetarist
    "friedman_nobel_1976.md": {
        "school": "monetarist", "author": "Milton Friedman",
        "title": "Inflation and Unemployment (Nobel Lecture)", "year": 1976,
        "doc_id": "friedman_nobel_1976",
    },
    "capitalism_freedom_friedman.md": {
        "school": "monetarist", "author": "Milton Friedman",
        "title": "Capitalism and Freedom", "year": 1962,
        "doc_id": "friedman_capitalism_freedom_1962",
    },
    # Keynesian
    "general_theory_keynes_1936.md": {
        "school": "keynesian", "author": "John Maynard Keynes",
        "title": "The General Theory of Employment, Interest, and Money",
        "year": 1936,
        "doc_id": "keynes_general_theory_1936",
    },
    "mmt_primer_wray.md": {
        "school": "keynesian", "author": "L. Randall Wray",
        "title": "Modern Money Theory: A Primer", "year": 2012,
        "doc_id": "wray_mmt_primer_2012",
    },
    # Rational Expectations
    "lucas_critique_1976.md": {
        "school": "rational_expectations", "author": "Robert Lucas",
        "title": "Econometric Policy Evaluation: A Critique", "year": 1976,
        "doc_id": "lucas_critique_1976",
    },
    # Cross-school
    "schools_contradictions.md": {
        "school": "cross_school", "author": "Hindcast Project",
        "title": "Cross-School Contradictions Catalog", "year": 2026,
        "doc_id": "cross_school_contradictions_v1",
    },
}


def has_frontmatter(content: str) -> bool:
    return content.lstrip().startswith("---\n")


def _load_sidecar(md: Path) -> dict | None:
    """Look for `<stem>.metadata.json` alongside the source PDF.
    Written by find_papers.py --download for frontier papers pulled from
    OpenAlex; lets the pipeline absorb new papers without editing the
    hardcoded METADATA_MAP below."""
    sidecar = md.with_suffix(".metadata.json")
    if not sidecar.exists():
        return None
    try:
        blob = json.loads(sidecar.read_text())
        # Keep only the YAML-friendly fields
        return {
            k: blob[k]
            for k in ("school", "author", "title", "year", "doc_id", "source", "openalex_id", "doi", "venue")
            if k in blob and blob[k] is not None
        }
    except Exception:
        return None


def add_one(md: Path) -> str:
    content = md.read_text()
    if has_frontmatter(content):
        return "skip"
    # Priority: explicit METADATA_MAP entry → sidecar → inferred stub
    meta = METADATA_MAP.get(md.name) or _load_sidecar(md)
    if meta is None:
        meta = {
            "school": md.parent.name,
            "title": md.stem.replace("_", " ").title(),
            "doc_id": md.stem,
        }
    fm = "---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + "---\n\n"
    md.write_text(fm + content)
    return f"OK ({meta.get('doc_id')})"


def main() -> int:
    if not CORPUS.exists():
        print(f"no corpus dir at {CORPUS}")
        return 1
    n = 0
    for md in sorted(CORPUS.rglob("*.md")):
        rel = md.relative_to(CORPUS)
        status = add_one(md)
        print(f"{status:30s} {rel}")
        n += 1
    print(f"\nprocessed {n} markdown files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
