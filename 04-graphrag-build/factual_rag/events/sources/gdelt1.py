"""GDELT 1.0 Events DB adapter — structured historical events 1979-04 → 2017.

GDELT 1.0 Events is a real data platform (free, no key): CAMEO-coded
actor→action→target tuples with source URL + tone, covering 1979-04-01
onward. This fills the 1979–2017 window that GDELT 2.0 (2015+) and the
RSS adapters (recent only) can't reach.

File layout (http://data.gdeltproject.org/events/):
  ≤ 2005           : YYYY.zip            (yearly)
  2006-01 … 2013-03: YYYYMM.zip          (monthly)
  2013-04-01 +     : YYYYMMDD.export.CSV.zip (daily)

Format: 57 tab-delimited columns, no header. We use:
  col 1  SQLDATE (YYYYMMDD)
  col 6  Actor1Name
  col 16 Actor2Name
  col 28 EventRootCode (CAMEO root)
  col 30 GoldsteinScale
  col 31 NumMentions
  col 34 AvgTone
  last   SOURCEURL

GDELT 1.0 Events has no headline text — we synthesize one from
Actor1 + CAMEO-root verb + Actor2. Macro-relevance = CAMEO root filter
(threaten/sanction/fight/protest/reduce-relations/...) since pre-2013
files have no GKG themes.

pre-1979 (1971/1973): no free structured source exists — left empty
by design (documented).
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import zipfile

import requests

from ..schema import EventRecord
from ._common import event_id, fetched_now

BASE = "http://data.gdeltproject.org/events"

# CAMEO EventRootCode → short verb, restricted to macro/geopolitically
# load-bearing roots (war / sanctions / threats / protest / diplomacy).
CAMEO_ROOT: dict[str, str] = {
    "06": "engages material cooperation with",
    "07": "provides aid to",
    "08": "yields to",
    "10": "demands of",
    "11": "disapproves of",
    "12": "rejects",
    "13": "threatens",
    "14": "protests against",
    "15": "shows force posture toward",
    "16": "reduces relations with",
    "17": "coerces / sanctions",
    "18": "assaults",
    "19": "fights",
    "20": "uses mass violence against",
}
# Only these roots are kept (high macro signal).
KEEP_ROOTS = set(CAMEO_ROOT.keys())

# Column indices (GDELT 1.0 Events, 0-based)
C_SQLDATE = 1
C_ACTOR1 = 6
C_ACTOR1_CC = 7      # Actor1 CountryCode (3-letter)
C_ACTOR2 = 16
C_ACTOR2_CC = 17     # Actor2 CountryCode
C_ROOT = 28
C_GOLDSTEIN = 30
C_NUMMENTIONS = 31
C_AVGTONE = 34

# Macro-relevance filter (transparent, rule-based — not per-event curation).
# Keep an event only if an actor is a great power / major economy / energy
# bloc, OR an actor name carries a macro-policy keyword. This focuses
# GDELT 1.0's conflict-oriented feed on events that move FX / rates /
# commodities, dropping purely-local conflicts (e.g. 1979 Sino-Vietnam war
# dominates raw mention counts but is noise for a USD-macro backtest).
MACRO_COUNTRY = {
    "USA", "GBR", "JPN", "CHN", "DEU", "FRA", "ITA", "RUS", "SUN",  # SUN=USSR
    "SAU", "IRN", "IRQ", "ISR", "EUR", "CAN", "CHE", "KOR", "IND",
    "UKR", "NLD", "ARE", "VEN",  # oil/sanctions-relevant
}
MACRO_NAME_KW = (
    "FED", "CENTRAL BANK", "TREASURY", "FINANCE MINIST", "GOVERNMENT",
    "OPEC", "OIL", "ENERGY", "MONETARY", "SANCTION", "TARIFF", "TRADE",
    "PRESIDENT", "PRIME MINISTER", "EUROPEAN UNION", "IMF", "WORLD BANK",
)


def _is_macro(a1: str, cc1: str, a2: str, cc2: str) -> bool:
    if cc1 in MACRO_COUNTRY or cc2 in MACRO_COUNTRY:
        return True
    blob = f"{a1} {a2}".upper()
    return any(kw in blob for kw in MACRO_NAME_KW)


def _file_for(d: dt.date) -> str:
    if d.year <= 2005:
        return f"{d.year}.zip"
    if d < dt.date(2013, 4, 1):
        return f"{d.year}{d.month:02d}.zip"
    return f"{d.year}{d.month:02d}{d.day:02d}.export.CSV.zip"


def _files_in_window(start: dt.date, end: dt.date) -> list[str]:
    """Distinct GDELT-1.0 file names covering [start, end]."""
    files: list[str] = []
    seen: set[str] = set()
    cur = start
    while cur <= end:
        f = _file_for(cur)
        if f not in seen:
            seen.add(f)
            files.append(f)
        # advance: daily files → +1d, monthly → +~28d, yearly → +1y-ish
        if cur.year <= 2005:
            cur = dt.date(cur.year + 1, 1, 1)
        elif cur < dt.date(2013, 4, 1):
            # jump to first of next month
            cur = (cur.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        else:
            cur = cur + dt.timedelta(days=1)
    return files


def _download_csv_rows(fname: str):
    """Yield CSV rows (list[str]) from a GDELT 1.0 zip, streamed."""
    url = f"{BASE}/{fname}"
    try:
        r = requests.get(url, timeout=120, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200 or len(r.content) < 100:
            return
        zf = zipfile.ZipFile(io.BytesIO(r.content))
        name = zf.namelist()[0]
        with zf.open(name) as fh:
            text = io.TextIOWrapper(fh, encoding="utf-8", errors="replace")
            for row in csv.reader(text, delimiter="\t"):
                yield row
    except Exception:
        return


def _synth_headline(a1: str, root: str, a2: str) -> str:
    verb = CAMEO_ROOT.get(root, "acts toward")
    a1 = (a1 or "Unknown actor").title()
    a2 = (a2 or "").title()
    return f"{a1} {verb} {a2}".strip()


def fetch_window(start: str, end: str, limit: int = 40) -> list[EventRecord]:
    """Pull GDELT 1.0 macro events in [start, end] (YYYY-MM-DD).

    Returns top-`limit` by NumMentions after CAMEO-root + date filtering
    and source-URL dedup. Empty for pre-1979-04 windows.
    """
    sd = dt.date.fromisoformat(start)
    ed = dt.date.fromisoformat(end)
    if ed < dt.date(1979, 4, 1):
        return []
    sd = max(sd, dt.date(1979, 4, 1))

    sql_lo = int(sd.strftime("%Y%m%d"))
    sql_hi = int(ed.strftime("%Y%m%d"))
    now = fetched_now()

    # GDELT 1.0 Events are actor→action→target tuples (no article title /
    # often no source URL pre-2013). Raw rows collapse to low-cardinality
    # synthesized headlines. So aggregate per (date, actor1, root, actor2):
    # one "daily relation event" with summed mentions + best |tone| + a
    # representative source URL. This is the right granularity for an event
    # window: "1979-10-08 United States coerces/sanctions Iran (47 mentions)".
    agg: dict[tuple[int, str, str, str], dict] = {}

    for fname in _files_in_window(sd, ed):
        for row in _download_csv_rows(fname):
            if len(row) < 35:
                continue
            try:
                sqldate = int(row[C_SQLDATE])
            except Exception:
                continue
            if sqldate < sql_lo or sqldate > sql_hi:
                continue
            root = (row[C_ROOT] or "").strip()
            if root not in KEEP_ROOTS:
                continue
            try:
                mentions = int(row[C_NUMMENTIONS] or 0)
                tone = float(row[C_AVGTONE] or 0.0)
            except Exception:
                mentions, tone = 0, 0.0
            if mentions < 1:
                continue
            a1 = (row[C_ACTOR1] or "").strip()
            a2 = (row[C_ACTOR2] or "").strip()
            if not a1 and not a2:
                continue
            cc1 = (row[C_ACTOR1_CC] or "").strip()
            cc2 = (row[C_ACTOR2_CC] or "").strip()
            if not _is_macro(a1, cc1, a2, cc2):
                continue
            src_url = (row[-1] or "").strip()
            key = (sqldate, a1, root, a2)
            e = agg.get(key)
            if e is None:
                agg[key] = {"m": mentions, "tone": tone, "url": src_url, "n": 1}
            else:
                e["m"] += mentions
                e["n"] += 1
                if abs(tone) > abs(e["tone"]):
                    e["tone"] = tone
                if not e["url"] and src_url:
                    e["url"] = src_url

    ranked = sorted(agg.items(), key=lambda kv: kv[1]["m"], reverse=True)
    out: list[EventRecord] = []
    for (sqldate, a1, root, a2), v in ranked[:limit]:
        headline = _synth_headline(a1, root, a2)
        iso = f"{str(sqldate)[:4]}-{str(sqldate)[4:6]}-{str(sqldate)[6:8]}"
        out.append(
            EventRecord(
                event_id=event_id(iso, "gdelt", headline),
                date=iso,
                source="gdelt",
                headline=headline,
                body=f"CAMEO root {root}; total_mentions={v['m']}; event_rows={v['n']}; peak_tone={v['tone']:.1f}; src={v['url']}",
                url=v["url"],
                tags=[],
                signal_impacts={},
                fetched_at=now,
            )
        )
    return out
