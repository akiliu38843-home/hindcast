#!/usr/bin/env bash
# End-to-end frontier-paper ingestion wrapper.
#
# Usage:
#   ./scripts/ingest_paper.sh discover austrian          # search & list candidates
#   ./scripts/ingest_paper.sh fetch austrian W12345678  # download + convert + index
#   ./scripts/ingest_paper.sh fetch-then-update <school> <id1> [<id2> ...]
#
# Prereqs:
#   - venv at 04-graphrag-build/venv
#   - Query API on :8001 (only matters at retrieval time)
#   - Ollama for build_index (5 GB qwen2.5:7b-instruct)

set -e

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/venv/bin/python3"
cd "$ROOT"

cmd="${1:-help}"

case "$cmd" in
  discover)
    school="${2:?usage: discover <school>}"
    "$PY" scripts/find_papers.py --school "$school"
    echo
    echo "↗ Browse candidates: corpus/_candidates/${school}.json"
    echo "↗ Next: ./scripts/ingest_paper.sh fetch ${school} <Wid>"
    ;;
  fetch)
    school="${2:?usage: fetch <school> <Wid> [<Wid>...]}"
    shift 2
    for wid in "$@"; do
      echo "── downloading $wid into $school ──"
      "$PY" scripts/find_papers.py --school "$school" --download "$wid"
    done
    echo "── converting PDFs → MD ──"
    "$PY" scripts/pdf_to_md.py
    echo "── adding frontmatter (auto-pulls from .metadata.json sidecars) ──"
    "$PY" scripts/add_frontmatter.py | grep -v "^skip" || true
    echo "── incrementally indexing $school ──"
    "$PY" -m graphrag_local.build_index "$school" --max-chunks-per-doc 30
    echo
    echo "✓ Done. To pick up the new index, restart Query API:"
    echo "    pkill -f 'uvicorn graphrag_local'"
    echo "    NO_PROXY='*' $ROOT/venv/bin/uvicorn graphrag_local.query_api:app --port 8001 &"
    echo
    echo "Then add the new doc_id(s) to causal_rag/data/causal_dag.json"
    echo "  → 'school_default_docs.${school}' array"
    echo "to make CausalRAG cite them automatically."
    ;;
  help|*)
    grep -E '^# ' "$0" | sed 's/^# //'
    ;;
esac
