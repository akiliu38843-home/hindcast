"""#2 阶段1 · Point-in-time (vintage) 数据轨。

═══════════════════════════════════════════════════════════════════════
单向墙 · 本模块是 ex-ante 路径（引擎 / catalyst / 回测在"决策时刻 t"）
**唯一**允许读的数据源。本模块**只**返回"当时已发布值"(first-print/vintage)，
**没有任何到 revised 的代码路径**。严禁在此加入 revised/最新值访问。
revised 与 gap 在 research_layer.py（仅事后评估）。
═══════════════════════════════════════════════════════════════════════

实现：ALFRED realtime_start=realtime_end=<asof> 取 asof 当时现行版本，
按 spec.transform（yoy_pct 复用 fred._yoy_pct）变换，选"参考日 ≤ asof 的最近一条"
（镜像 cache.value_at 的 at-or-before），按 (var_id, asof) 落独立缓存
（cache/_vintage/<var_id>/<asof>.json，绝不碰 revised 的 cache/<var_id>/series.json）。

返回 plain dict（不冒充 pydantic FactValue：避免 Source Literal 耦合，
且让 vintage 轨自带独立形状，墙更清晰）。取不到 → None（"无 vintage"信号，
调用方按纪律标记单列、不得以 revised 兜底）。
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any, Optional

from .client import load_registry
from .sources.fred import _yoy_pct, fetch_observations_vintage

VINTAGE_CACHE = Path(__file__).resolve().parent / "cache" / "_vintage"


def _cache_path(var_id: str, asof: str) -> Path:
    return VINTAGE_CACHE / var_id / f"{asof}.json"


def vintage_value_at(var_id: str, asof: str) -> Optional[dict[str, Any]]:
    """var_id 在 `asof` 当时已发布的值（first-print，含 spec.transform）。

    Returns: {var_id, value, asof_obs, realtime_asof, series_id, transform,
              track:"vintage", source:"fred-alfred"} 或 None（无 vintage）。
    """
    cp = _cache_path(var_id, asof)
    if cp.exists():
        try:
            return json.loads(cp.read_text())
        except Exception:
            pass

    reg = load_registry()
    spec = reg.variables.get(var_id)
    if spec is None or spec.source != "fred":
        return None  # 阶段1 仅 FRED 系；非 FRED 序列阶段2 再扩

    d = dt.date.fromisoformat(asof)
    obs_start = (d - dt.timedelta(days=600)).isoformat()  # ≥12m 供 yoy + at-or-before
    try:
        obs = fetch_observations_vintage(spec.series_id, asof, obs_start, asof)
    except Exception:
        return None
    if not obs:
        return None

    if spec.transform == "yoy_pct":
        obs = _yoy_pct(obs)  # 复用 revised 路径同一变换逻辑，逐字一致

    # at-or-before：参考日 ≤ asof 的最近一条非空
    usable = [
        o for o in obs
        if o.get("value") not in (None, ".", "")
        and o.get("date") and o["date"] <= asof
    ]
    if not usable:
        return None
    last = usable[-1]
    try:
        val = float(last["value"])
    except Exception:
        return None

    out = {
        "var_id": var_id,
        "value": val,
        "asof_obs": last["date"],      # 该值对应的参考期
        "realtime_asof": asof,          # 按此 as-of 取的 vintage
        "series_id": spec.series_id,
        "transform": spec.transform,
        "track": "vintage",
        "source": "fred-alfred",
    }
    cp.parent.mkdir(parents=True, exist_ok=True)
    cp.write_text(json.dumps(out, ensure_ascii=False, indent=2))
    return out
