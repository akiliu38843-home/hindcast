#!/usr/bin/env bash
# 抓单个开放替代材料 + 落 provenance 旁注。
# 用法: ./fetch_open_substitute.sh <url> <out_path> <license_url> [notes]
# 仅供已确认开放可得 / 公开访问的源。不抓盗版聚合站。
set -euo pipefail

URL="$1"; OUT="$2"; LIC="$3"; NOTES="${4:-}"
mkdir -p "$(dirname "$OUT")"

code=$(curl -sL -A "Mozilla/5.0 (HindcastRAG/0.1 academic-rag-project)" \
            --max-time 60 -o "$OUT" -w "%{http_code}" "$URL")
size=$(wc -c < "$OUT" | tr -d ' ')

cat > "${OUT}.provenance.json" <<EOF
{
  "source_url": "$URL",
  "fetched_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "http_status": "$code",
  "content_length_bytes": $size,
  "source_license_url": "$LIC",
  "fetched_by": "RAG side, academic non-commercial RAG indexing",
  "notes": "$NOTES",
  "honest_label": "open substitute material; original copyrighted book NOT included"
}
EOF

echo "[$code] $size bytes → $OUT"
echo "       provenance → ${OUT}.provenance.json"
