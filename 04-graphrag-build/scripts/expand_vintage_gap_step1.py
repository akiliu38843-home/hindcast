"""RAG 迭代第1步（零-LLM）：vintage+gap 扩到全部真修订宏观序列。

对每个真修订序列，在其 ALFRED 覆盖 span 内采样 ~12 日期，调现成
research_layer.gap_at（暖 vintage 缓存 + 取 revised + 算 gap）。
规矩A：早于该序列 ALFRED 首版的日期=无 vintage，**不查不顶替**，只记边界。
诚实：yoy 序列 gap 单位=yoy 个百分点(换基不变,可信)；level 序列 gap=原单位
(不可跨序列裸比，承 Stage2 换基教训)。产出 gap 研究素材数据集 + 覆盖/单位诚实表。
"""
from __future__ import annotations

import datetime as dt
import json

from factual_rag import research_layer

CTX = "posthoc_evaluation"
COV = {r["var"]: r for r in json.load(open("/tmp/hc_rerun/stage2_alfred_coverage.json"))}

# 真修订宏观序列 + 单位标注（yoy=换基不变可信；level=原单位不可跨序列裸比）
REVISED = {
    "us_core_cpi_yoy": "yoy个pp", "us_gdp_yoy": "yoy个pp", "us_m2_yoy": "yoy个pp",
    "us_unemployment": "level(%)", "us_labor_participation": "level(%)",
    "us_nfci": "level(指数)", "us_potential_gdp": "level($bn)",
    "us_nairu": "level(%)", "us_private_credit_to_gdp": "level(%GDP)",
    "us_public_debt_pct_gdp": "level(%GDP)",
    "us_private_investment_pct_gdp": "level(%GDP)",
    "us_fiscal_deficit_pct_gdp": "level(%GDP)", "us_tfp": "level(指数)",
}


def sample_dates(first_vintage: str, n: int = 12):
    f = dt.date.fromisoformat(first_vintage)
    end = dt.date(2025, 12, 15)
    if f >= end:
        return []
    days = (end - f).days
    return [(f + dt.timedelta(days=int(i * days / (n - 1)))).isoformat()
            for i in range(n)]


out = {}
print("== RAG 第1步：vintage+gap 扩到真修订序列（零-LLM）==\n")
for var, unit in REVISED.items():
    cov = COV.get(var, {})
    first = cov.get("first")
    if cov.get("status") != "ok" or not first:
        out[var] = {"unit": unit, "status": "ALFRED不可用→规矩A:禁ex-ante不顶替"}
        print(f"  {var:30s} ✗ ALFRED 不可用（留白不顶替）")
        continue
    gaps, miss = [], 0
    for d in sample_dates(first):
        g = research_layer.gap_at(var, d, context=CTX)
        if g is None:
            miss += 1
            continue
        gaps.append(g["gap"])
    if not gaps:
        out[var] = {"unit": unit, "first_vintage": first,
                    "status": f"revised缺/取不到({miss})→无gap素材"}
        print(f"  {var:30s} first={first}  无可用 gap（revised 侧缺 {miss}）")
        continue
    aa = sum(abs(x) for x in gaps) / len(gaps)
    out[var] = {"unit": unit, "first_vintage": first,
                "n": len(gaps), "miss": miss,
                "mean_abs_gap": round(aa, 4),
                "max_abs_gap": round(max(abs(x) for x in gaps), 4),
                "note": f"早于 {first} = 无 vintage（规矩A 留白不顶替）；gap 单位={unit}，"
                        f"{'换基不变可信' if unit.startswith('yoy') else '原单位,不可跨序列裸比'}"}
    print(f"  {var:30s} first={first} n={len(gaps):2d} "
          f"|gap|均={aa:.4f} max={max(abs(x) for x in gaps):.4f} [{unit}]")

json.dump(out, open("/tmp/hc_rerun/gap_dataset_step1.json", "w"),
          ensure_ascii=False, indent=1)
print("\nvintage 缓存已暖（cache/_vintage/）；gap 研究素材落盘 "
      "/tmp/hc_rerun/gap_dataset_step1.json")
print("诚实：yoy 序列 gap 可信(换基不变)；level 序列 gap 各自原单位、勿跨序列裸比。")
