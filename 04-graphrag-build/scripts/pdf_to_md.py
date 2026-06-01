"""Step 2 of 04-EXECUTION — convert all corpus PDFs to Markdown.

Walks corpus/<school>/*.pdf, writes corpus/<school>/*.md alongside.
Skips files where the .md already exists. Prints a one-line summary per file.

Run from 04-graphrag-build/:
    ./venv/bin/python scripts/pdf_to_md.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

try:
    import pymupdf4llm
except ImportError:
    sys.exit("pymupdf4llm not installed; activate the venv and rerun")

CORPUS = Path(__file__).resolve().parent.parent / "corpus"


def convert_one(pdf: Path) -> tuple[str, int, float]:
    """Returns (status, bytes_md, seconds)."""
    md_path = pdf.with_suffix(".md")
    if md_path.exists() and md_path.stat().st_size > 0:
        return ("skip", md_path.stat().st_size, 0.0)
    t0 = time.time()
    try:
        text = pymupdf4llm.to_markdown(str(pdf), show_progress=False)
    except Exception as e:
        return (f"FAIL: {e!s}", 0, time.time() - t0)
    md_path.write_text(text)
    return ("OK", md_path.stat().st_size, time.time() - t0)


def main() -> int:
    if not CORPUS.exists():
        print(f"no corpus dir at {CORPUS}")
        return 1
    total = 0
    ok = 0
    for pdf in sorted(CORPUS.rglob("*.pdf")):
        total += 1
        rel = pdf.relative_to(CORPUS)
        status, size, secs = convert_one(pdf)
        if status.startswith("OK") or status == "skip":
            ok += 1
        print(f"{status:8s} {rel}  {size:>10d} bytes  ({secs:.1f}s)")
    print(f"\n{ok}/{total} converted (or already present)")
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())
