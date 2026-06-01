"""OCR scanned/image-only PDFs with ocrmac (macOS Vision API).

Hybrid strategy: for each page, first try pymupdf text extraction. If the
result has fewer than MIN_CHARS characters, render the page to PNG and OCR
with ocrmac instead. This makes the script idempotent and fast for
text-native sections inside an otherwise scanned book.

Output: corpus/<school>/<stem>_ocr.md alongside the original PDF.

Run from 04-graphrag-build/:
    ./venv/bin/python scripts/ocr_pdf.py corpus/austrian/human_action_mises.pdf
    ./venv/bin/python scripts/ocr_pdf.py corpus/austrian/theory_of_money_mises.pdf

Or batch:
    ./venv/bin/python scripts/ocr_pdf.py corpus/austrian/*.pdf
"""

from __future__ import annotations

import io
import sys
import time
from pathlib import Path

import pymupdf
from PIL import Image

try:
    from ocrmac import ocrmac
except ImportError:
    sys.exit("ocrmac not installed: ./venv/bin/pip install ocrmac")

MIN_CHARS = 100  # pages below this get OCR'd
DPI = 200  # render resolution for OCR


def ocr_page(page: pymupdf.Page) -> str:
    """Render page → PIL Image → ocrmac → joined text."""
    pix = page.get_pixmap(dpi=DPI)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    annotations = ocrmac.OCR(img).recognize()
    # ocrmac returns list of (text, confidence, bbox)
    lines = [a[0] for a in annotations]
    return "\n".join(lines)


def process(pdf: Path) -> Path:
    out = pdf.with_name(pdf.stem + "_ocr.md")
    if out.exists() and out.stat().st_size > 1000:
        print(f"skip (already done): {out}")
        return out

    doc = pymupdf.open(pdf)
    total = doc.page_count
    chunks: list[str] = []
    ocr_pages = 0
    native_pages = 0
    t0 = time.time()

    for i, page in enumerate(doc):
        native = page.get_text()
        if len(native) >= MIN_CHARS:
            text = native
            native_pages += 1
        else:
            text = ocr_page(page)
            ocr_pages += 1
        chunks.append(f"\n\n<!-- page {i+1} -->\n\n{text}")
        if (i + 1) % 50 == 0:
            elapsed = time.time() - t0
            rate = (i + 1) / elapsed if elapsed else 0
            eta = (total - i - 1) / rate if rate else 0
            print(f"  {i+1}/{total} pp  (native={native_pages}, ocr={ocr_pages}, {rate:.1f} pp/s, eta {eta:.0f}s)")
            sys.stdout.flush()

    doc.close()
    out.write_text("".join(chunks))
    secs = time.time() - t0
    print(f"OK {pdf.name}: {total} pp (native={native_pages}, ocr={ocr_pages}) in {secs:.1f}s → {out.name} ({out.stat().st_size} bytes)")
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 1
    for arg in argv:
        path = Path(arg)
        if not path.exists():
            print(f"skip (missing): {path}")
            continue
        if path.suffix.lower() != ".pdf":
            print(f"skip (not PDF): {path}")
            continue
        process(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
