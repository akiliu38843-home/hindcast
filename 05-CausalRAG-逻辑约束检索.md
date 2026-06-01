# CausalRAG · 逻辑约束检索 — 设计文档

> 🎯 **目标**：在 `04-EXECUTION-4学派-GraphRAG-构建.md` 已构建的 4 学派 GraphRAG 之上，叠加一层**因果 + 逻辑约束检索**——让 4 学派 Agent 在引用知识时，不止"语义相似"，而是"因果可达 + 逻辑自洽"。
>
> 📅 版本：v0.1（与 v0.4 产品设计配套）
> 🔗 依赖：04 GraphRAG（学派子图必须先构建完成）
> 🧩 集成点：Hindcast 主链的 4 学派 Agent 在跑「常态模式 / 冲击模式」时调用本层
> 📁 代码：`04-graphrag-build/causal_rag/`

---

## 0. 为什么需要 CausalRAG（在 GraphRAG 之上再加一层）

GraphRAG 已经解决了"命题间因果链可查 + 跨学派 CONTRADICTS"——但它依然是**召回式**的：相似度匹配 + 子图扩展。在 Hindcast 的 4 学派辩论场景里，相似度召回会暴露 3 类硬伤：

| 硬伤 | 例 | 后果 |
|---|---|---|
| **方向反转** | Query: "CBI ↓ → 黄金 ?"；GraphRAG 召回："CBI ↑ 抑制通胀 → 黄金跌" | 召回相关但方向相反的论据 |
| **跨派污染** | 奥地利 Agent 召回了凯恩斯派对 QE 的辩护 | 学派身份崩塌 |
| **时序错位** | 2026 的 query 用 1971 弃锚的命题做硬支撑（结构不可比） | 用错历史先例 |

**CausalRAG 的核心定义**：

> 在 GraphRAG 召回的候选集合上，**显式应用一组逻辑约束（因果方向 + 学派身份 + 时序兼容 + 历史先例锚定）**，做**硬过滤 + 软重排**——把"语义相关但因果不通"的内容剔除掉，把"因果链完整 + 学派自洽 + 有历史先例"的内容顶上来。

| 维度 | Vector RAG | GraphRAG | **CausalRAG（本层）** |
|---|---|---|---|
| 召回 | 相似度 | 子图扩展 | 子图扩展（继承自 GraphRAG） |
| 因果方向 | ❌ | 部分（依赖边方向） | ✅ 显式 DAG 约束 |
| 学派身份 | ❌ | 部分（按子图分） | ✅ CONTRADICTS 硬过滤 |
| 历史先例锚定 | ❌ | 弱 | ✅ 必须 ≥1 HistoryCase |
| 时序兼容 | ❌ | ❌ | ✅ 结构状态可比性检查 |
| 输出形态 | chunks | 子图 + chunks | **可推理路径**（因果链 + 引用 + 反例）|

**一句话**：GraphRAG 给你"相关的图"，CausalRAG 给你"能用的链"。

---

## 1. 与 v0.4 产品设计的对齐

回顾 `01-PRODUCT-DESIGN-v0.4.md`：
- **常态模式**：4 学派 Agent 读 **14 个结构状态变量** → 输出 T+1/5/20 路径
- **冲击模式**：4 学派 Agent 读 **结构状态 + 新事件信号** → 输出对常态的修正 delta
- **W3 末 hard gate**：纯常态预测在 1971/1973/2008/2022 等历史时点方向命中 ≥ 60%

CausalRAG 在主链中的位置：

```
       ┌────────────────────────────────────────┐
       │  4 学派 Agent (e.g. Austrian)          │
       │  Input: 结构状态 JSON + (optional 事件)│
       └────────────────┬───────────────────────┘
                        │ ask("CBI=6.5 + 央行购金1100t → 黄金 T+5?")
                        ▼
       ┌────────────────────────────────────────┐
       │  CausalRAG.retrieve()                  │
       │  ─────────────────────────────────     │
       │  1. GraphRAG 子图召回（学派子图）       │
       │  2. 因果 DAG 路径筛选                  │
       │  3. 约束验证（学派 / 时序 / 反例）      │
       │  4. 重排序 + Top-K 选取                │
       └────────────────┬───────────────────────┘
                        │ CausalEvidence[]
                        ▼
       ┌────────────────────────────────────────┐
       │  Agent 用 evidence 构造 verdict         │
       │  (含 top_signals + historical_precedents│
       │   + confidence) — 这正是 v0.4 §3.2.3   │
       │   规定的输出 schema                     │
       └────────────────────────────────────────┘
```

**关键回路**：CausalRAG 的输出**直接填充 v0.4 §3.2.3 输出 schema 的 `top_signals` 和 `historical_precedents` 字段**——这两个字段不再是 LLM 凭印象写，而是 CausalRAG 检索出来的、有图谱锚定的实体 ID。

---

## 2. 因果 DAG：CausalRAG 的核心知识结构

### 2.1 三层节点

CausalRAG 的 DAG 不是单一图，而是「**结构变量层 → 传导机制层 → 资产路径层**」三层有向图：

```
🟪 Layer L0 — 结构变量 (StructuralVariable)
   A1 美元储备占比  A2 Fed/GDP  A3 经常项逆差  A4 央行购金量
   B1 Fed CBI  B2 财政赤字  B3 公共债务
   C1 中美 CINC  C2 GPR  C3 武器化频次
   D1 美元贸易计价  D2 双边本币  D3 SWIFT/CIPS
   E1 XAU-BTC corr  E2 央行金储占比
                            │
                            ▼ (DRIVES)
🟦 Layer L1 — 传导机制 (Mechanism)
   - 法币信用受损 (Austrian, Monetarist)
   - 货币流通速度变化 (Monetarist)
   - 财政空间挤压 (Keynesian)
   - 避险溢价上升 (Rational Expectations)
   - 储备货币替代 (International Relations + Austrian)
   - priced-in 度变化 (Rational Expectations)
   - ...
                            │
                            ▼ (PRODUCES)
🟧 Layer L2 — 资产路径 (AssetPath)
   - XAU/USD T+1/5/20 方向 + 幅度
   - USD/JPY T+1/5/20 方向 + 幅度
   - USD/CNH T+1/5/20 方向 + 幅度
```

**边类型**：

| 边 | 起 | 终 | 含义 | 来源 |
|---|---|---|---|---|
| `DRIVES` | StructuralVariable | Mechanism | 结构变量驱动机制（含符号 + / -） | v0.4 §3.2.1 + 04 GraphRAG PROPOSES/PREDICTS |
| `PRODUCES` | Mechanism | AssetPath | 机制产出路径方向 | 04 GraphRAG PREDICTS |
| `EVIDENCES` | HistoryCase | (DRIVES 或 PRODUCES 边) | 历史先例验证某条边 | 04 GraphRAG EXPLAINS |
| `BLOCKS` | Mechanism | Mechanism | 机制间相互压制（如「priced-in」压制「避险溢价」） | 跨学派 CONTRADICTS 推导 |
| `SCHOOL_FAVORS` | School | Mechanism | 学派优先认领的机制 | 04 GraphRAG school_relevance 权重表 |

### 2.2 一个具体子图（奥地利学派 · 黄金视角）

```
A2 Fed/GDP ──+── ▶ 法币信用受损 ──+── ▶ XAU/USD ↑
A4 央行购金量 ──+──▶ 储备货币替代 ──+── ▶ XAU/USD ↑
B1 Fed CBI ───−──▶ 法币信用受损 ──+── ▶ XAU/USD ↑   (CBI 降 = 信用受损 +)
B3 公共债务 ──+──▶ 法币信用受损 ──+── ▶ XAU/USD ↑
C3 武器化频次 ─+─▶ 储备货币替代 ──+── ▶ XAU/USD ↑

HistoryCase「1971 弃锚」── EVIDENCES ──▶ (A2 → 法币信用受损)
HistoryCase「2022 储备冻结」── EVIDENCES ──▶ (C3 → 储备货币替代)

School「奥地利」── SCHOOL_FAVORS ──▶ 法币信用受损
School「奥地利」── SCHOOL_FAVORS ──▶ 储备货币替代
```

**注意**：同一条边在不同学派子图里**符号可能不同**——`B1 CBI ↓ → 法币信用受损 +` 在奥地利派成立，但货币主义派会说"只要 M2 不超控，CBI 下降无关紧要"。这种**学派依赖的符号**通过 `school` 字段标注在边上。

---

## 3. 约束类型清单（CausalRAG 检索时必须满足）

### 3.1 硬约束 (Hard Constraints) — 不满足直接过滤

| ID | 名称 | 形式化 | 例 |
|---|---|---|---|
| **H1** | 学派身份 | 候选概念必须在该学派子图内 **或** 是被该学派 CONTRADICTS（用于反驳）| 奥地利 Agent 检索时，凯恩斯派"流动性陷阱"只能出现在 `contradicts` 字段，不能进 `supports` |
| **H2** | 因果方向匹配 | Query 中变量的方向（↑/↓）必须与边的符号组合后与 Query asked path 方向一致 | Query "CBI ↓ → 黄金 ?"；候选边 `B1 CBI →(−) 信用受损 →(+) XAU ↑`，组合符号 (−)(+) = (−)，对 CBI ↓ 后金价方向为 (−)(↓)=(↑) ✅ |
| **H3** | 历史先例存在 | 每条召回的因果链至少有 1 个 `EVIDENCES` 边对应 HistoryCase | 不能给一条"凭空"的因果链——必须有真实历史片段背书 |
| **H4** | 时序可比性 | 引用 HistoryCase 时，结构状态相似度 ≥ τ（默认 0.5） | 2026 query 引用 1971 弃锚，需先比 (A1, A2, B1, C2) 4 个变量当时 vs 现在差异是否在容忍带内 |
| **H5** | 反事实安全 | 反事实模式下，约束 H4 放宽，但必须显式标记"反事实推断"（防止幻觉冒充事实）| 沙盒"如果 1971 美联储独立"的输出必须打 `is_counterfactual=true` |

### 3.2 软约束 (Soft Constraints) — 影响重排序权重

| ID | 名称 | 评分 | 例 |
|---|---|---|---|
| **S1** | 学派权重相关 | 用 v0.4 §3.2.2 的 ⭐⭐⭐⭐⭐ 表 | 奥地利对 A2 是 5⭐ → 该候选 +0.5；对 C1 是 3⭐ → +0.3 |
| **S2** | 历史先例数量 | `EVIDENCES` 边数越多越好 | 一条链有 3 个历史先例 > 只有 1 个 |
| **S3** | 文献新近性 | Document 出版年距今越近权重越高（但经典文献有 floor） | Hayek 1976 / Mises 1949 经典 = 0.7 baseline；现代评论 < 5 年 = 1.0 |
| **S4** | 跨派 CONTRADICTS 触达 | 候选链能引出 ≥ 1 个对立学派的反驳点 → 加分（4 学派辩论必备） | 奥地利论"信用受损"，能附带召回货币主义"M2 没超控"的反驳 |

### 3.3 强制注入 (Forced Injection)

| ID | 名称 | 规则 |
|---|---|---|
| **F1** | 至少 N 个 schools_relevance ≥ 4⭐ 的变量必出现 | 默认 N=2，保证 Agent 不漏掉本派的核心关注变量 |
| **F2** | 必出现至少 1 条 CONTRADICTS 链 | 用于辩论时的"反例"字段——Agent 必须知道对手会怎么说 |

---

## 4. CausalRAG 检索流程（5 步）

```
Input:
  - school:        "austrian" | "monetarist" | "keynesian" | "rational_expectations"
  - structural_state: {A1: 0.58, A2: 0.28, ..., E2: 0.046}
  - event_signal:  {NPS: -0.8, GPR: +200%, ...} | None
  - target_asset:  "XAU/USD"
  - horizon:       "T+5"
  - mode:          "steady_state" | "shock_modulation" | "counterfactual"

Step 1. SUBGRAPH RECALL
  调 04 GraphRAG /query?school=<school> 拉回相关子图（concept + person + doc + history_case）

Step 2. DAG PATH ENUMERATION
  从 structural_state 中"显著变量"（与基线偏差超阈值）出发，沿 DRIVES → PRODUCES
  枚举到 target_asset 的所有路径，长度 ≤ 4
  → CausalPath[] (raw)

Step 3. HARD CONSTRAINT FILTER (H1-H5)
  for path in raw:
    if not check_school_identity(path, school): drop
    if not check_direction_consistent(path, structural_state, target_asset): drop
    if not has_at_least_one_history_case(path): drop
    if mode != "counterfactual":
      if not check_temporal_compatibility(path, structural_state, τ=0.5): drop
  → CausalPath[] (filtered)

Step 4. SOFT CONSTRAINT RERANK (S1-S4)
  for path in filtered:
    score = (
        w1 * school_relevance(path, school)
      + w2 * num_history_cases(path)
      + w3 * mean_doc_recency(path)
      + w4 * has_cross_school_contradicts(path)
    )
  sorted by score desc

Step 5. FORCED INJECTION & PACKAGING (F1-F2)
  ensure top-K paths cover ≥ N starred variables (F1)
  ensure ≥ 1 CONTRADICTS link present (F2)
  package as CausalEvidence:
    {
      supports: [Path, Path, ...],     # 本派支持的因果链
      contradicts: [Path],             # 对手派的反驳链（必须有）
      structural_top_signals: [varID], # 顶部信号 ID（喂给 verdict.top_signals）
      historical_precedents: [caseID], # 历史先例 ID（喂给 verdict.historical_precedents）
      provenance: {school, query_hash, retrieved_at}
    }

Output: CausalEvidence
```

---

## 5. 关键数据结构 (Pydantic Schemas)

```python
class StructuralVariable(BaseModel):
    id: str                       # "A1" / "B1" / ...
    name: str
    value: float
    direction: Literal["up", "down", "stable"]
    school_relevance: dict[School, int]   # 1-5

class Mechanism(BaseModel):
    id: str
    name: str                     # "法币信用受损"
    schools: list[School]         # 哪些学派认领

class HistoryCase(BaseModel):
    id: str                       # "1971_nixon_shock"
    date: str
    structural_snapshot: dict[str, float]  # 当年 14 变量值

class CausalEdge(BaseModel):
    source_id: str
    target_id: str
    sign: Literal["+", "-"]
    school: School | Literal["universal"]
    evidence_cases: list[str]     # HistoryCase IDs

class CausalPath(BaseModel):
    nodes: list[str]              # ["A2", "credit_loss", "XAU/USD"]
    edges: list[CausalEdge]
    aggregate_sign: Literal["+", "-"]
    evidence_cases: list[str]
    cited_docs: list[str]
    school: School

class CausalEvidence(BaseModel):
    supports: list[CausalPath]
    contradicts: list[CausalPath]
    structural_top_signals: list[str]
    historical_precedents: list[str]
    provenance: dict
```

---

## 6. 与 04 GraphRAG 的接口

CausalRAG **不重新做索引**——它在 04 已建好的 GraphRAG 上做"二次检索"：

```python
# 调 04 GraphRAG 的 query API
graphrag_result = requests.post(
    "http://localhost:8001/query",
    json={"school": "austrian", "query": query_text, "method": "local"}
).json()

# 解析 graphrag_result.entities / relations → 喂入 CausalRAG Step 2
```

**新增依赖**（在 04 之上）：
- 一份 `causal_dag.json`：手工 + LLM 半自动从 GraphRAG 抽出的「StructuralVariable → Mechanism → AssetPath」骨架
- 一份 `school_rules.json`：5 类约束的具体阈值（τ, weights, N）

---

## 7. 验收测试集（CausalRAG 自验收）

| # | 测试 | 期望结果 |
|---|---|---|
| **T1 学派身份硬约束** | Query 奥地利 Agent："Q3 2008 QE 对黄金的影响"；候选含"凯恩斯派认为 QE 拯救世界" | 凯恩斯派论点出现在 `contradicts` 而非 `supports` |
| **T2 方向一致性** | Query："CBI ↓ → 黄金?" | 返回的 supports 链聚合符号 = (+)，即金价上升 |
| **T3 历史先例锚定** | Query: 任意 | 每条 supports 链至少含 1 个 HistoryCase；缺失则丢弃 |
| **T4 时序兼容** | 2026 query 引用 1971 弃锚 | A1/A2/B1/C2 相似度 < 0.5 时降权或剔除；当时美元储备占比 71%，今天 58%，差距足够大 → 应该被警告或降权 |
| **T5 跨派反例必出** | 奥地利 Agent 输出 | `contradicts` 字段非空，至少 1 条 |
| **T6 4 学派结果显著不同** | 同 query 跑 4 学派 | 4 个 `supports` 链的节点集合 Jaccard < 0.6（学派分歧明显）|
| **T7 反事实安全标记** | mode="counterfactual" | 输出含 `is_counterfactual=True` |
| **T8 v0.4 输出 schema 兼容** | 任意 | `structural_top_signals` 和 `historical_precedents` 能直接喂入 v0.4 §3.2.3 的 verdict schema |

**Gate**：T1-T8 全过 → CausalRAG 可上 W3 hard gate 回测；否则回头调约束权重。

---

## 8. 与 v0.4 W1-W10 里程碑的衔接

| 周 | v0.4 任务 | CausalRAG 任务 |
|---|---|---|
| W1 | fork TradingAgents / 结构状态库 v1 / 落地页 | 〔可并行〕`causal_dag.json` v1：14 变量 → 6-8 个机制 → 3 资产路径，手工写 |
| W2 | 4 学派常态 prompts | T1-T3 验收：DAG 路径枚举 + 硬约束 |
| W3 | 仅常态预测的 5 时点回测，命中 ≥ 60% | **CausalRAG 集成进常态主链**——本周是关键 gate；命中率提升即被验证 |
| W4 | 4 学派冲击 prompts | shock 模式约束（结构状态 + 事件信号联合查 DAG） |
| W5 | 常态+修正 5 事件回测 | T4-T6 验收 |
| W6 | Web UI 主框架 | 因果链可视化（Mermaid / D3）——可作为辩论卡片"展开"内容 |
| W7 | 反事实沙盒 | T7 验收 + 反事实安全 |
| W8 | 新闻流 / 内测 | T8 端到端 |
| W9-10 | 上线 | — |

**关键判断**：CausalRAG 不是 v0.4 的"新增 W"，而是**让 W3 命中率达 60% 的核心抓手**——没有 CausalRAG，4 学派 Agent 召回的论据就是相似度乱搜，命中率难达标。

---

## 9. 代码骨架（落地在 `04-graphrag-build/causal_rag/`）

```
causal_rag/
├── README.md                    # 本设计的代码侧导读
├── schemas.py                   # Pydantic 模型（StructuralVariable / CausalPath / CausalEvidence ...）
├── causal_dag.py                # 加载 causal_dag.json + DAG 路径枚举
├── constraints.py               # 5 类硬约束 + 4 类软约束的实现
├── validators.py                # 单条 CausalPath 的验证器组合
├── retriever.py                 # CausalRetriever 主类（5 步流程）
├── graphrag_client.py           # 04 GraphRAG /query API 的 thin client
├── data/
│   ├── causal_dag.json          # 三层因果 DAG 骨架（W1 手工初始化）
│   ├── school_rules.json        # 约束阈值（τ, weights, N）
│   └── history_cases.json       # 5 个 HistoryCase 的结构快照（用于 H4 时序兼容）
├── examples/
│   ├── e01_1971_nixon_shock.py  # 端到端示例：1971 时点用奥地利 Agent 跑常态
│   └── e02_2022_sanctions.py    # 端到端示例：2022 武器化金融用 4 学派对比
└── tests/
    ├── test_constraints.py      # T1-T7 单测
    └── test_retriever.py        # T8 端到端
```

各模块的接口和占位实现见配套代码（与本文档同时落地）。

---

## 10. 常见 FAQ

| Q | A |
|---|---|
| 为什么不直接让 LLM 在 prompt 里写"满足这些约束"？ | LLM 会**违反**约束但依然写得很 confident；硬约束必须用代码强制。Hindcast 的科学性 hard gate 取决于这点。 |
| `causal_dag.json` 谁来建？ | W1 手工 + LLM 辅助。14 变量 → 6-8 机制 → 3 资产路径，骨架不大，半天能搭完。后续按需迭代。 |
| 学派依赖的符号要不要每条边都标？ | 不需要。**默认走「universal」符号**，仅当某学派与默认符号显著矛盾时显式标 `school=austrian` 等。 |
| 反事实模式下 H4 时序兼容怎么办？ | 用 `mode="counterfactual"` 跳过 H4，但输出加 `is_counterfactual=true` 标签（H5）。沙盒玩法天然偏离当前结构。 |
| 命中率达 60% 后 CausalRAG 还要不要？ | 要。命中率只是 W3 gate；W5 还要测「事件修正提升 ≥ +3 pts」，CausalRAG 在冲击模式下管反例召回，作用更大。 |
| 与 v0.4 §3.2.3 的 verdict schema 冲突吗？ | 不冲突，反而填空：`top_signals` 和 `historical_precedents` 由 CausalRAG 输出直接灌入。Agent 自己只决定方向 + 幅度。 |

---

## 11. 一句话总结

> **CausalRAG = GraphRAG（语义召回）+ 因果 DAG 路径枚举 + 5 类硬约束 + 4 类软约束**。它不是新建索引，而是在 04 GraphRAG 之上做"二次检索 + 逻辑过滤"，把"语义相关但因果不通"的论据剔除——让 4 学派 Agent 的 `top_signals` 和 `historical_precedents` 字段有图谱锚定，是 W3 末「常态命中率 ≥ 60%」hard gate 的核心抓手。
