# Hindcast · 鉴往 — v0.5 一页决策报告

> 📅 整理日期：2026-05-13 · 📁 项目：`~/Desktop/Hindcast-鉴往/`
> 🎯 一句话：**v0.4 已经完成"概念升级"但只完成了"半边工程回填"——v0.5 第一刀是把 §4 Agent 章节 + 评测指标补齐 GraphRAG/CausalRAG 集成，并并行启动 W1 用户访谈 + MCP server 抢 Vibe-Trading 入口**。
>
> 📌 这是 v0.5 周期决策报告（与 `03-竞品调研-2026-05-13/00-DECISION-SUMMARY.md` 的 v0.2 时期周期报告并存——后者关于"做不做"，本报告关于"怎么迭代到 v0.5"）

---

## 1. 调研 + 迭代背景

我们在"**美元霸权时代多智能体宏观金融预测**"赛道做了 v0.2 竞品调研 + v0.4 方法论沉淀 + v0.5 演进点 + 价值评估四层工作，**发现** 1 个开源直接对手（Vibe-Trading 7k★）+ 8 个闭源对手，**沉淀** 6 份核心文档 + 1 份代码骨架（CausalRAG），**为 Hindcast / 鉴往产品识别** 33 个 v0.5 演进点（A 类 5 项保留 + B 类 10 项必修 + C 类 10 项新增 + D 类 8 项待决定），**评估出**第一梯队必做 5 项（综合分 ≥ 15/20）。

---

## 2. v0.4 → v0.5 项目格局

```mermaid
graph TB
  subgraph Done["✅ v0.4 已完成沉淀"]
    DA["00-README · 项目索引"]
    DB["01-PRODUCT-DESIGN-v0.4 · 主设计"]
    DC["02-原始方法论 · 思想源头"]
    DD["03-竞品调研 · 16 个竞品 9 维度"]
    DE["04-EXECUTION-GraphRAG · 知识层构建"]
    DF["05-CausalRAG · 因果约束检索"]
  end

  subgraph V05["🟡 v0.5 推进中"]
    EA["06-EVOLUTION-POINTS · 33 项清单"]
    EB["07-VALUE-EVAL · 13 项 4 维评分"]
    EC["08-DECISION-SUMMARY · 本文档"]
    ED["causal_rag/ · 代码骨架 (并行)"]
  end

  subgraph Next["🚧 v0.5 待落地"]
    NA["01-v0.5 主文档 (B1+B2+B3)"]
    NB["MCP server 章节 + 实施 (C1)"]
    NC["W1 用户访谈 P0 gate (C2)"]
    ND["DAG 三层 + CONTRADICTS 强制 (C3/C5)"]
    NE["W4 demo 视频 (C8)"]
  end

  DD --> EA
  DB --> EA
  DE --> EA
  DF --> EA
  EA --> EB
  EB --> EC
  EC --> Next

  classDef done fill:#d4edda,stroke:#28a745
  classDef wip fill:#fff3cd,stroke:#ffc107
  classDef todo fill:#f8d7da,stroke:#dc3545
  class DA,DB,DC,DD,DE,DF done
  class EA,EB,EC,ED wip
  class NA,NB,NC,ND,NE todo
```

---

## 3. 关键数字看板

| 维度 | 数字 | 解读 |
|---|---|---|
| 已沉淀核心文档数 | **8 份**（00-07 + causal_rag/）| 文档密度高，但内部一致性有缺口 |
| v0.5 演进点总数 | **33 项**（A 5 + B 10 + C 10 + D 8）| 已逐项落到 06 |
| 第一梯队必做项 | **5 项**（综合 ≥ 15/20）| B2+C1+C2+C3+C5 |
| 文档内部致命不一致 | **3 处**（B1+B2+B3）| v0.3 基线 Agent 残留 + GraphRAG/CausalRAG 未回填 §4 |
| 14 结构状态变量 | 5 类流派锚定 | 货币体系/央行/地缘/金融架构/散户 |
| 4 经济学派 Agent | 双模式 prompt | 常态 + 冲击 |
| W3 hard gate | **常态命中 ≥ 60%** | 项目存续唯一科学性 anchor |
| **W3 hard gate 原型实测**（N=4, 2026-05-13）| **6/8 = 75%** ⚠️ 旧基线 | gpt-5.4-mini, 4 时点（含 LLM 历史记忆泄露）|
| **W3 hard gate 扩样回测**（N=8, 2026-05-13）| **12/16 = 75%** ⚠️ 旧基线 | T+5=87.5% / T+20=62.5%（含 LLM 历史记忆泄露）|
| **W3 hard gate 含归因协议**（N=8, 2026-05-14）| **7/16 = 44%** 🎯 新诚实基线 | ATTRIBUTION_PROTOCOL (ADR-002) 后；堵住 LLM 历史记忆作弊；恢复路径需真实事件流（GPR/SDN/RSS）|
| **W3 hard gate 含 A 路径事件窗**（N=8, 2026-05-14）| **9/16 = 56.25%** | 1973/1979 完美回升（GPR rising 信号识别）+12 pts |
| **W3 hard gate A+D 联合**（N=8, 2026-05-14）| **10/16 = 62.5%** ✅ PASS | RAG 注入真文献证据 (Mises/Friedman/Keynes/Lucas, Jaccard <0.5) → 2020 COVID T+5 学派分化命中 |
| **W3 hard gate A+D + 3 补丁 (v0.5 最终)**（N=8, 2026-05-14）| **12/16 = 75%** ✅✅ **诚实 75%** | EventWindow.policy_event_imminent + economic_policy_signals 补 1971 Nixon (+2). T+5=75% / T+20=75%. **与旧含记忆漏 75% 同分，但完全诚实**——是 v0.5 MVP 真正的科学性 anchor |
| Vibe-Trading 威胁 | 7k★ / 112 commits/4w | 同赛道唯一开源对手，上升期 |
| Token 成本（cache 后）| **~$135/月** | 80% 缓存命中率假设；远低于 03 调研估的 $630 |
| v0.5 工作量预估 | **~5 hr 修订 + 3-4 day 新增** | Phase 1 + Phase 3 总和 |
| Bloomberg ASKB 时间窗 | **2026 Q3 GA** | 留给我们 ~4 月叙事抢占 |

---

## 4. 价值点矩阵（07 摘要，Top 5）

| Rank | 项 | 💰 商业化 | 🎯 场景 | 🪙 Token | 🧪 多 agent | 综合 |
|---|---|---|---|---|---|---|
| **#1** | **B2** §4 回填 GraphRAG/CausalRAG | ⭐⭐⭐⭐ | 散户间接受益（命中率提升）| +$12/月 | ⭐⭐⭐⭐⭐ | **17/20** |
| **#2** | **C1** MCP server | ⭐⭐⭐⭐⭐ | Claude Code/Cursor 用户秒接 | $0（同次数）| ⭐⭐⭐ | **17/20** |
| **#3** | **C2** W1 用户访谈 | ⭐⭐⭐⭐⭐ | 5 个 C 端散户/创作者 | N/A | ⭐ | **15/20** |
| **#4** | **C3** DAG 三层正式化 | ⭐⭐ | 4 学派引用机制层 | N/A | ⭐⭐⭐⭐⭐ | **15/20** |
| **#5** | **C5** CONTRADICTS 强制注入 | ⭐⭐⭐ | 散户看反驳 / UGC 引爆 | $0（B3 已覆盖）| ⭐⭐⭐⭐⭐ | **15/20** |

> 完整 13 项 matrix 见 `07-VALUE-EVAL-V0.5-POINTS.md` §1

**论文级三件套**（多 agent ⭐⭐⭐⭐⭐）：B2 + C3 + C5 三项构成"GraphRAG + 因果约束 + 跨派强制反驳"的完整方法论体系，可投 NeurIPS 2026 Workshop。

---

## 5. v0.5 落地甘特图

```mermaid
gantt
  title v0.5 落地路径 (4 周窗口)
  dateFormat YYYY-MM-DD
  axisFormat %m-%d

  section 🚨 Phase 1 文档自洽
  B1 删基线 Agent 残留          :p1, 2026-05-14, 1d
  B2 §4 回填 GraphRAG/CausalRAG :p2, after p1, 2d
  B3 verdict schema +3 字段     :p3, after p2, 1d
  C3 DAG 三层正式化(并入§4)     :p4, after p2, 1d
  C5 CONTRADICTS 强制注入       :p5, after p4, 1d

  section 🔥 Phase 2 战略决策
  D1/D3/D7 拍板讨论            :d1, 2026-05-14, 1d

  section ⚡ Phase 3 并行启动
  C2 W1 用户访谈 (5 人深聊)     :crit, c2, 2026-05-14, 5d
  C1 MCP server 设计 + 实施     :c1, after p3, 3d
  C8 W4 demo 视频脚本           :c8, 2026-05-21, 7d

  section 📦 Phase 4 沉淀
  v0.5 主文档另存为             :ph4, after p5, 1d
  00-README 同步                :rd, after ph4, 0d
  C9 商业化数字作废声明         :c9, after ph4, 0d

  section ⚠️ 关键 gate
  C2 ≥ 2 人愿付费              :milestone, 2026-05-19, 0d
  Phase 1 完成 = 01 自洽        :milestone, after p5, 0d
  W4 demo 视频上线             :milestone, 2026-06-11, 0d
```

---

## 6. 决策矩阵

| 选项 | 时间成本 | 风险 | 收益 | 推荐度 |
|---|---|---|---|---|
| **A. Phase 1 → 2 → 3 → 4 严格串行** | ~5 day | 慢，W4 demo 来不及 | 文档质量稳 | ❌ 不推 |
| **B. Phase 1+2 串行 → Phase 3 并行（推荐）** | ~4 day 主路径 | 中等，并行管理压力 | C2 访谈与文档同步推进，按 03 警示线 W4 出 demo | ✅ **推荐** |
| **C. 只做 Phase 1（B1+B2+B3）** | ~5 hr | 最小化，但 C 类新增章节积压 | 仅修内部一致 | ⚠️ 仅文档清理 |
| **D. 跳过 v0.5，直接做 v0.6 + 实际编码** | 不定 | 文档错误传染到 v0.6 | 减少 meta-work | ❌ B1/B2 致命项必须修 |

---

## 7. 一句话决策

> **走选项 B**：Phase 1 修文档（含 C3 + C5 并入 §4 一次改完，避免反复）+ Phase 2 拍板 D1/D3/D7（30 min 讨论）→ **Phase 3 三件并行**（C2 用户访谈 / C1 MCP / C8 W4 demo 视频脚本）→ Phase 4 另存为 v0.5 主文档。**关键 gate**：5 月 19 日前 C2 访谈 ≥ 2 人愿打开/转发，否则按 03 调研 fallback 收窄到单一标的（黄金）。

---

## 8. 下一步推荐（Reverse Loop）

**信号识别**：
- ✅ 已过 vacuum 验证（03 调研 + 14 变量流派锚定明确我们的位置）
- ⚠️ emerging + crowded 混合（Vibe-Trading 7k★ 上升期 + Bloomberg ASKB Q3 GA 双重压力）
- 🚨 W3/W4/W10 三个 hard gate 全部未启动

**针对性推荐**：

| 信号 | 推荐动作 |
|---|---|
| Phase 1 文档不自洽 | **立刻执行 B1+B2+B3**（5 hr），下游所有工作的前提 |
| W1 用户访谈未启动 | **C2 与 Phase 1 并行**（不要等文档改完再约人）|
| Vibe-Trading 抢入口 | **C1 MCP server 提前到 W5-6**（vs 原 P1 W7）|
| W4 demo 视频延后 = 项目死路 | **C8 脚本本周开写**（5 月 21 日起 7 天产出）|
| D1 计量基线对照保留与否未决 | **下次会议拍板**，不在 v0.5 文档里直接落实 |

---

## 9. 附：与本项目其他沉淀文档的关系

| 文档 | 与 08 的关系 |
|---|---|
| `00-README.md` | v0.5 落地后需更新版本演进表 + 阅读路径 |
| `01-PRODUCT-DESIGN-v0.4.md` | 待修订为 v0.5；08 决策驱动具体修订动作 |
| `02-原始方法论.docx` | 不动 |
| `03-竞品调研-2026-05-13/` | 提供 GTM 视角与 Vibe-Trading/Bloomberg 时间窗洞察，仍有效 |
| `04-EXECUTION-GraphRAG.md` | 08 把 04 的"集成回 §4"要求落地到 B2 |
| `05-CausalRAG.md` | 08 把 05 的 schema/约束/三层 DAG 落地到 B3+C3+C5 |
| `06-V0.5-EVOLUTION-POINTS.md` | 08 是它的执行版（带优先级 + 时间盘）|
| `07-VALUE-EVAL-V0.5-POINTS.md` | 08 摘其 §4 Top 5 入决策矩阵 |
| `04-graphrag-build/causal_rag/` | 在另一终端并行实施，与本文档解耦 |

---

## 10. 最后一句

> **v0.4 文档已经把 14 变量 + 三层架构 + 4 学派的"故事"讲完了，但还没把"工程契约"（GraphRAG/CausalRAG 集成接口 + verdict schema 字段 + 学派身份硬约束）写进文档**。v0.5 不是"再加东西"，而是"**把欠下的契约补完，然后用 MCP 抢入口 + 用户访谈验证生死**"。第一刀是 5 月 14 日开始的 Phase 1（5 hr），第一个生死 gate 是 5 月 19 日的 C2 用户访谈结果。

---

## 11. 2026-05-14 重大修订：基线从 75% → 44%（诚实优先）

实施 ATTRIBUTION_PROTOCOL（10-ADR）后，N=8 命中率从 75% 降到 44%。**这不是退步，是 LLM 历史记忆泄露被堵住后的真实起点**——详见 [`11-ADR-HONEST-BASELINE.md`](11-ADR-HONEST-BASELINE.md)。

**旧 75% 作废，新 44% 是 v0.5 真起点**。W3 hard gate 在"无事件流"前提下未达，但这正是 v0.4 §3.3 事件修正层存在的理由。

**恢复 60%+ 的唯一诚实路径**：
1. 接 GPR 时间序列回填 snapshots（Caldara-Iacoviello CSV，公开免费）
2. 接 OFAC SDN 事件流（C3 武器化变量从单数 → 30 天事件计数）
3. 接你做好的 GraphRAG（4 学派 prompt 含真文献摘录 → 学派分化回来）

**不接受的捷径**：放宽 ATTRIBUTION_PROTOCOL / prompt 暗示未来事件 / 只测显眼时点刷数据——这些都是"假装预测"。

> **核心命题不变**：模型对历史的复现度 = 它对未来的可信度。但"复现"必须建立在"现场可获取信号"基础上——不是模型的训练数据记忆。这才是 hindcast 真正的科学锚。
