"""#2 阶段1 · 事后评估/研究层 —— revised + gap。

═══════════════════════════════════════════════════════════════════════
单向墙（可执行，非仅注释）· 本模块**仅供事后诚实评估/研究**：把账本错误
拆成"学派推理错" vs "当时喂它的数据本就错"，以及把 gap=revised−vintage
作为"我们理论"的事后经验材料（仍受 17-ADR §4 样本外铁律约束）。

**严禁** ex-ante / catalyst / 决策时刻 t 调用。强制：所有函数必须显式传
context="posthoc_evaluation"，否则 RuntimeError。墙模糊 = #1 的 67.9% 前视
原样重来。vintage（决策唯一可喂）在 vintage.py。
═══════════════════════════════════════════════════════════════════════
"""
from __future__ import annotations

from typing import Any, Optional

from . import client, vintage

_CTX = "posthoc_evaluation"


def _wall(context: str) -> None:
    if context != _CTX:
        raise RuntimeError(
            "WALL VIOLATION: research_layer (revised/gap) 仅事后评估可用，"
            "禁止 ex-ante/catalyst/回测决策时刻调用。"
            f"须显式传 context='{_CTX}'。详见 #2 KICKOFF 单向墙铁律。"
        )


def revised_value_at(var_id: str, asof: str, *, context: str) -> Optional[Any]:
    """最新修订值（沿用现有 client.value_at）。事后评估专用。"""
    _wall(context)
    return client.value_at(var_id, asof)


def gap_at(var_id: str, asof: str, *, context: str) -> Optional[dict]:
    """gap = revised − vintage（事后研究材料）。任一缺失 → None（不兜底）。"""
    _wall(context)
    rev = client.value_at(var_id, asof)
    vin = vintage.vintage_value_at(var_id, asof)
    if rev is None or vin is None or rev.value is None:
        return None
    return {
        "var_id": var_id,
        "asof": asof,
        "revised": rev.value,
        "vintage": vin["value"],
        "gap": round(rev.value - vin["value"], 6),
        "revised_asof_obs": rev.asof,
        "vintage_asof_obs": vin["asof_obs"],
        "note": "gap 仅事后；含 ALFRED 覆盖处才有值，无则 None 不以 revised 兜底",
    }
