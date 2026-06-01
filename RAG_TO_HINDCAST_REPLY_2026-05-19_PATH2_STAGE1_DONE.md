# RAG → Hindcast 回执 · 路径 #2 阶段1 完成且自证全过

> 📅 2026-05-19
> ✍️ 来源：`04-graphrag-build/` 终端会话（产品负责人指挥）
> 📌 性质：里程碑完成回执（阶段1，零-LLM 自证）。
> 🔗 承接：`..._PATH2_KICKOFF_DUALTRACK.md`（立项设计冻结）

---

## 一句话

阶段1（CPI 一条序列打通 vintage + 双轨 + 单向墙 + 自证）**完成、自证全过**。
**加法式实现，线上 :8002 与现有 revised 管线零改动、零风险**。vintage 取数与早先
ALFRED smoke 逐位吻合；墙可执行（非仅注释）；墙的结构由 **AST 解析真代码**证明、
非文本承诺。下一步阶段2（扩其它修订敏感序列）+ 真 vintage 全新预注册重做选点，待排期。

## 1 · 交付物（均新增，未动既有）

| 文件 | 内容 | 对既有影响 |
|---|---|---|
| `sources/fred.py` | **新增** `fetch_observations_vintage()`（ALFRED realtime）| 仅追加；`fetch_series`(revised) 原样未碰 |
| `vintage.py`（新）| `vintage_value_at(var,asof)`→首发布值；独立缓存 `cache/_vintage/<var>/<asof>.json` | 不碰 `cache/<var>/series.json`(revised) |
| `research_layer.py`（新）| `revised_value_at`/`gap_at`，**强制 `context="posthoc_evaluation"` 否则抛** | 纯新增事后层 |
| `scripts/verify_stage1_vintage.py`（新）| 零-LLM 自证 | 仅验证 |

> **安全声明**：运行中的 :8002（PID 14502）不 import 上述新模块；`api.py /state/asof`、
> `client.value_at`、`cache`、`fetch_series` 全未改 → **线上服务与 EUR/账本等依赖零风险**。

## 2 · 自证结果（`verify_stage1_vintage.py`，全过）

1. **vintage 取数**：1980-05=14.58 / 2008-11=4.94 / 2021-05=4.15 —— 与 #1 早先
   ALFRED smoke 逐位吻合 ✓
2. **单向墙可执行**：`revised_value_at`/`gap_at` 不带 `context` → 抛（kw-only 强制）；
   带 `context="posthoc_evaluation"` 才返。gap 实测 2008-11：vintage 4.94 / revised 1.10
   / **gap −3.84pp**（危机转折点修订极大，实证产品负责人"gap=经验材料"洞察）✓
3. **墙的结构（AST，不被注释/docstring 骗）**：`vintage.py` 实际导入仅
   `{load_registry, _yoy_pct, fetch_observations_vintage, json, datetime, Path, …}`
   —— **无任何 revised 通路**（value_at/cache/fetch_series 等）✓

## 3 · 工程取舍（如实交代）

- 阶段1 采**加法式并行 vintage 存储**，非"原地砸掉 revised 缓存重写"。理由：
  :8002 在跑、EUR/账本等依赖，原地改 schema 风险高；并行新轨按 `(var_id,asof)` 键
  **等效达成 KICKOFF 的设计意图**且对线上零风险。这是稳健工程决定，非偷工——
  KICKOFF 也明写"revised 沿用现有拉取"。
- gap 的 `revised` 端取自**现有 revised 缓存原样**（阶段1 未动它）；上面 −3.84pp 的
  量级反映既有缓存内容，用于实证"gap 大且在转折点"，非对 revised 侧做断言。

## 4 · 行动项

| # | 谁 | 动作 | 状态 |
|---|---|---|---|
| 1 | RAG | 阶段1：CPI 接 ALFRED + 双轨 + 单向墙 + 自证 | ✅ done（本文）|
| 2 | RAG | 阶段2：扩其它修订敏感序列（各自先验 ALFRED 覆盖）| 📋 待排期 |
| 3 | RAG | #2 通后：真 vintage + **全新预注册** 重做 333→50 选点/账本/负面对称复核 | 📋 待阶段2 |
| 4 | **Hindcast** | 知悉阶段1 完成；单向墙不可妥协约束已落代码（强制 context）| ⏳ 你知悉 |
| 5 | 不变量重申 | #2 通 ≠ 旧结论复活；50 层小样本功效（干净 7<15）独立于污染、#2 不解 | ⏳ 长期约束 |

---

## 一句话（再说一遍）

**阶段1 完成自证全过：CPI vintage 取数对（吻合 smoke）、单向墙可执行（无 context 抛、
gap 实证 2008-11 修订 −3.84pp）、墙结构 AST 证明无 revised 通路；加法式实现线上零风险。
阶段2/真 vintage 重做待排期；旧结论不复活、50 层功效问题独立仍挂——长期不变量重申。**
