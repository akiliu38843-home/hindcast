"""#2 阶段2 · 逐 FRED 序列 ALFRED 覆盖/修订审计（零-LLM，不假设必探）。

吸取 #1 教训（曾瞎猜 ALFRED~1997）：对 registry 全部 FRED 序列逐个查
`series/vintagedates`，定 ① 是否真被修订(vintage 数) ② 最早 vintage(覆盖回溯)。
分类：不修订/ALFRED无 → vintage≈revised或不适用；修订敏感·全覆盖 → 可vintage；
修订敏感·覆盖受限 → 早期按规矩A标"无vintage"不兜底。再抽验 vintage_value_at
对非CPI修订序列通用可用。
"""
from __future__ import annotations

import json
from pathlib import Path

import requests

from factual_rag import vintage
from factual_rag.sources.fred import _load_api_key

KEY = _load_api_key()
VD = "https://api.stlouisfed.org/fred/series/vintagedates"
NOPROXY = {"http": None, "https": None}
REG = json.loads((Path(__file__).resolve().parent.parent
                  / "factual_rag" / "data" / "variable_registry.json").read_text())
VS = REG.get("variables", REG)
FRED = sorted((vid, v["series_id"], v.get("transform"))
              for vid, v in VS.items() if v.get("source") == "fred")


def vintages(series_id: str):
    try:
        r = requests.get(VD, params={"series_id": series_id, "api_key": KEY,
                                     "file_type": "json"}, timeout=30, proxies=NOPROXY)
        if r.status_code != 200:
            return None, None, None, f"HTTP{r.status_code}"
        vd = r.json().get("vintage_dates", [])
        if not vd:
            return 0, None, None, "ALFRED空"
        return len(vd), vd[0], vd[-1], "ok"
    except Exception as e:
        return None, None, None, f"{type(e).__name__}"


rows = []
print(f"逐序列探 ALFRED vintagedates（{len(FRED)} 个）…\n")
for vid, sid, tr in FRED:
    n, first, last, st = vintages(sid)
    if st != "ok":
        cls = "ALFRED不可用→不适用vintage(按规矩A:其值禁ex-ante或仅当不修订证据下用)"
    elif n <= 3:
        cls = "几乎不修订→vintage≈revised(低优先,市场/利率类常如此)"
    else:
        cls = f"修订敏感·覆盖自{first}"
    rows.append({"var": vid, "series": sid, "transform": tr,
                 "n_vintages": n, "first": first, "last": last,
                 "status": st, "class": cls})
    print(f"  {vid:30s} {sid:16s} n={str(n):>5} first={str(first):<12} {st:8s} {cls}")

# 抽验 vintage_value_at 对非 CPI 修订敏感序列通用可用
print("\n── 抽验通用 vintage_value_at（非 CPI 修订序列）──")
for vid, d in (("us_core_cpi_yoy", "2009-06-15"),
               ("us_unemployment", "2009-06-15"),
               ("us_gdp_yoy", "2009-06-15"),
               ("us_m2_yoy", "2009-06-15")):
    v = vintage.vintage_value_at(vid, d)
    print(f"  {vid:18s}@{d}: "
          + (f"vintage={v['value']:.3f} (参考期{v['asof_obs']}) ✓" if v else "None(无vintage/无覆盖)"))

cov = sum(1 for r in rows if r["status"] == "ok" and (r["n_vintages"] or 0) > 3)
norev = sum(1 for r in rows if r["status"] == "ok" and (r["n_vintages"] or 0) <= 3)
na = sum(1 for r in rows if r["status"] != "ok")
print(f"\n汇总：修订敏感(可vintage) {cov} | 几乎不修订(≈revised) {norev} | "
      f"ALFRED不可用 {na}  /共 {len(rows)}")
json.dump(rows, open("/tmp/hc_rerun/stage2_alfred_coverage.json", "w"),
          ensure_ascii=False, indent=1)
print("落盘 /tmp/hc_rerun/stage2_alfred_coverage.json")
