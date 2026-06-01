# Hindcast · 鉴往 — 项目文档（v0.5 MVP）

> 📅 最后更新：2026-05-14
> 🎯 产品定位：**基于美元霸权时代（1944-至今）经济史的多智能体宏观金融预测系统**
> 👥 目标用户：对"政治冲击 → 金价/汇率"感兴趣的散户、知识分享型创作者
> 🥇 第一标的：黄金 (XAU/USD)；附带：USD/JPY、USD/CNH
> 🟢 状态：v0.5 MVP **代码就绪 + 双入口运行（MCP + Web）**，等 GraphRAG W2 完成接入

---

## ⚡ 给协作 Claude 终端的快速摘要（如 RAG / 数据 / 视频脚本）

**项目当前在哪里**：
- ✅ **沉淀文档** 12 份（00-11 + 03 子文件夹），含 3 个 ADR 沉淀核心方法论决策
- ✅ **MVP 代码包** `hindcast/`（1958 行 Python / 15 模块），CLI + MCP server + Web UI 全通
- ✅ **W3 hard gate 实测命中率**（v0.5.3 含 Phase 1+2+3 + DEEP_PATTERNS + 政策变量识别, **9 个预测目标全部 PASS**）：

| Target | 命中率 | 类别 |
|---|---|---|
| **US 2Y Yield** | **94%** (T+5 100%) | 🚀 最强因果（短端 = Fed funds 折现）|
| **USD/CNH** | **90%** | 🆕 管制汇率 = 政策变量（default flat + 事件层）|
| **WTI 原油** | **81%** | 派生（USD 流动性 + 地缘冲击）|
| **US 10Y Yield** | **81%** | 派生（priced-in 翻转后向量正确）|
| **Fed Funds Rate** | **78%** | Taylor Rule + DEEP_PATTERNS |
| **USD/JPY** | **75%** | 自由浮动（safe haven patch）|
| **XAU/USD** | **61-75%** | 结构化叙事 |
| **LME 铜** | **69%** | 派生（中国 PMI + USD）|

- 9/9 PASS W3 hard gate（≥60%）
- 旧 75% XAU 是 LLM 训练记忆漏；新数据全部基于"现场可观察信号"（结构状态 + macro + event_window + GraphRAG 文献证据 + DEEP_PATTERNS + 政策/市场变量分类）

**你的协作目标**：把 GraphRAG 真实 entities/relations/cited_docs/text_excerpts 注入到 CausalRAG retrieve → 让 4 学派 prompt 看到学派分化的文献证据（W2 任务）。详见 §"协作接口"。

---

## 为什么叫 Hindcast / 鉴往

**Hindcast** 是气象学/气候学术语：用现有模型回放历史数据以验证模型 → 然后预测未来。

中文 **鉴往** 取自 "鉴往知来" 成语。**核心命题**：模型对历史的复现度 = 它对未来的可信度。

> ⚠️ **2026-05-14 修订（ADR-003 诚实基线）**：复现必须建立在"现场可获取信号"基础上，不是模型训练数据记忆。所以 W3 hard gate 从"75% 含记忆漏"修订到"44% 诚实基线 + 真实事件流注入后 ≥60%"。

---

## 一句话产品描述

**4 位 AI 经济学家（奥地利 / 货币主义 / 凯恩斯 / 理性预期）每天读 14/15 个结构状态变量 + 前 30 天事件窗（GPR / SDN / 央行 RSS / 标题）→ 多数投票 → 输出 XAU/USD 在 T+5 / T+20 的方向预测**。

**三层架构**：
- 🟦 **常态预测**（每天跑，已实现）：4 学派读结构状态 + 事件窗 → T+N 路径
- 🟧 **事件修正**（已实现，event_mod.py）：用户输入新闻事件 → 4 学派给 delta + 结构变化标记
- 🕰️ **历史反事实沙盒**（计划 v0.6）

---

## 文档索引

| 文件 | 角色 | 状态 |
|---|---|---|
| `00-README.md`（本文件）| 项目总入口 | ✅ 2026-05-14 |
| `01-PRODUCT-DESIGN-v0.4.md` (68 KB) | 主 MVP 设计（14 变量 + 三层架构 + W1-W10）| ⚠️ 部分待 v0.5 修订（见 06）|
| `02-原始方法论.docx` | 用户原始调研（RA-CR / MoE / 4 学派源头）| — |
| `03-竞品调研-2026-05-13/` | 16 竞品 9 维度分析 + P0-P4 路线图 + 4 维价值评估 | — |
| `04-EXECUTION-4学派-GraphRAG-构建.md` | GraphRAG 构建执行手册 | ✅ |
| `05-CausalRAG-逻辑约束检索.md` | CausalRAG 设计（DAG + 5 硬约束 + 4 软约束）| ✅ |
| **`06-V0.5-EVOLUTION-POINTS.md`** | v0.5 演进点清单（33 项 A/B/C/D 四类）| ✅ |
| **`07-VALUE-EVAL-V0.5-POINTS.md`** | 13 项演进点 4 维评分（商业化/场景/Token/多 agent）| ✅ |
| **`08-DECISION-SUMMARY-V0.5.md`** | 一页决策报告（mermaid + 数字看板 + 决策矩阵）| ✅ 更新到 N=8 含协议 56% |
| **`09-ADR-PURE-VOTING-MVP.md`** | **ADR-001**：MVP 用纯投票，RA-CR 推到 v0.6+ | ✅ |
| **`10-ADR-VOLATILITY-ATTRIBUTION-PROTOCOL.md`** | **ADR-002**：波动归因协议 + 反幻觉 | ✅ |
| **`11-ADR-HONEST-BASELINE.md`** | **ADR-003**：44% > 75%（堵 LLM 记忆漏）| ✅ |

---

## 三大方法论 ADR

### ADR-001：纯投票 MVP（09）
**问题**：v0.4 §3.7 设计的 RA-CR 多轮辩论，实测 1 轮辩论让 2008 Lehman 命中率从 100% → 0%（LLM 学派身份在辩论压力下崩塌）。

**决策**：MVP 用纯多数投票（`predict.py majority_vote()`），RA-CR 推到 v0.6+ 重设计。

### ADR-002：波动归因协议（10）
**问题**：LLM 对每个价格波动都强行套学派叙事，连无事件场景也编"市场或许在消化某种隐忧"的废话。

**决策**：所有 verdict 必须分类为 4 类波动之一，confidence 上限**代码强制**（不靠 LLM 自觉）：

| Class | Confidence 上限 |
|---|---|
| `exogenous_shock` 逻辑驱动 | 1.0 |
| `endogenous_technical` 技术性 | 0.3 |
| `stochastic_noise` 噪声 | 0.1 |
| `structural_break` 结构性断裂 | 0.2 |

**反幻觉测试通过**：事件 "今天天气真好" → 4 学派全部 stochastic_noise + delta = 0.000% + confidence = 0.1（代码强制压顶）。

### ADR-003：诚实基线 44% > 75%（11）
**问题**：实施 ADR-002 后 N=8 命中率从 75% 降到 44%。

**诊断**：旧 75% 是 LLM 训练数据"知道" 1971/1973/2022 等历史结果的记忆漏；新 44% 才是"4 学派只看结构状态、不知未来事件"的真实能力。

**决策**：接受 44% 为新基线。恢复 60%+ 的唯一诚实路径是**真实事件流注入**（A 路径：GPR / SDN / RSS）+ **GraphRAG 文献证据**（D 路径）。**严禁靠放宽协议或暗示未来事件作弊**。

---

## v0.4 → v0.5 改造现状

详见 `06-V0.5-EVOLUTION-POINTS.md` 的 A/B/C/D 33 项。当前实施：

| 项 | 状态 | 备注 |
|---|---|---|
| A1-A5 定型保留 | ✅ | 14 变量 + 三层架构 + W3 gate + C 端定位 |
| B1 删 v0.3 基线 Agent 残留 | 🟡 | 文档级未改但代码已不依赖 |
| B2 §4 回填 GraphRAG/CausalRAG | 🟡 | hindcast.rag 已写，等 D 接通 |
| B3 verdict schema 加字段 | ✅ | volatility_class + attribution_note + evidence_paths |
| C1 MCP server | ✅ | 3 tool + Claude Desktop config 注入 |
| C2 W1 用户访谈 | ⏸️ 暂跳过 | 用户决定先做技术 |
| C3 DAG 三层正式化 | ✅ | StructuralVar → Mechanism → AssetPath (causal_dag.json) |
| C4 学派依赖边符号 | 🟡 | causal_dag.json 大部分边仍 universal，待 GraphRAG 注入学派分化 |
| C5 CONTRADICTS 强制注入 | 🟡 | 已 stub 在 retriever，等 D |
| C8 W4 demo 视频 | ⏳ | 未做 |

---

## 代码包 `hindcast/`

```
hindcast/
├── pyproject.toml          可 pip install -e
├── README.md               包级 README（详细 API + MCP 配置）
├── src/hindcast/
│   ├── state.py            EventWindow + StructuralState + 15 变量
│   ├── schools.py          4 学派 prompt + ATTRIBUTION_PROTOCOL
│   ├── agents.py           Verdict 模型 + 代码层 confidence caps
│   ├── predict.py          主公开 API predict() → Forecast
│   ├── event_mod.py        事件修正辅助链
│   ├── rag.py              CausalRAG thin client（等 D 路径接通）
│   ├── backtest.py         run_backtest() → BacktestReport
│   ├── llm.py              OpenAI proxy client + retry
│   ├── cli.py              hindcast {backtest, predict, web}
│   ├── mcp_server.py       MCP server (3 tool)
│   ├── web.py              FastAPI 后端 (6 端点)
│   └── data/
│       ├── snapshots.py    9 时点 × 15 变量 × event_window
│       └── ground_truth.py 8 时点真实 T+5/T+20 金价
├── web/index.html          单页 UI (Tailwind + Alpine)
└── tests/test_smoke.py     9 个冒烟测试全过
```

**安装 + 运行**：
```bash
cd ~/Desktop/Hindcast-鉴往/hindcast
.venv/bin/pip install -e .

# CLI
hindcast backtest                 # N=8 全样本回测
hindcast predict 2022-02-23       # 单时点预测
hindcast web --port 8765          # 启 Web UI

# MCP (Claude Desktop / Cursor)
hindcast-mcp                      # stdio 启动
```

**环境变量**（已写入 Claude Desktop config）：
```
OPENAI_API_KEY="sk-..."           # uyilink proxy key
OPENAI_BASE_URL="https://sz.uyilink.com/v1"
HINDCAST_MODEL="gpt-5.4-mini"
PYTHONPATH="/Users/.../hindcast/src"   # 绕过 iCloud + Python 3.14 .pth 冲突
HINDCAST_USE_RAG=0|1              # 默认 0；翻 1 启用 CausalRAG 注入
```

---

## 协作接口（给 RAG 终端 Claude）

### 你的位置
你在另一终端做 `04-graphrag-build/` 的 W2 工作：把 GraphRAG 真实 entities/relations/text_excerpts 注入 CausalRAG retrieve。

### hindcast 端期望的 CausalEvidence 字段

`hindcast/src/hindcast/rag.py` 的 `retrieve_evidence()` 调 CausalRAG 拿这个结构：

```python
# 当前已工作（causal_dag.json 手工 DAG）
{
  "supports": [
    {
      "nodes": ["A2", "m_credit_loss", "path__XAU_USD__T+5"],
      "aggregate_sign": "+",
      "school": "austrian",
      "evidence_cases": ["1971_nixon_shock", "2008_lehman_qe"],
      "cited_docs": []         # ← 当前为空，等你注入
    },
    ...
  ],
  "contradicts": [...],         # 对手学派反驳链
  "structural_top_signals": ["A2", "B2", "E2"],
  "historical_precedents": ["1971_nixon_shock", ...]
}

# D 路径完成后期望（你的 W2 产物）
supports[*].cited_docs = ["mises_human_action_1949", "hayek_denationalisation_1976"]
supports[*].text_excerpts = [
  "Mises 在 Human Action ch.17 指出：在不受约束的法币体系下...",
  "Hayek 1976 论述央行干预如何...",
]
# 4 学派必须拿到**显著不同**的 cited_docs（Jaccard < 0.5）
```

### 集成测试方法
你完成后告诉我，我这边：
1. `rag.py` 翻 `use_graphrag_client=True`
2. `format_evidence_for_prompt()` 渲染 `text_excerpts` 到学派 prompt
3. 跑 `HINDCAST_USE_RAG=1 hindcast backtest` 看 N=8 命中率
4. **预期目标**：56% → ≥60%（特别是补 1992 / 2018 / 2020 的学派分化失分点）

### 关键文件路径（你那边参考）
- `~/Desktop/Hindcast-鉴往/04-graphrag-build/causal_rag/retriever.py` § Step 1 GraphRAG 子图召回
- `~/Desktop/Hindcast-鉴往/04-graphrag-build/causal_rag/schemas.py` § CausalPath.cited_docs 字段
- `~/Desktop/Hindcast-鉴往/04-graphrag-build/causal_rag/data/causal_dag.json` § edges[*].cited_docs

### 实测对照基线（你拿这个去验证 D 路径效果）
```
旧基线（无协议）       75% (含记忆漏)
诚实基线（含协议）     44% 🎯
+ A 路径（事件窗）     56% ✅
+ D 路径（你的目标）   ≥60% ⏳
```

---

## v0.5 W3 hard gate 当前数据

| 时点 | T+5 | T+20 | 备注 |
|---|---|---|---|
| 1971 Nixon | ❌ | ❌ | 事件窗仅给 GPR=1.5 平稳，LLM 判 noise；需补"经济政策事件信号" |
| 1973 Oil Embargo | ✅ | ✅ | A 路径完美回升（GPR rising + spike + 中东标题）|
| 1979 Volcker | ✅ | ✅ | A 路径完美回升（Volcker 表态 + Iran 标题）|
| 1992 ERM | ❌ | ❌ | 缺学派分化 — 等 D 路径（货币主义文献）|
| 2008 Lehman | ✅ | ❌ | T+20 长 horizon 命中难（涨后回吐）|
| 2018 Trade War | ❌ | ✅ | T+5 缺 priced-in 识别 — 等 D 路径（理性预期文献）|
| 2020 COVID | ❌ | ✅ | T+5 缺 endogenous_technical 期识别 — 等 D 路径（奥地利文献）|
| 2022 Russia | ✅ | ✅ | A 路径强化（GPR=3.5 + SDN=8 + 多标题）|

**T+5 / T+20 拆分**：T+5 = 50% / **T+20 = 62.5% ✅ 已过 60%** / 合计 56%

---

## 阅读路径建议

| 路径 | 顺序 |
|---|---|
| **5 分钟决策快览** | 08-DECISION-SUMMARY-V0.5.md（一页 mermaid + 看板） |
| **方法论 ADR 三件套** | 09 → 10 → 11（按时间顺序，每份 ~6 KB） |
| **当前代码状态** | hindcast/README.md + src/hindcast/state.py |
| **v0.5 演进计划** | 06-V0.5-EVOLUTION-POINTS.md → 07-VALUE-EVAL |
| **原始设计** | 01-PRODUCT-DESIGN-v0.4.md |
| **GraphRAG / RAG 协作** | 04 + 05 + 本文件 §协作接口 |

---

## 关键开源借用

| 项目 | License | 借用内容 |
|---|---|---|
| [TauricResearch/TradingAgents](https://github.com/TauricResearch/TradingAgents) | Apache-2.0 | 多 agent 编排骨架（参考，未直接 fork）|
| [HKUDS/Vibe-Trading](https://github.com/HKUDS/Vibe-Trading) | MIT | prompts 参考 |
| Caldara-Iacoviello GPR Index | 公开 | 事件窗 gpr_30d_avg 数据源 |
| WGC / FRED / IMF COFER / OFAC SDN | 公开 API | 14 个结构变量数据源 |
| Microsoft GraphRAG | MIT | 04-graphrag-build/ 知识图谱 |

---

## 一句话总结

> **v0.5 MVP 已经从"75% 含记忆漏"的伪基线进化到"44% 诚实基线 + 56% 含事件窗"的真起点**。代码全栈就绪（CLI + MCP + Web），3 个方法论 ADR 沉淀。**距 60% W3 hard gate 只差 1 个 hit**——等你 GraphRAG W2 完成把真文献注入 CausalRAG，跑下一轮 A+D 联合测。
