# CausalRAG — 逻辑约束检索（代码骨架 v0.1）

> 设计文档：`../../05-CausalRAG-逻辑约束检索.md`
> 依赖：04 GraphRAG 索引 + Query API（运行在 `http://localhost:8001`，可选 — 离线模式跳过 Step 1）
> 状态：v0.1 骨架，DAG 手工初始化，需在 W1-W3 与回测一起迭代

## 快速跑

```bash
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build
source venv/bin/activate     # 沿用 04 的 venv
pip install pydantic requests pytest

# 端到端示例：1971 尼克松冲击，奥地利 Agent
python -m causal_rag.examples.e01_1971_nixon_shock

# 4 学派对照：2022 SWIFT 制裁
python -m causal_rag.examples.e02_2022_sanctions

# 单测
pytest causal_rag/tests/
```

## 模块图

```
causal_rag/
├── schemas.py            # Pydantic 模型（共 8 个）
├── causal_dag.py         # DAG 加载 + 路径枚举（Step 2）
├── constraints.py        # H1-H4 硬约束 + S1-S4 软约束（Step 3-4）
├── validators.py         # 硬约束 orchestrator
├── graphrag_client.py    # 04 GraphRAG /query 的 thin client（Step 1）
├── retriever.py          # CausalRetriever — 5 步主流程
├── data/
│   ├── causal_dag.json   # 14 变量 → 7 机制 → 5 资产路径，27 条边
│   ├── school_rules.json # τ + 软约束权重 + 强制注入阈值
│   └── history_cases.json # 5 个历史时点结构快照
├── examples/             # 2 个端到端可跑示例
└── tests/                # 单测 + 端到端测试
```

## 与 v0.4 verdict schema 的对接点

CausalRAG 输出的 `CausalEvidence` 直接喂入 v0.4 §3.2.3 输出 schema：

```python
evidence, _ = retriever.retrieve(query)
verdict = {
    "school": query.school,
    "as_of": "2026-05-13",
    "asset": query.target_asset,
    "horizon": query.horizon,
    "top_signals": evidence.structural_top_signals,       # ← 来自 CausalRAG
    "historical_precedents": evidence.historical_precedents,  # ← 来自 CausalRAG
    # Agent 自己决定下面两个：
    "verdict": {...},
    "confidence": ...,
}
```

## 已知未做（W1-W3 自然推进）

| 项 | 现状 | 待办 |
|---|---|---|
| ~~GraphRAG Step 1 召回结果与 DAG 路径融合~~ | ✅ **W2 done**：多查询召回 → `school_evidence.compute_evidence()` → S5 软约束 + CONTRADICTS 直接灌 evidence | — |
| `causal_dag.json` 边数 | 28 条（universal + 学派特定混搭） | 继续扩到 60-80 条；逐边补 cited_docs |
| 学派 prompt 与 evidence 拼接 | 未做 | W3：在 Hindcast 主项目里写 `prompt_builder.py` |
| 反例链（CONTRADICTS）质量 | DAG-rival 路径 + GraphRAG 文本对都已就绪 | W3：按相关度 rerank 取最强反例 |
| W3 命中率回测 | 未跑 | W3：用 5 历史快照 × 4 学派 × 3 horizon，统计方向命中 |

## W2 完成标志（2026-05-14）

- 14 个结构变量都补了 `search_terms` 别名表（causal_dag.json）
- 新模块 `school_evidence.py`：把 GraphRAGResult → `{var_id: evidence_score}` + `(s, t, ctx)` CONTRADICTS 对
- 新软约束 S5：`var_evidence × 0.25` 加进 `score_soft`，evidenced 变量自动上升
- `CausalEvidence` 新字段 `graphrag_var_evidence` + `graphrag_contradicts`
- 多查询策略：每 4⭐+ 变量发一次 narrow query，union 后再算 evidence（避免单条长 query 被学派名 token 主导）
- 测试 `tests/test_w2_integration.py` 5 项全过
- 端到端对比示例 `examples/e03_w2_comparison.py`：1971 奥派场景下 B1（CBI）从并列 3rd 升到首位（+0.20），A1 升到 2nd（+0.15）

## 设计要点回顾

- **不是新 RAG**：在 04 GraphRAG 之上做"二次检索 + 逻辑过滤"
- **核心数据资产**：`causal_dag.json`（三层 DAG 骨架）+ `history_cases.json`（结构快照）
- **核心算法**：DAG 路径枚举 → 4 硬约束硬过滤 → 4 软约束 rerank → 2 强制注入
- **v0.4 的价值**：让 verdict 的 `top_signals` 和 `historical_precedents` 从 LLM 凭印象写 → 图谱锚定检索
