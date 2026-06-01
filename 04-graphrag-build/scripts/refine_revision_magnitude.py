"""精化① · 同参考期 首发布 vs 今天 修订量（去日期错位混淆，零-LLM）。

阶段2 裸 gap 的病：vintage 取"≤asof 最近一条"、revised 取另一天 → 比的是不同日，
FX/油的 0.78/1.91 是日期错位非修订。本脚本严格法：**锁定同一参考期 P**，
ALFRED 拉 P 的**全部修订历史**（realtime 跨全时间，observation 锁 P），
首条非空=首发布值、末条=今天值；|末−首| = P 的纯修订量。多 P 取均 →
per-series 真修订量级，定论"真修订 vs 仅追加"，无日期混淆。
"""
from __future__ import annotations

import json
from pathlib import Path

import requests

from factual_rag.sources.fred import _load_api_key

KEY = _load_api_key()
OBS = "https://api.stlouisfed.org/fred/series/observations"
NOPROXY = {"http": None, "https": None}

# 两组代表序列（series_id）—— 市场/利率类 vs 宏观聚合类
MKT = {"us_10y_yield": "DGS10", "fed_funds_rate": "DFF", "vix_index": "VIXCLS",
       "usdjpy_spot": "DEXJPUS", "wti_crude": "DCOILWTICO",
       "us_baa_10y_spread": "BAA10Y"}
MACRO = {"us_cpi_yoy": "CPIAUCSL", "us_core_cpi_yoy": "CPILFESL",
         "us_gdp_yoy": "GDPC1", "us_m2_yoy": "M2SL",
         "us_unemployment": "UNRATE", "us_nfci": "NFCI",
         "us_potential_gdp": "GDPPOT"}


def latest_series(sid):
    r = requests.get(OBS, params={"series_id": sid, "api_key": KEY,
                                  "file_type": "json", "sort_order": "asc",
                                  "limit": 100000}, timeout=30, proxies=NOPROXY)
    if r.status_code != 200:
        return []
    return [o for o in r.json().get("observations", [])
            if o.get("value") not in (".", None, "")]


def period_revision(sid, period_date):
    """ALFRED 拉该参考期全部修订历史；返回 |今天 − 首发布|（同期，无日错位）。"""
    r = requests.get(OBS, params={
        "series_id": sid, "api_key": KEY, "file_type": "json",
        "sort_order": "asc", "observation_start": period_date,
        "observation_end": period_date,
        "realtime_start": "1776-07-04", "realtime_end": "9999-12-31",
    }, timeout=30, proxies=NOPROXY)
    if r.status_code != 200:
        return None
    vals = []
    for o in r.json().get("observations", []):
        v = o.get("value")
        if v in (".", None, ""):
            continue
        try:
            vals.append(float(v))
        except Exception:
            pass
    if len(vals) < 1:
        return None
    return abs(vals[-1] - vals[0])  # 今天值 − 首发布值（同一参考期）


def assess(name, sid):
    s = latest_series(sid)
    if len(s) < 30:
        return name, sid, None, 0, "序列过短/无"
    # 取 ~15 个均匀跨史的参考期
    idx = [int(i * (len(s) - 1) / 14) for i in range(15)]
    revs = []
    for i in idx:
        rv = period_revision(sid, s[i]["date"])
        if rv is not None:
            revs.append(rv)
    if not revs:
        return name, sid, None, 0, "无修订历史"
    avg = sum(revs) / len(revs)
    mx = max(revs)
    verdict = "≈0 仅追加不修订" if avg < 0.02 else (
        "轻度修订" if avg < 0.3 else "显著修订")
    return name, sid, (avg, mx), len(revs), verdict


print("== 精化①：同参考期 |今天−首发布| 均（纯修订，无日期错位）==\n")
print("市场/利率类（阶段2 疑为'追加非修订'，本测定论）:")
out = []
for n, sid in MKT.items():
    name, sid, st, k, vd = assess(n, sid)
    a = f"{st[0]:.4f}(max{st[1]:.3f})" if st else "—"
    print(f"  {name:20s} {sid:12s} |rev|均={a:22s} n={k:2d}  {vd}")
    out.append({"var": name, "series": sid, "group": "market",
                "avg_abs_rev": st[0] if st else None,
                "max_abs_rev": st[1] if st else None, "verdict": vd})
print("\n宏观聚合类（阶段2 判真修订，本测定量）:")
for n, sid in MACRO.items():
    name, sid, st, k, vd = assess(n, sid)
    a = f"{st[0]:.4f}(max{st[1]:.3f})" if st else "—"
    print(f"  {name:20s} {sid:12s} |rev|均={a:22s} n={k:2d}  {vd}")
    out.append({"var": name, "series": sid, "group": "macro",
                "avg_abs_rev": st[0] if st else None,
                "max_abs_rev": st[1] if st else None, "verdict": vd})

json.dump(out, open("/tmp/hc_rerun/refine_revision.json", "w"),
          ensure_ascii=False, indent=1)
print("\n落盘 /tmp/hc_rerun/refine_revision.json")
print("注：宏观为 level series_id 的修订；catalyst 端到端 yoy 影响 #1 已测=67.9%(权威)。")
