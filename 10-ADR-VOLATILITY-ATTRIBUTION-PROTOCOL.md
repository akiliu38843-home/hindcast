# ADR · 波动归因协议（Anti-Hallucination）

> 📅 决策日期：2026-05-14
> 🔖 状态：✅ Accepted
> 🧪 触发：用户对 v0.5 MVP 的方法论补完
> 📌 ADR 编号：ADR-002（继 09-ADR-PURE-VOTING-MVP 之后）
> 🔗 相关：[09 ADR](09-ADR-PURE-VOTING-MVP.md) 暴露"学派身份易被对手论点压垮"；本 ADR 进一步约束"学派不应被价格异动诱导编故事"

---

## 1. 背景

09 ADR 发现 LLM 在 RA-CR 辩论压力下学派身份会崩塌；本 ADR 处理一个**相关但不同**的失败模式：

> **当市场出现价格异动但缺乏对应事件时，LLM 倾向于"编一个合理的政治/经济解释"**——这是 v0.4 §13 风险段提到的"两边都有道理的废话"在 verdict 层的对应。

具体例子（来自 prototype 实测）：
- 2018 贸易战 T+5 — 4 学派输出全 "up"（信号收敛），但实际是 flat（关税 priced-in 短期）
- 1992 ERM T+5 — RAG-ON 后 4 学派从 "down"（实际命中）翻转到 "up"（被诱导一致看多）

这些都是 LLM"过度解读"价格波动并强行挂载经济叙事的体现。

**根本问题**：4 学派 Agent 不区分价格波动的三种性质——**它们对每个数字都用经济学叙事去解释**。

## 2. 波动三分类（基础定义）

### 🎯 Class A — 逻辑驱动（Exogenous Shock）
- **特征**：由明确外部事件诱发（央行决议 / 政策公告 / 经济数据 / 地缘事件）
- **时间窗**：事件发生时点 ± `T_attribution` 内（默认 T=3 个交易日）
- **建模**：4 学派经济学派叙事的**主战场**——学派分歧 + 历史先例 + 因果链推理在此层有效
- **典型例子**：1971 弃锚 / 2008 雷曼倒闭 / 2022 SWIFT 制裁

### ⚡ Class B — 技术性反馈（Endogenous Technical）
- **特征**：**无外部新闻**，由市场内生机制诱发——流动性空洞 / 程序化止损级联 / 跨市场保证金追缴 / VAR shock
- **形态**：无征兆的剧烈跳空（gap-up/gap-down）+ 快速反弹
- **建模**：**不适用经济学派叙事**——应使用技术面逻辑（支撑/阻力位、波动率聚集、回归均值）
- **典型例子**：2010 Flash Crash / 2020-03-09/12/16 黄金诡异下跌（避险资产因保证金追缴被强卖）

### 🌫️ Class C — 本底噪声（Stochastic Noise）
- **特征**：极小幅度（< 0.3% 日内）随机游走，无预测价值
- **建模**：**忽略**——任何学派在此层强行预测都是噪音

### 🔥 Class D — 结构性断裂（Structural Break）
- **特征**：大幅价格异动 + 无可归因事件——这是 Class A 失败 + Class B 极端形态
- **判定**：若 |价格变动| > `X% threshold`（默认 2%）且事件窗 T 内无匹配事件 → Structural Break
- **建模**：启动"模型暂时失效"防御——降 confidence 到最低 + 标注"等待事件确认"

## 3. 归因优先级协议（Attribution Protocol）

每次 verdict 必须按以下顺序回溯：

```
┌────────────────────────────────────────────────────────┐
│ Step 1 · 信号对齐（Signal Alignment）                   │
│ ─────────────────────────────────────────              │
│ 检索异动发生前 T 时间窗内的事件流（GPR/SDN/央行公告/    │
│ 大额数据发布）→                                          │
│   ✓ 有匹配事件 → Class A 逻辑驱动 → 启动学派叙事         │
│   ✗ 无匹配事件 → 进 Step 2                              │
└────────────────────────────────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────┐
│ Step 2 · 异常判定（Anomaly Detection）                  │
│ ─────────────────────────────────────────              │
│ 看波幅 σ                                                │
│   |Δ| < 0.3% → Class C 噪声 → 跳过                      │
│   0.3% ≤ |Δ| < X% → Class B 技术性 → 防御逻辑           │
│   |Δ| ≥ X% 且无事件 → Class D 结构性断裂 → 暂时失效     │
└────────────────────────────────────────────────────────┘
```

## 4. 反幻觉守则（Anti-Hallucination）

**禁止以下表达模式**：
- ❌ "市场或许正在提前消化某种未知的政治隐忧"
- ❌ "可能是某种未公开的央行预期影响"
- ❌ "某些尾部风险正在被定价"
- ❌ 在 Class B/C/D 下强行套用学派叙事

**必须以下表达模式**：
- ✅ "当前波动缺乏逻辑前因，初步判定为内生性技术调整，confidence ≤ 0.3"
- ✅ "波幅 1.2% 且事件窗 T=3 日内无匹配事件 → Class B 技术性反馈，建议看支撑/阻力位"
- ✅ "Class D Structural Break：模型暂停经济叙事，等待事件确认"

## 5. Verdict Schema 强制字段

每个学派的 verdict JSON 必须额外含：

```json
{
  "school": "...",
  "verdict": { ... },
  "top_signals": [...],
  "volatility_class": "exogenous_shock | endogenous_technical | stochastic_noise | structural_break",
  "attribution_note": "<1 句解释：事件窗内有/无对应事件，波幅分类依据>",
  "confidence": <0.0-1.0>
}
```

**Confidence 上限受 volatility_class 约束**：

| Class | Confidence 上限 |
|---|---|
| A 逻辑驱动 | 1.0 |
| B 技术性 | **0.3**（不应高于经济叙事可信度）|
| C 噪声 | **0.1** |
| D 结构性断裂 | **0.2** |

## 6. 评估闭环（APDR Decomposition）

W3/W5 hard gate 后，每次 backtest 失败要归类：

| 失败类型 | 含义 | 修复方向 |
|---|---|---|
| **Type-1 漏事件** | 实际有 Class A 事件但模型分类成 B/C/D | 扩 event_window / 补 GPR 数据源 |
| **Type-2 过度解读** | Class B/C/D 被错分到 A，并被强行套上学派叙事 | 调严 attribution_threshold / 加强反幻觉 prompt |
| **Type-3 学派失准** | Class A 正确分类但 4 学派方向都错 | 调学派 prompt / CausalRAG 重接 |

W3 hard gate 现在=（命中率 ≥ 60% 且 Type-2 比例 < 30%）。

## 7. 实施变更清单

### 7.1 立即（与本 ADR 同步）
- ✅ 10-ADR-VOLATILITY-ATTRIBUTION-PROTOCOL.md（本文档）
- ⏳ `hindcast/src/hindcast/schools.py`：4 学派 prompt 加 ATTRIBUTION_PROTOCOL 段 + 输出 schema 加 `volatility_class` + `attribution_note`
- ⏳ `hindcast/src/hindcast/agents.py`：Verdict 模型加 `volatility_class` + `attribution_note`
- ⏳ `hindcast/src/hindcast/event_mod.py`：SHOCK_MODE 同步协议
- ⏳ `hindcast/web/index.html`：verdict 卡片显示 volatility_class 标签 + attribution_note

### 7.2 短期（v0.5 后续）
- ⏳ `backtest.py`：W3 hard gate 加 Type-1/2/3 分类输出
- ⏳ 实时数据 feed：从 GPR / OFAC SDN / 央行 RSS 拉事件流，自动支持 Step 1 信号对齐
- ⏳ "噪音过滤器敏感度"参数化（school_rules.json 或独立 attribution_rules.json）

### 7.3 中期（v0.6+）
- ⏳ Class B 技术面 Agent — 不是经济学派，是技术分析师 persona（暂留 v0.6+）
- ⏳ Class D Structural Break 暂停机制 — 与"模型保护"配套

## 8. 反向回路：什么时候推翻本 ADR？

| 触发条件 | 重新评估 |
|---|---|
| 加 ATTRIBUTION_PROTOCOL 后 W3 命中率跌破 65% | 协议过严，让学派叙事失去发挥空间 |
| 大量 Class B/C 被误分到 Class A（Type-2 > 50%）| 反向 — 协议没生效，prompt 工程不足 |
| 用户反馈"AI 太保守，没观点" | UX 上需要平衡 — 给"高 confidence" 案例独立展示位 |

## 9. 与项目其他文档的关系

| 文档 | 关系 |
|---|---|
| 01-PRODUCT-DESIGN-v0.4.md §13 | "两边都有道理废话" — 本 ADR 是正面解决方案 |
| 06-V0.5-EVOLUTION-POINTS.md | 加 C 类 C11 "波动归因协议落地"（综合分 14/20）|
| 07-VALUE-EVAL.md | volatility_class 多 agent 价值评 ⭐⭐⭐⭐（学派分化 + 防幻觉） |
| 08-DECISION-SUMMARY-V0.5.md §10 | 一句话决策不变；本 ADR 是 Phase 1 修订项 |
| 09-ADR-PURE-VOTING-MVP.md | 09 是辩论层防崩塌；本 ADR 是 verdict 层防幻觉 |
| `hindcast/src/hindcast/schools.py` | 4 学派 prompt 必须加协议 |
| `hindcast/src/hindcast/agents.py` | Verdict 加新字段 |

## 10. 一句话结论

> **MVP 必须让 4 学派 Agent 区分价格波动的三种性质（逻辑驱动 / 技术性 / 噪声），并在缺乏事件证据时主动降低 confidence 而非强行编故事**——这是 v0.5 防幻觉硬约束。Confidence 受 volatility_class 上限制约（噪声 ≤ 0.1，技术性 ≤ 0.3），APDR 评估按"漏事件 / 过度解读 / 学派失准"三类归因。
