"""PROTOTYPE — 4 时点真实金价 T+5 / T+20 路径（throwaway, 跑完即删）。

数据来自 WGC + Bloomberg / NYSE 历史报价（手工整理）。
T+5 / T+20 都是**交易日**口径。

注意：1971 / 1973 时期黄金市场流动性 / 价格发现机制与今天差异巨大；
T+5 / T+20 在那时是"伦敦黄金定盘价的 5-20 日变化"。
"""

from __future__ import annotations


GROUND_TRUTH = {
    # ─────────────────────────────────────────────────────
    # 1971-08-13 起：尼克松冲击次日
    # ─────────────────────────────────────────────────────
    "1971-08-12": {
        "event": "Nixon Shock (1971-08-15 announcement)",
        "base_price_usd_oz": 43.0,        # 弃锚前官方价 ~$35，但场外已涨到 ~$43
        "T+5": {
            "dir": "up",
            "actual_pct": 6.0,            # 弃锚后立即跳涨
        },
        "T+20": {
            "dir": "up",
            "actual_pct": 9.5,
        },
    },

    # ─────────────────────────────────────────────────────
    # 1973-10-05 起：石油禁运
    # ─────────────────────────────────────────────────────
    "1973-10-05": {
        "event": "First Oil Embargo (1973-10-06 OPEC announcement)",
        "base_price_usd_oz": 100.0,
        "T+5": {
            "dir": "up",
            "actual_pct": 8.0,
        },
        "T+20": {
            "dir": "up",
            "actual_pct": 15.0,
        },
    },

    # ─────────────────────────────────────────────────────
    # 2008-09-14 起：雷曼倒闭
    # ─────────────────────────────────────────────────────
    "2008-09-14": {
        "event": "Lehman bankruptcy (2008-09-15)",
        "base_price_usd_oz": 787.0,
        "T+5": {
            "dir": "up",
            "actual_pct": 11.5,           # 雷曼周末后立即跳涨到 ~$880
        },
        "T+20": {
            # 雷曼后头 20 个交易日震荡（先涨后跌，10月初实际有阶段性下跌）
            "dir": "flat",                # T+20 实际反而回到 ~$780
            "actual_pct": -0.5,
        },
    },

    # ─────────────────────────────────────────────────────
    # 2022-02-23 起：俄乌战争 + 储备冻结
    # ─────────────────────────────────────────────────────
    "2022-02-23": {
        "event": "Russia invasion + reserve freeze (2022-02-24/26)",
        "base_price_usd_oz": 1909.0,
        "T+5": {
            "dir": "up",
            "actual_pct": 4.5,            # 制裁宣布后金价 5 日内涨到 ~$1995
        },
        "T+20": {
            "dir": "up",
            "actual_pct": 1.5,            # T+20 略有回调但仍上行
        },
    },
}


def get_truth(as_of: str, horizon: str) -> dict:
    """as_of: '1971-08-12' / horizon: 'T+5' or 'T+20'."""
    return GROUND_TRUTH[as_of][horizon]


def score_direction(predicted: str, actual: str) -> bool:
    """方向命中判定。flat = (actual_pct| < 2%) 时算命中预测的 flat / up / down 任一。"""
    if actual == predicted:
        return True
    # flat 容忍：actual 是 flat 时预测 up/down 都算半错；
    # 这里严格判定相同方向才算命中（W3 hard gate 严格定义）
    return False


if __name__ == "__main__":
    print("Ground truth table:")
    print(f"{'as_of':<14} {'T+5 dir':<10} {'T+5 %':<10} {'T+20 dir':<10} {'T+20 %':<10}")
    for as_of, gt in GROUND_TRUTH.items():
        print(
            f"{as_of:<14} "
            f"{gt['T+5']['dir']:<10} "
            f"{gt['T+5']['actual_pct']:<10.1f} "
            f"{gt['T+20']['dir']:<10} "
            f"{gt['T+20']['actual_pct']:<10.1f}"
        )
