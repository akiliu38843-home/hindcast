"""#2 阶段1 自证（零-LLM）：vintage 取数 + 单向墙可执行 + 结构无 revised 通路。

跑法：cd 04-graphrag-build && NO_PROXY='*' python scripts/verify_stage1_vintage.py
"""
from __future__ import annotations

import pathlib
import sys

from factual_rag import research_layer, vintage

VAR = "us_cpi_yoy"
# 对照 2026-05-19 早先 ALFRED smoke 的预期 vintage yoy（首发布）
DATES = {"1980-05-15": 14.58, "2008-11-15": 4.94, "2021-05-15": 4.15}

ok = True

print("── [1] vintage 取数 + 对照早先 smoke ──")
for d, exp in DATES.items():
    v = vintage.vintage_value_at(VAR, d)
    if v is None:
        print(f"  {d}: None（无 vintage）  ✗"); ok = False; continue
    near = abs(v["value"] - exp) < 0.3
    print(f"  {d}: vintage yoy={v['value']:.2f} (参考期{v['asof_obs']}, "
          f"realtime={v['realtime_asof']}) 期望≈{exp} {'✓' if near else '✗偏差'}")
    ok &= near

print("\n── [2] 单向墙：无 context 必抛、有 context 才给 ──")
for fn, name in ((research_layer.revised_value_at, "revised_value_at"),
                 (research_layer.gap_at, "gap_at")):
    try:
        fn(VAR, "2008-11-15")  # 故意不传 context
        print(f"  {name} 无 context 未抛  ✗（墙漏）"); ok = False
    except RuntimeError as e:
        print(f"  {name} 无 context → RuntimeError ✓ ({str(e)[:42]}…)")
    except TypeError:
        print(f"  {name} 无 context → TypeError(强制 kw) ✓")

g = research_layer.gap_at(VAR, "2008-11-15", context="posthoc_evaluation")
if g:
    print(f"  gap_at(+context): revised={g['revised']} vintage={g['vintage']} "
          f"gap={g['gap']:+.3f} ✓（修订把当时值改了 {g['gap']:+.3f}pp）")
else:
    print("  gap_at(+context) → None ✗"); ok = False

print("\n── [3] 结构(AST,不被注释/docstring骗)：vintage.py 无 revised 通路 ──")
import ast
src = (pathlib.Path(__file__).resolve().parent.parent
       / "factual_rag" / "vintage.py").read_text()
tree = ast.parse(src)
imported, calls = set(), set()
REV = {"value_at", "load_series", "latest", "fetch_series", "fetch_latest",
       "get_snapshot", "get_latest"}
for n in ast.walk(tree):
    if isinstance(n, ast.ImportFrom):
        for a in n.names:
            imported.add(a.name)
    elif isinstance(n, ast.Import):
        for a in n.names:
            imported.add(a.name.split(".")[0])
    elif isinstance(n, ast.Attribute):          # X.value_at 这类属性访问
        calls.add(n.attr)
    elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
        calls.add(n.func.id)
bad_imp = (imported & REV) | ({"cache"} & imported)
bad_call = {c for c in calls if c in REV}       # 真实属性/函数调用，非文本
bad = sorted(bad_imp | bad_call)
print(f"  AST 导入名={sorted(imported)}")
print(f"  AST 命中 revised 通路(导入或调用): {bad or '无'} {'✓' if not bad else '✗'}")
ok &= not bad

print("\n" + ("✅ 阶段1 自证全过" if ok else "❌ 自证有项未过（见上 ✗）"))
sys.exit(0 if ok else 1)
