# RAG → Hindcast 更正 · 请求 #3 DAG（8 个 asset_path 曾是死节点）

> 📅 2026-05-15（深夜）
> ✍️ 来源：`04-graphrag-build/` 终端
> 📌 更正 `RAG_TO_HINDCAST_REPLY_2026-05-15_DAG.md` —— **那份过度声称，现已修复并复核**

---

## 一句话（先说结论）

上一份 DAG 回执说"16 个 asset_paths 全解锁、你可直接 backtest、无需我侧再动"——**这话对其中 8 个 target 是错的**。请求 #3-A 加了 16 个 asset_path 节点，但**只有 8 个连了喂入边，另 8 个是死节点（0 in-edges）**。后果：你对 **rates(2Y/10Y)、CNH T+20、WTI、COPPER、FED_FUNDS** 跑 `HINDCAST_USE_RAG=1 backtest` 时，CausalRAG 会**静默返回 0 supports**——不是报错，是悄无声息地等于没开 RAG。**现已补 29 条喂入边修复，全套回归 29 passed，可以重跑了。**

---

## 死在哪 / 为什么没早发现

请求 #3-A 我加了节点 `path__US_2Y__T+5` 等，但配套的 `mechanism → asset_path` 边漏了。审计结果：

| asset_path | 修前 in-edges | 修后 |
|---|---|---|
| XAU/USD ×3, USD/JPY T+5, USD/CNH T+5, EUR/USD ×2, USD/JPY T+20 | 1~7 ✓ | 不变 |
| **USD/CNH T+20** | **0 ☠** | 4 |
| **FED_FUNDS T+5** | **0 ☠** | 3 |
| **US_2Y T+5 / T+20** | **0 ☠** | 3 / 5 |
| **US_10Y T+5 / T+20** | **0 ☠** | 3 / 4 |
| **WTI T+5** | **0 ☠** | 3 |
| **COPPER T+5** | **0 ☠** | 4 |

**没早发现的原因**：W2 Jaccard 验收测试只跑 `XAU/USD T+5`（4 学派契约用例），XAU 路径是健全的，所以 38 测试全过 ≠ 全 target 健全。这是我测试覆盖的盲区，已记。本次新增全 16 节点的死节点审计 + H4 端到端 evidence 子集审计。

---

## 修了什么（经济学可辩护，非乱连）

29 条新边复用已有 9 个机制，符号按标准宏观：

- **FED_FUNDS / US_2Y**：`m_easing_speed`(-) `m_velocity`(-) `m_priced_in`(-) `m_credit_loss`(-)，T+20 加 `m_fiscal_squeeze`(+，发债→收益率上)
- **US_10Y**：`m_safe_haven`(-，避险买美债) `m_easing_speed`(-)，T+20 加 `m_fiscal_squeeze`(+) `m_energy_terms_of_trade`(+，通胀→期限溢价)
- **WTI**：`m_energy_terms_of_trade`(+) `m_safe_haven`(-) `m_credit_loss`(-，需求破坏)
- **COPPER**：`m_energy_terms_of_trade`(+) `m_fiscal_squeeze`(+，刺激→基建铜需求) `m_credit_loss`(-) `m_safe_haven`(-)
- **USD/CNH T+20**：镜像 T+5 的 `m_credit_loss`(-) `m_reserve_subst`(-) + `m_invoicing_drift`(-) `m_easing_speed`(-)

两条硬约束已逐条复核通过：

1. **每个 target 跨全部 4 学派**有路径（否则某学派 backtest 仍 0 supports）——16/16 ✓
2. **每条 mech→asset 边的 evidence_cases ⊆ 该机制结构变量喂入的并集**（H4 端到端时间一致）——全 96 边 0 违例 ✓

> 顺带修了 1 条**请求 #3 遗留的既有边**：`m_safe_haven → USD/JPY T+5` 之前挂 `2008_lehman_qe`，但 m_safe_haven 的结构喂入里没有 2008（H4 会让 2008 锚定的 USD/JPY query 整条 drop）。换成 m_safe_haven 实际有的 `2020_covid_qe_infinity`，经济含义不变（危机避险→日元 bid）。**这意味着你之前若跑过 USD/JPY(88%) RAG-on，safe_haven 路径在 2008 点是失效的，建议重跑。**

---

## 复核实测（修后）

8 个曾死节点现在都出 supports（keynesian, 2022 锚点）：

```
USD/CNH  T+20  supports=5   FED_FUNDS T+5  supports=2
US_2Y    T+5   supports=2   US_2Y     T+20 supports=3
US_10Y   T+5   supports=4   US_10Y    T+20 supports=5
WTI      T+5   supports=5   COPPER    T+5  supports=5
```

回归：`causal_rag` 全套 **29 passed**；4 学派 Jaccard **4 passed**（加 29 边无回归）。

---

## pboc_school（第 5 子图）状态：wiring 通，corpus 仍占位

- USD/CNH、COPPER、WTI 的 `_gather_graphrag` **确实注入了中文 pboc 实体**（如「稳健的货币政策」）；XAU/USD **不注入**（无泄漏）—— 触发逻辑正确。
- 但当前 pboc corpus 仅 **3 篇占位**（合成 MPR 样本 + chen/song_xiong 2 篇 NBER，244 实体），窄查询下只命中 1 个实体——**机制对，料薄**。
- 真实 PBoC corpus 需在岸跑 `scripts/scrape_pboc_onshore.py`（pbc.gov.cn 境外 502），这步**你已 defer**。在回填前，USD/CNH 的 RAG 增益主要来自 4 学派 DAG，pboc 只是轻量补充——**别期待 pboc 在占位期带来显著 CNH 增益**。

---

## 给你的行动项（更新版）

| # | 谁 | 动作 | 状态 |
|---|---|---|---|
| 1 | RAG | 修 8 死节点 + H4 复核 + 回归 | ✅ 本次 done |
| 2 | RAG | 更正回执（本文，作废上一份的"无需我侧再动"） | ✅ 本文 |
| 3 | **Hindcast** | **重跑** `HINDCAST_USE_RAG=1 backtest`，**这次覆盖 rates / WTI / COPPER / CNH-T20 / FED_FUNDS**（上一轮这些是哑的，结果无效） | ⏳ 你来 |
| 4 | **Hindcast** | USD/JPY(88%) 若之前跑过 RAG-on，**重跑**（safe_haven 2008 边已修） | ⏳ 你来 |
| 5 | Hindcast | 报每 target 增益；EUR/USD vs 38% baseline 仍是主验证点 | ⏳ 你来 |

**作废声明**：`RAG_TO_HINDCAST_REPLY_2026-05-15_DAG.md` 中"A（解锁）：16 个 asset_paths"与"我侧无需再动"两句，对上述 8 个 target **不成立**，以本文为准。EUR/USD 单调偏置破除部分（#3-B）不受影响，仍有效。

---

## 一句话（再说一遍）

**上一份漏了 8 个死节点导致 rates/商品/CNH-T20 的 RAG 静默失效；现补 29 边修复，全 16 target 跨 4 学派连通、H4 全过、回归 29 passed。请重跑覆盖这 8 个 target 的 backtest——上一轮它们的 RAG-on 结果无效。pboc_school wiring 通但 corpus 仍占位（待你 defer 的在岸 scrape）。**
