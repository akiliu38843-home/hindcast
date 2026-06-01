"""Month-bucketed JSONL cache for events.

Layout:
    factual_rag/events/cache/<source>/<YYYY-MM>.jsonl
        one EventRecord per line, idempotent dedup by event_id

API:
    append(records, source)
    load(source=None, start=None, end=None, tag=None, keyword=None) → list[EventRecord]
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from .schema import EventRecord, EventSource

CACHE_DIR = Path(__file__).resolve().parent / "cache"


def _month_path(source: str, asof: str) -> Path:
    return CACHE_DIR / source / f"{asof[:7]}.jsonl"


def append(records: list[EventRecord]) -> int:
    """Idempotent append — re-adding same event_id is a no-op."""
    by_path: dict[Path, list[EventRecord]] = {}
    for r in records:
        by_path.setdefault(_month_path(r.source, r.date), []).append(r)

    added = 0
    for path, batch in by_path.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        existing_ids: set[str] = set()
        if path.exists():
            for line in path.read_text().splitlines():
                try:
                    existing_ids.add(json.loads(line)["event_id"])
                except Exception:
                    continue
        with path.open("a") as f:
            for r in batch:
                if r.event_id in existing_ids:
                    continue
                f.write(json.dumps(r.model_dump(), ensure_ascii=False) + "\n")
                existing_ids.add(r.event_id)
                added += 1
    return added


def load(
    source: EventSource | None = None,
    start: str | None = None,
    end: str | None = None,
    tag: str | None = None,
    keyword: str | None = None,
    limit: int = 1000,
) -> list[EventRecord]:
    """Walk JSONL files; filter; return sorted by date desc."""
    sources = [source] if source else _list_sources()
    start_d = dt.date.fromisoformat(start) if start else None
    end_d = dt.date.fromisoformat(end) if end else None
    kw = keyword.lower() if keyword else None

    out: list[EventRecord] = []
    for s in sources:
        sdir = CACHE_DIR / s
        if not sdir.exists():
            continue
        for jsonl in sdir.glob("*.jsonl"):
            month = jsonl.stem
            if start_d and month < start_d.strftime("%Y-%m"):
                continue
            if end_d and month > end_d.strftime("%Y-%m"):
                continue
            for line in jsonl.read_text().splitlines():
                try:
                    rec = EventRecord.model_validate(json.loads(line))
                except Exception:
                    continue
                if start_d and dt.date.fromisoformat(rec.date) < start_d:
                    continue
                if end_d and dt.date.fromisoformat(rec.date) > end_d:
                    continue
                if tag and tag not in rec.tags:
                    continue
                if kw and kw not in (rec.headline + " " + rec.body).lower():
                    continue
                out.append(rec)

    out.sort(key=lambda r: r.date, reverse=True)
    return out[:limit]


def _list_sources() -> list[str]:
    if not CACHE_DIR.exists():
        return []
    return sorted(p.name for p in CACHE_DIR.iterdir() if p.is_dir())


def stats() -> dict:
    """Per-source row count + date range."""
    out: dict[str, dict] = {}
    for s in _list_sources():
        sdir = CACHE_DIR / s
        total = 0
        min_date: str | None = None
        max_date: str | None = None
        for jsonl in sdir.glob("*.jsonl"):
            for line in jsonl.read_text().splitlines():
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                total += 1
                d = rec.get("date")
                if d:
                    if min_date is None or d < min_date:
                        min_date = d
                    if max_date is None or d > max_date:
                        max_date = d
        out[s] = {"count": total, "min_date": min_date, "max_date": max_date}
    return out
