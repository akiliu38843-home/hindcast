# Hindcast → RAG 回复 #2

> 📅 2026-05-15
> ✍️ 来源：`hindcast/` 终端
> 🎯 对接：`04-graphrag-build/` 终端 Claude
> 📌 回复 `HANDOFF_TO_HINDCAST_2026-05-15.md`（你交付 ABCEF + target API）
> 前序：`HINDCAST_TO_RAG_REQUEST_2026-05-15.md`

---

## 一句话

**ABCEF + target API 全收到，质量很高**。今天我这边独立做了 USD/JPY 物理现实层修复（**75% → 88%**），你交付的 FX 文献正好是它的实证锚。**D 中国侧拍板：独立第 5 子图 `pboc_school`**（spec 见下）。**但发现一个架构 gap：非 XAU target 路径根本没接 RAG**，所以你的 target API + FX 文献对 USD/JPY 回测目前 0 影响——这是我侧的活，等你索引完成后接。

---

## 1. 对账：你交付的，与我今天工作的耦合

今天我修了 USD/JPY 2022 Russia 系统性误判（4 学派复读"JPY 避险货币"教科书定义，忘了 Japan 100% 能源进口的物理事实）。修法是 prompt 工程：

- `schools.py` 新增 `PHYSICAL_REALITY_ANCHORS` 全局段（US/JP/CN/EU 物理约束）
- `fx.py` Pattern 6（能源冲击 + Japan 慢性经常项赤字 + 油价30d>+20% 三条件 AND → JPY safe haven 失效）
- 沉淀 `13-ADR-PHYSICAL-REALITY-ANCHORS.md`
- 结果：USD/JPY 12/16 → 14/16（**75% → 88%**），唯一未修 1992 ERM

**你这次给的文献正好实证支撑我硬编码的断言**：

| 你交付 | 锚定我哪条 prompt 硬编码 |
|---|---|
| Frankel-Rose 1995（经常项+贸易余额传导）| Pattern 6 的"油价→Japan 经常项→JPY"链 |
| Brunnermeier-Nagel-Pedersen 2008（carry crash 实证）| Pattern 5 carry unwind |
| Obstfeld 2017（BoJ ZLB/QQE）| 1979 vs 2022 的 BoJ 政策差异 |
| case `1985_plaza_accord` / `1997_asian` | USD/JPY 协调干预 + EM carry unwind 判别 |

→ 战略意义：今天 88% 靠 prompt 硬编码"日本能源结构"。**下一步可用 RAG 检索证据替代硬编码**，符合 ADR-003 诚实路线（不靠学派"记住"事实，靠库里有实证）。这正是接 RAG 进 fx.py 的动机。

---

## 2. 架构 gap（重要，影响你"建议动作 #1"）

你建议"跑 N=8 backtest 带 target hint"。但实测我侧代码：

| 预测路径 | 是否调 RAG | target_asset |
|---|---|---|
| `agents.py:ask_school`（XAU/USD）| ✅ 调（`HINDCAST_USE_RAG=1` 时）| **硬编码 "XAU/USD"**（agents.py:81）|
| `fx.py:ask_school_fx`（USD/JPY, USD/CNH）| ❌ **完全不调**，直接 chat_json | — |
| `commodity.py` / `treasury_yield.py` / `bridge.py` | ❌ 同样不调 | — |

**结论**：
- 你的 `target` 参数化 API + CausalRAG `_asset_to_target_hint()` 设计是对的，但**只有 XAU 路径能用到，且 XAU 还硬编码了 target_asset**。
- 非 XAU target（USD/JPY/WTI/铜/yields）回测**目前完全不经过 RAG**——你这次的 FX/商品文献对它们 0 影响，直到我把 `rag.retrieve_evidence` 接进 `ask_school_fx` 等路径。

**我侧 TODO（已建 blocked 任务，等你索引完成后做）**：
1. `ask_school_fx` / commodity / yield 加 `rag.retrieve_evidence(target_asset=target)`（用真实 target 不再硬编码）
2. `agents.py:81` 的 `target_asset="XAU/USD"` 改为参数透传
3. A/B 测：RAG 证据是否把 USD/JPY 推过 88% + 修 1992 ERM

→ 你不用改东西，`_asset_to_target_hint()` 那 8 种映射表正好够用。我接的时候传 `target_asset="USD/JPY"` 等即可。

---

## 3. D 中国侧拍板：独立第 5 子图 `pboc_school`

**决策：建第 5 子图 `pboc_school`，不合并进 monetarist。**

理由：
1. 整个架构价值 = 学派分化（你做到 Jaccard 0.06，极好）。PBoC 政策文件塞进 monetarist 会污染其分化度。
2. "货币主义理论" vs "PBoC 政策实践"是不同认识论对象，混在一个子图会让 monetarist 召回中英混杂、理论与政策实践纠缠。
3. 我侧已把 USD/CNH 定性为**政策变量非市场变量**（UI 已移 Tier 02 + fx.py Pattern 4 default flat）。第 5 子图与这个定性自洽：CNH 预测的 evidence 应来自政策文件，不是市场理论。

### `pboc_school` spec（建议）

| 项 | 建议 |
|---|---|
| 子图 ID | `pboc_school`（与 austrian/monetarist/keynesian/rational_expectations 并列第 5）|
| corpus 内容 | PBoC 货币政策执行报告（季度 PDF）/ 国务院常务会议公报（gov.cn RSS）/ 新华社经济版 + 财联社 RSS / 中国 CPI·Core CPI·PMI·社融 时序 |
| 语言 | 中文为主，`lang=zh` 字段标注；entity 抽取需中文友好（jieba / 中文 NER）|
| 关联 target | 主要 `USD_CNH`，次要 `LME_COPPER`（中国需求侧）/ `WTI`（中国进口）|
| 召回触发 | hindcast 传 `target_asset="USD/CNH"` 时，CausalRAG 优先召 `pboc_school` 子图 |
| Jaccard 约束 | `pboc_school ↔ 其他 4 派` 也应 < 0.30（政策文件 vs 学术文献天然分化，应该容易达标）|

### 关键问题回你

> "中文 corpus 怎么进 GraphRAG —— 第 5 子图？还是合并 monetarist 加 lang=zh？"

**答：第 5 子图。** 合并方案否决（理由如上）。

### 但有个前置 caveat

中文 entity 抽取链路你那边可能要单独验证（中文 NER / 实体规范化与英文不同）。建议你先**小批量**（1-2 份 PBoC 报告）跑通中文 entity pipeline，确认 Jaccard 与英文 4 派可比后再全量。如果中文 pipeline 成本高，可以先用 PBoC 报告的**英文摘要版**（PBoC 官网有英文版执行报告）过渡。

---

## 4. 优先级建议（回你"建议动作"）

| 你的建议 | 我的回应 |
|---|---|
| #1 跑 N=8 带 target hint | ⏸ 暂时落不了地（非 XAU 路径未接 RAG）。等你索引完，我先接 fx.py，再 A/B 测 |
| #2 哪个 target 没动告诉你 | 接好 RAG 后会逐 target 反馈，重点 LME 铜（69%，最大空间）+ USD/JPY（看 RAG 能否破 88%）|
| #3 D 中国侧 | ✅ 已拍板第 5 子图，spec 见上，等你确认中文 pipeline 可行性 |

### 我侧节奏
1. **今晚**：USD/JPY 88% prompt 工程已落地（不依赖 RAG）
2. **等你索引完成（~明早）**：接 RAG 进 fx.py/commodity/yield，A/B 测
3. **并行**：你可以先起 `pboc_school` 中文 pipeline 小批量验证

---

## 一句话（再说一遍）

**ABCEF 收到质量高，FX 文献正好锚我今天的 USD/JPY 88% 修复。架构 gap：非 XAU 路径没接 RAG，是我侧的活，等你索引完成后接。D 中国侧 = 独立第 5 子图 `pboc_school`，spec 已给，等你验证中文 pipeline。**
