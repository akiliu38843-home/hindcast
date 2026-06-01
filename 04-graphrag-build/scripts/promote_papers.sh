#!/usr/bin/env bash
# Promote already-ingested pending papers into CausalRAG's cited_docs.
#
# Auto-discover runs in --auto-ingest mode put the new docs into the corpus
# AND build the index, but stop short of adding them to
# causal_rag/data/causal_dag.json::school_default_docs. This script does
# that final promotion after human review.
#
# Usage:
#   ./scripts/promote_papers.sh 2026-05-14            # promote everything from that date
#   ./scripts/promote_papers.sh 2026-05-14 austrian   # one school only
#
# Pass --dry-run as the last arg to preview what would be added.

set -e

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/venv/bin/python3"
cd "$ROOT"

date_arg="${1:-}"
if [ -z "$date_arg" ]; then
  echo "Usage: $0 <YYYY-MM-DD> [<school>] [--dry-run]" >&2
  echo "Available pending dates:" >&2
  ls -1 "$ROOT/corpus/_pending/" 2>/dev/null | sed 's/^/  /' >&2 || true
  exit 1
fi

manifest_dir="$ROOT/corpus/_pending/$date_arg"
if [ ! -d "$manifest_dir" ]; then
  echo "No manifest directory: $manifest_dir" >&2
  exit 1
fi

school_arg=""
dry_run=0
for a in "${@:2}"; do
  if [ "$a" = "--dry-run" ]; then dry_run=1
  else school_arg="$a"
  fi
done

"$PY" - <<EOF
import json
import sys
from pathlib import Path

manifest_dir = Path("$manifest_dir")
dry_run = bool($dry_run)
school_arg = "$school_arg"

dag_file = Path("$ROOT/causal_rag/data/causal_dag.json")
blob = json.loads(dag_file.read_text())
defaults = blob.setdefault("school_default_docs", {})

added = []
for manifest in sorted(manifest_dir.glob("*.json")):
    school = manifest.stem
    if school.startswith("_") or school == "manifest":
        continue
    if school_arg and school != school_arg:
        continue
    papers = json.loads(manifest.read_text()) or []
    if not papers:
        continue
    bucket = defaults.setdefault(school, [])
    for p in papers:
        # The doc_id was guessed/saved by auto_discover at ingestion time.
        did = p.get("guessed_doc_id") or p.get("doc_id")
        if not did:
            print(f"  ⚠ no doc_id for {p.get('openalex_id')}; skipping")
            continue
        if did in bucket:
            print(f"  · already promoted: {school}/{did}")
            continue
        added.append((school, did))
        if not dry_run:
            bucket.append(did)
        else:
            print(f"  [dry-run] would add {school}/{did}")

if added and not dry_run:
    dag_file.write_text(json.dumps(blob, ensure_ascii=False, indent=2))

if added:
    print()
    print(f"{'Would add' if dry_run else 'Added'} {len(added)} doc_id(s) to school_default_docs:")
    for s, d in added:
        print(f"  + {s}: {d}")
elif not dry_run:
    print("No new doc_ids to promote (all already in school_default_docs or no manifests).")
EOF

if [ "$dry_run" = "0" ]; then
  echo
  echo "Restart Query API to pick up the new chunks in cache:"
  echo "    pkill -f 'uvicorn graphrag_local'"
  echo "    NO_PROXY='*' $ROOT/venv/bin/uvicorn graphrag_local.query_api:app --port 8001 &"
fi
