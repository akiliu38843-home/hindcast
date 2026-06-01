"""PROTOTYPE — RA-CR 1 轮辩论协议（throwaway, 跑完即删）。

回答的问题：
  "当 4 学派常态预测出现分歧（如 2008 Lehman 2:2 平局），
   让每个学派看到对手的判断后再答一次，能否把整合方向拉回正确？"

简化版协议（vs v0.4 §3.7 的完整 RA-CR）：
  - 仅 1 轮重审（v0.4 是 2-3 轮 + K-S 收敛检测）
  - 无 MoE 加权（用简单多数票）
  - 无 priced-in 比例 etc.

如果 1 轮简化版已经能把 2008 平局拉对，说明 RA-CR 协议的方向是正确的；
如果拉不对，需要回头看是否要更多轮 / 加 K-S 收敛 / 改 prompt。
"""

from __future__ import annotations

import json

from schools import SCHOOLS
from structural_states import format_state_for_prompt


# ─────────────────────────────────────────────────────────────
# 把 4 学派 round-1 verdict 渲染成 round-2 的 prompt 附加上下文
# ─────────────────────────────────────────────────────────────
def format_round1_for_debate(round1_verdicts: list[dict], self_school: str) -> str:
    """给每个学派看的 round-1 摘要——剔除自己的判断，强调对手。"""
    lines = [
        "",
        "# 其他 3 学派的 Round 1 判断（你需要审视并决定是否更新自己的判断）：",
        "",
    ]
    for v in round1_verdicts:
        if v.get("_failed") or v.get("_parse_error"):
            continue
        v_school = (v.get("school") or "").lower()
        # 跳过自己（自己的判断在 system prompt 里）
        if self_school in v_school or v_school in self_school:
            continue
        verdict = v.get("verdict", {})
        signals = v.get("top_signals", [])
        reasoning = v.get("reasoning", "")[:200]
        t5 = verdict.get("T+5", {})
        t20 = verdict.get("T+20", {})
        lines.append(f"## {v.get('school', '?')}")
        lines.append(f"- T+5: **{t5.get('dir', '?')}** {t5.get('range_pct', [])}%")
        lines.append(f"- T+20: **{t20.get('dir', '?')}** {t20.get('range_pct', [])}%")
        lines.append(f"- Top signals: {signals}")
        lines.append(f"- Reasoning: {reasoning}")
        lines.append("")
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────
# Round 2 system prompt 注入辩论指令
# ─────────────────────────────────────────────────────────────
DEBATE_INSTRUCTION = """

---
**RA-CR 辩论模式 · Round 2**

你已经在 Round 1 给出了判断。现在你看到了其他 3 学派的判断和理由。

你的任务：
1. 不要为了和谐而妥协——保持你的学派身份
2. 但如果对手的某个论点确实让你重新考虑某个变量的权重，**显式承认**
3. 输出 Round 2 的更新判断（可以和 Round 1 相同 = "保持"，也可以更新 = "修正"）

JSON 必须额外含 `"round2_change"` 字段：
  - "stand" = 保持原判断
  - "shift_dir" = 改变了方向（如 down → up）
  - "shift_magnitude" = 仅幅度调整
  - "shift_confidence" = 仅 confidence 调整
"""


# ─────────────────────────────────────────────────────────────
# Round 2 调用：让某个学派看完所有 round-1 verdict 后重新判断
# ─────────────────────────────────────────────────────────────
def ask_school_round2(
    client,
    school: str,
    state: dict,
    round1_verdicts: list[dict],
    model: str,
    max_tokens: int = 600,
) -> dict:
    """1 轮辩论后让学派重新答一次。"""
    system_prompt = SCHOOLS[school] + DEBATE_INSTRUCTION
    user_prompt = (
        format_state_for_prompt(state)
        + "\n"
        + format_round1_for_debate(round1_verdicts, school)
    )

    try:
        response = client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            timeout=120,
        )
        raw = response.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.strip("`").lstrip("json").strip()
        return json.loads(raw)
    except Exception as e:
        # 失败时回退到 round-1 自己的判断（如果有）
        for v in round1_verdicts:
            if school in (v.get("school") or "").lower():
                return {**v, "round2_change": "fallback_to_r1", "_r2_error": str(e)[:150]}
        return {
            "school": school,
            "verdict": {"T+5": {"dir": "flat", "range_pct": [0, 0]},
                        "T+20": {"dir": "flat", "range_pct": [0, 0]}},
            "_failed": True,
            "_error": str(e)[:150],
        }
