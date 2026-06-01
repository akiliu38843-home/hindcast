"""Chunking — split frontmatter-stripped markdown into ~600-token windows.

Token estimation is approximate (4 chars ≈ 1 token for English / mixed). Good
enough for window sizing; the LLM never sees the count.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import yaml

from .schema import Chunk, School

TARGET_TOKENS = 600
OVERLAP_TOKENS = 80
CHARS_PER_TOKEN = 4


def strip_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}, text
    meta = yaml.safe_load(text[4:end])
    body = text[end + 5 :]
    return meta or {}, body


def split_paragraphs(text: str) -> list[str]:
    # Treat 1+ blank lines as a paragraph boundary; also coalesce
    # tightly-formatted page break markers from ocr_pdf.py.
    text = re.sub(r"<!--\s*page\s+\d+\s*-->", "\n\n", text)
    parts = re.split(r"\n\s*\n", text)
    return [p.strip() for p in parts if p.strip()]


def chunk_markdown(md_path: Path, school: School, doc_id: str) -> list[Chunk]:
    raw = md_path.read_text()
    _, body = strip_frontmatter(raw)
    paragraphs = split_paragraphs(body)

    target_chars = TARGET_TOKENS * CHARS_PER_TOKEN
    overlap_chars = OVERLAP_TOKENS * CHARS_PER_TOKEN

    chunks: list[Chunk] = []
    buf: list[str] = []
    buf_len = 0

    def flush() -> None:
        nonlocal buf, buf_len
        if not buf:
            return
        text = "\n\n".join(buf).strip()
        if len(text) < 200:
            buf, buf_len = [], 0
            return
        cid = _chunk_id(doc_id, len(chunks), text)
        chunks.append(
            Chunk(
                id=cid,
                school=school,
                doc_id=doc_id,
                text=text,
                token_estimate=len(text) // CHARS_PER_TOKEN,
            )
        )
        # Carry overlap tail
        tail = text[-overlap_chars:]
        buf = [tail]
        buf_len = len(tail)

    for p in paragraphs:
        if buf_len + len(p) > target_chars:
            flush()
        buf.append(p)
        buf_len += len(p) + 2  # account for joiner

    flush()
    return chunks


def _chunk_id(doc_id: str, idx: int, text: str) -> str:
    h = hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]
    return f"{doc_id}::c{idx:04d}::{h}"
