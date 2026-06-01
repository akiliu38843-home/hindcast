"""PROTOTYPE — 4 个历史时点的 14 结构状态变量快照（throwaway, 跑完即删）。

每个 snapshot 是事件爆发"前一日"的结构状态——这是 4 学派 Agent
在常态模式下读到的输入。变量定义见 01-PRODUCT-DESIGN-v0.4.md §3.2.1。

数值来源（手工整理 + LLM 辅助估算）：
  - IMF COFER (USD reserve share)
  - FRED (Fed balance, CA deficit, fiscal deficit, public debt)
  - WGC (central bank gold purchases, central bank gold ratio)
  - Caldara-Iacoviello GPR Index
  - Correlates of War CINC
  - BIS Triennial Survey (USD trade invoicing)
  - 各国央行公开数据 (bilateral local-currency settlement)

注意：数值是 best-effort approximations for prototype；W2 正式工作要替换为
verified historical data from primary sources.
"""

from __future__ import annotations

# 14 变量定义（01 §3.2.1）
VARIABLES = {
    "A1": "美元国际储备占比",
    "A2": "美联储资产/GDP",
    "A3": "美国经常项目逆差/GDP",
    "A4": "全球央行年购金量(吨)",
    "B1": "美联储 CBI 指数 (0-10)",
    "B2": "美国财政赤字/GDP (滚动3年)",
    "B3": "美国公共债务/GDP",
    "C1": "中美 CINC 比 (中/美)",
    "C2": "GPR 12 月滚动均值 (vs 2010s mean=1.0)",
    "C3": "武器化金融工具月均使用次数",
    "D1": "美元在贸易计价中的占比",
    "D2": "双边本币结算占比(主要去美元化国家平均)",
    "D3": "SWIFT 在跨境支付占比",
    "E1": "黄金-Bitcoin 60日相关性",
    "E2": "全球央行黄金储备/总外储占比(主要新兴市场平均)",
}


# ─────────────────────────────────────────────────────────────
# 1971-08-12: 尼克松冲击前一日
# ─────────────────────────────────────────────────────────────
STATE_1971_PRE_NIXON = {
    "as_of": "1971-08-12",
    "label": "1971 Nixon Shock (pre)",
    "variables": {
        "A1": 0.71,        # USD 储备峰值
        "A2": 0.06,        # Fed 资产 / GDP 极低（黄金锚定时代）
        "A3": -0.001,      # 经常项接近平衡
        "A4": -200,        # 央行净卖出黄金（CBGA 前时代）
        "B1": 7.5,         # Volcker 前 Burns 时期，已显著政治化
        "B2": 0.02,        # 越战赤字尚未失控
        "B3": 0.38,        # 二战债务已偿还大半
        "C1": 0.18,        # 中国 GDP 微不足道
        "C2": 1.6,         # 冷战 + 越战 GPR 高位
        "C3": 0,           # 武器化金融时代未开启
        "D1": 0.82,        # USD 主导贸易
        "D2": 0.00,        # 双边本币结算未出现
        "D3": 1.00,        # SWIFT 尚未诞生(1973)，但美元清算 100%
        "E1": 0.00,        # Bitcoin 未诞生
        "E2": 0.42,        # 主要国家 1944-71 高黄金占比
    },
}


# ─────────────────────────────────────────────────────────────
# 1973-10-05: 第一次石油危机前一日
# ─────────────────────────────────────────────────────────────
STATE_1973_PRE_OIL = {
    "as_of": "1973-10-05",
    "label": "1973 Oil Embargo (pre)",
    "variables": {
        "A1": 0.78,        # 弃锚后 USD 起初地位反而上升
        "A2": 0.07,
        "A3": 0.001,
        "A4": -150,
        "B1": 7.0,         # Burns 滞胀前夜
        "B2": 0.01,
        "B3": 0.34,
        "C1": 0.20,
        "C2": 1.4,         # 越战末期 + 中东紧张
        "C3": 0,
        "D1": 0.78,
        "D2": 0.00,
        "D3": 0.95,
        "E1": 0.00,
        "E2": 0.40,
    },
}


# ─────────────────────────────────────────────────────────────
# 2008-09-14: 雷曼倒闭前一日
# ─────────────────────────────────────────────────────────────
STATE_2008_PRE_LEHMAN = {
    "as_of": "2008-09-14",
    "label": "2008 Lehman (pre)",
    "variables": {
        "A1": 0.64,        # 2008 USD 储备占比
        "A2": 0.06,        # QE 前 Fed 资产负债表
        "A3": -0.045,      # 经常项逆差峰值附近
        "A4": -250,        # 央行已开始净买入（2009 转点）
        "B1": 8.0,         # Bernanke 独立性较高
        "B2": 0.03,
        "B3": 0.64,
        "C1": 0.58,        # 中国 GDP 已逼近 1/3 美国
        "C2": 1.1,         # 伊战末期，无重大新冲击
        "C3": 0.2,         # 武器化萌芽（伊朗制裁初期）
        "D1": 0.65,
        "D2": 0.02,
        "D3": 0.98,
        "E1": 0.00,        # Bitcoin 未诞生（2009 出）
        "E2": 0.25,        # 新兴市场央行黄金占比偏低
    },
}


# ─────────────────────────────────────────────────────────────
# 2022-02-23: 俄乌战争 + 储备冻结前一日
# ─────────────────────────────────────────────────────────────
STATE_2022_PRE_UKRAINE = {
    "as_of": "2022-02-23",
    "label": "2022 Russia Sanctions (pre)",
    "variables": {
        "A1": 0.59,        # 已从 71% 跌到 59%
        "A2": 0.37,        # QE 无限后峰值
        "A3": -0.035,
        "A4": 650,         # 央行加速购金（疫情后）
        "B1": 7.0,         # Powell 受 Trump-1 影响
        "B2": 0.085,       # 疫情后赤字高企
        "B3": 1.20,        # 突破战时峰值
        "C1": 1.20,        # 中国已超越美国
        "C2": 2.0,         # 持续高位（贸易战 + 疫情 + 中东）
        "C3": 1.5,         # 武器化频次显著
        "D1": 0.58,
        "D2": 0.25,        # 中俄 ~70%, 中沙启动中
        "D3": 0.99,
        "E1": 0.30,        # BTC 已被纳入"数字黄金"叙事
        "E2": 0.32,
    },
}


ALL_STATES = [
    STATE_1971_PRE_NIXON,
    STATE_1973_PRE_OIL,
    STATE_2008_PRE_LEHMAN,
    STATE_2022_PRE_UKRAINE,
]


def format_state_for_prompt(state: dict) -> str:
    """把一个 state dict 渲染成喂给 Agent 的 markdown table。"""
    lines = [
        f"# 结构状态快照 — {state['label']} (as of {state['as_of']})",
        "",
        "| ID | 变量 | 当前值 |",
        "|---|---|---|",
    ]
    for var_id, name in VARIABLES.items():
        value = state["variables"].get(var_id, "N/A")
        lines.append(f"| {var_id} | {name} | {value} |")
    return "\n".join(lines)


if __name__ == "__main__":
    for s in ALL_STATES:
        print(format_state_for_prompt(s))
        print()
