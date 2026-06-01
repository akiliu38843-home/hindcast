"""PROTOTYPE — W3 hard gate 验证 main entry（throwaway, 跑完即删）。

回答问题：
  "4 学派 Agent 读结构状态 → 常态预测，能否在 1971/1973/2008/2022
   历史时点方向命中 ≥ 60%？"

如果命中 ≥ 60% → 项目存续，W3 hard gate 实际可达
如果命中 <  60% → 必须回头调 prompt / 调结构变量定义 / 砍项目

跑法（一条命令）：
  export ANTHROPIC_API_KEY="sk-ant-..."
  python run.py

成本估算：
  - 4 时点 × 4 学派 × Sonnet 4.6 (~$0.005/call)
  - 总 16 calls ≈ $0.08（一杯咖啡都不到）

输出：
  - 每个 (时点, 学派) 的 verdict JSON
  - 学派内简单多数投票后的整合方向
  - vs ground truth 的命中率表格
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from debate import ask_school_round2
from ground_truth import GROUND_TRUTH, get_truth, score_direction
from schools import SCHOOLS
from structural_states import ALL_STATES, format_state_for_prompt

try:
    from openai import OpenAI
except ImportError:
    print("ERROR: openai SDK not installed. Run: pip install openai")
    sys.exit(1)

MODEL = os.getenv("MODEL", "gpt-5.4-mini")
MAX_TOKENS = 600                  # 砍掉冗余，控超时
MAX_RETRIES = 3
RETRY_BACKOFF_SEC = 5


# ─────────────────────────────────────────────────────────────
# 单次 Agent 调用
# ─────────────────────────────────────────────────────────────
def ask_school(client: OpenAI, school: str, state: dict) -> dict:
    """一次调用：给定学派 + 结构状态，返回 verdict dict。带 retry。"""
    system_prompt = SCHOOLS[school]
    user_prompt = format_state_for_prompt(state)

    last_err = None
    for attempt in range(MAX_RETRIES):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                timeout=120,           # 单次最长 2 min
            )
            raw = response.choices[0].message.content.strip()
            if raw.startswith("```"):
                raw = raw.strip("`").lstrip("json").strip()
            try:
                verdict = json.loads(raw)
                return verdict
            except json.JSONDecodeError as e:
                print(f"  [WARN] {school} attempt {attempt+1} JSON parse fail: {e}")
                print(f"         raw: {raw[:200]}")
                last_err = e
                # JSON fail 不重试（说明 model 输出格式有问题，重试结果可能一样）
                break
        except Exception as e:
            err_str = str(e)[:150]
            print(f"  [retry {attempt+1}/{MAX_RETRIES}] {school}: {err_str}")
            last_err = e
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_BACKOFF_SEC * (attempt + 1))

    return {
        "school": school,
        "verdict": {"T+5": {"dir": "flat", "range_pct": [0, 0]},
                    "T+20": {"dir": "flat", "range_pct": [0, 0]}},
        "_failed": True,
        "_error": str(last_err)[:200],
    }


# ─────────────────────────────────────────────────────────────
# 4 学派并行 + 多数投票
# ─────────────────────────────────────────────────────────────
def aggregate_direction(verdicts: list[dict], horizon: str) -> str:
    """简单多数投票决定整合方向。**剔除 _failed 的 verdict**，避免侥幸命中。"""
    dirs = [
        v["verdict"][horizon]["dir"]
        for v in verdicts
        if "verdict" in v and not v.get("_failed") and not v.get("_parse_error")
    ]
    if not dirs:
        return "NO_SIGNAL"  # 明确标记，避免被解释为"模型说 flat"
    from collections import Counter
    counter = Counter(dirs)
    return counter.most_common(1)[0][0]


def run_single_timepoint(client: OpenAI, state: dict, debate: bool = False) -> dict:
    """对一个历史时点跑 4 学派并行。debate=True 时再跑 1 轮 RA-CR。"""
    print(f"\n========== {state['label']} ({state['as_of']}) ==========")

    # ─────── Round 1: 并行常态判断 ───────
    print("--- Round 1 (parallel)")
    r1_verdicts = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {
            pool.submit(ask_school, client, school, state): school
            for school in SCHOOLS
        }
        for fut in as_completed(futures):
            school = futures[fut]
            try:
                verdict = fut.result()
                r1_verdicts.append(verdict)
                v5 = verdict["verdict"]["T+5"]
                v20 = verdict["verdict"]["T+20"]
                print(
                    f"  {school:<25} "
                    f"T+5: {v5['dir']:<5} {v5['range_pct']}  "
                    f"T+20: {v20['dir']:<5} {v20['range_pct']}"
                )
            except Exception as e:
                print(f"  {school}: FAILED — {e}")

    r1_aggregate = {
        "T+5": aggregate_direction(r1_verdicts, "T+5"),
        "T+20": aggregate_direction(r1_verdicts, "T+20"),
    }

    result = {
        "as_of": state["as_of"],
        "label": state["label"],
        "r1_verdicts": r1_verdicts,
        "r1_aggregate": r1_aggregate,
    }

    # ─────── Round 2: RA-CR 辩论（如启用）───────
    if debate:
        print(f"--- Round 2 (RA-CR debate)")
        r2_verdicts = []
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {
                pool.submit(
                    ask_school_round2, client, school, state, r1_verdicts, MODEL, MAX_TOKENS
                ): school
                for school in SCHOOLS
            }
            for fut in as_completed(futures):
                school = futures[fut]
                try:
                    verdict = fut.result()
                    r2_verdicts.append(verdict)
                    v5 = verdict["verdict"]["T+5"]
                    v20 = verdict["verdict"]["T+20"]
                    change = verdict.get("round2_change", "?")
                    print(
                        f"  {school:<25} "
                        f"T+5: {v5['dir']:<5} {v5['range_pct']}  "
                        f"T+20: {v20['dir']:<5} {v20['range_pct']}  "
                        f"[{change}]"
                    )
                except Exception as e:
                    print(f"  {school}: FAILED — {e}")
        r2_aggregate = {
            "T+5": aggregate_direction(r2_verdicts, "T+5"),
            "T+20": aggregate_direction(r2_verdicts, "T+20"),
        }
        result["r2_verdicts"] = r2_verdicts
        result["r2_aggregate"] = r2_aggregate
        result["aggregate"] = r2_aggregate    # 后续命中率统计用 r2
    else:
        result["aggregate"] = r1_aggregate

    return result


# ─────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--debate", action="store_true",
                        help="启用 RA-CR 1 轮辩论模式")
    parser.add_argument("--only", default=None,
                        help="只跑指定时点（substring 匹配 label，如 '2008'）")
    args = parser.parse_args()

    if not os.getenv("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY not set. Run:")
        print('  export OPENAI_API_KEY="sk-..."')
        sys.exit(1)

    states = ALL_STATES
    if args.only:
        states = [s for s in states if args.only.lower() in s["label"].lower()]
        if not states:
            print(f"ERROR: no state matches --only={args.only}")
            sys.exit(1)

    print(f"模式: {'RA-CR debate (R1 + R2)' if args.debate else 'R1 only (vote)'}")
    print(f"时点: {[s['label'] for s in states]}")

    client = OpenAI()
    results = []
    for state in states:
        result = run_single_timepoint(client, state, debate=args.debate)
        results.append(result)

    # ─────── Round 1 vs Round 2 对比（仅 debate 模式）───────
    if args.debate:
        print("\n\n========== R1 (vote) vs R2 (RA-CR debate) 对比 ==========")
        print(f"{'时点':<30} {'R1 T+5':<10} {'R2 T+5':<10}   {'R1 T+20':<10} {'R2 T+20':<10}")
        print("-" * 90)
        for r in results:
            r1 = r["r1_aggregate"]
            r2 = r["r2_aggregate"]
            t5_changed = "→" if r1["T+5"] != r2["T+5"] else " "
            t20_changed = "→" if r1["T+20"] != r2["T+20"] else " "
            print(f"{r['label']:<30} {r1['T+5']:<10} {t5_changed} {r2['T+5']:<8}   "
                  f"{r1['T+20']:<10} {t20_changed} {r2['T+20']:<8}")

    # ─────── 命中率统计 ───────
    print("\n\n========== W3 HARD GATE 命中率统计 ==========")
    print(f"{'时点':<30} {'T+5 pred':<10} {'T+5 actual':<12} {'hit':<5} "
          f"{'T+20 pred':<11} {'T+20 actual':<13} {'hit'}")
    print("-" * 100)

    hits_t5, hits_t20, valid_t5, valid_t20 = 0, 0, 0, 0
    for r in results:
        gt = GROUND_TRUTH[r["as_of"]]
        pred_t5 = r["aggregate"]["T+5"]
        actual_t5 = gt["T+5"]["dir"]
        # NO_SIGNAL 不计入分母，避免侥幸"被对"或"被错"
        t5_valid = pred_t5 != "NO_SIGNAL"
        hit_t5 = t5_valid and score_direction(pred_t5, actual_t5)

        pred_t20 = r["aggregate"]["T+20"]
        actual_t20 = gt["T+20"]["dir"]
        t20_valid = pred_t20 != "NO_SIGNAL"
        hit_t20 = t20_valid and score_direction(pred_t20, actual_t20)

        if t5_valid:
            valid_t5 += 1
            hits_t5 += hit_t5
        if t20_valid:
            valid_t20 += 1
            hits_t20 += hit_t20

        t5_mark = "✅" if hit_t5 else ("⚪" if not t5_valid else "❌")
        t20_mark = "✅" if hit_t20 else ("⚪" if not t20_valid else "❌")
        print(f"{r['label']:<30} "
              f"{pred_t5:<10} {actual_t5:<12} {t5_mark:<5} "
              f"{pred_t20:<11} {actual_t20:<13} {t20_mark}")

    print("-" * 100)
    if valid_t5:
        print(f"T+5  命中率: {hits_t5}/{valid_t5} = {hits_t5/valid_t5*100:.0f}%  (有效样本)")
    else:
        print(f"T+5  命中率: 0 有效样本（全 NO_SIGNAL）")
    if valid_t20:
        print(f"T+20 命中率: {hits_t20}/{valid_t20} = {hits_t20/valid_t20*100:.0f}%  (有效样本)")
    else:
        print(f"T+20 命中率: 0 有效样本（全 NO_SIGNAL）")
    valid_total = valid_t5 + valid_t20
    combined = ((hits_t5 + hits_t20) / valid_total * 100) if valid_total else 0
    print(f"合计  命中率: {hits_t5+hits_t20}/{valid_total} = {combined:.0f}%  (剔除 NO_SIGNAL)")
    print()
    print(f"W3 hard gate 标准: ≥ 60%")
    print(f"结果: {'✅ PASS（项目存续）' if combined >= 60 else '❌ FAIL（必须回头调 prompt / 调结构变量定义）'}")

    # 保存原始 verdict 到 JSON（便于复盘）
    out_path = "results.json"
    with open(out_path, "w") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n原始 verdict 已保存到 {out_path}")


if __name__ == "__main__":
    main()
