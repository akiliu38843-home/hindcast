# Hindcast → RAG · 第 5 派 (制度政治经济学派) RAG 接口设计请求

**日期**: 2026-05-20
**类型**: REQUEST (设计前置, 非立即实现)
**优先级**: P2 — 不阻塞当前 19-ADR vintage 修复, **但希望你们 vintage 修完时顺手把这个接口设计完, 省一次往返**
**依赖**: 19-ADR vintage 修复 + factual_rag 重新可用

---

## 1. 背景: Hindcast 上周做了什么 (你们不知道的)

- **v0.5.6**: 引入**第 5 派 · 制度政治经济学派** (North / Acemoglu-Robinson / Olson 传统)
- **关键设计**: 政治派**不投票**, 只跑在 4 经济派**之前**, 它的 reasoning 作为**可选参考**注入 4 经济派 prompt
- **战绩**: 8 anchor × 2 pass 全量重跑, **Pass1 vintage 62%→69%, Pass2 revised 81%→88% (各 +7pp)**
- **代码位置**:
  - `src/hindcast/schools.py` `INSTITUTIONAL_PE_PROMPT`
  - `src/hindcast/political_brief.py` (含 degenerate-empty 重试保护)
  - `src/hindcast/predict.py` `predict(..., include_political_brief=True)`
  - `src/hindcast/state.py` `political_brief_section` 字段
  - `src/hindcast/data/then_vs_now.json` (新版, 旧版备份 `.pre-v056.bak`)

**当前是裸 prompt 跑, 没接 RAG.** 8/8 简报输出完整, 因为 anchor 的 `event_window.notable_news_headlines` + `economic_policy_signals` 都是手搭的, 信息够用。

---

## 2. 为什么需要 RAG (两层)

### 2.1 事实层 (factual_rag :8002)

- **现在**: 8 anchor 的事件信息手搭在 SNAPSHOTS 里 → 能撑住
- **未来**: 新 anchor / live 模式 → 政治派需要"当时有什么事件"的 point-in-time 检索
  - 例: 输入 `as_of=2024-06-15` → 拉出当时已发生的关税决议 / 制裁公告 / 央行任命 / 重大选举结果
  - **不可以**拉事后总结型文本 ("X event marked the turning point of...")
- **vintage 严格性比经济变量更高**:
  - GPR / CINC / CBI 这些指数本身是**事后构造**的 (Caldara-Iacoviello 2018 是 2018 年发布的)
  - 即使是新闻原文, 也要区分"当日报道" vs "若干年后的回顾性分析"

### 2.2 典籍层 (CausalRAG :8001 对称扩展)

4 经济派现在可选注入 `rag.retrieve_evidence()` 拉 Mises/Friedman/Keynes 原文。**对称地**, 政治派应能拉 North/Acemoglu/Olson 原文。

**需要的语料**:
- North 1990 *Institutions, Institutional Change and Economic Performance*
- Acemoglu & Robinson 2012 *Why Nations Fail* + 2019 *Narrow Corridor*
- Olson 1965 *Logic of Collective Action* + 1982 *Rise and Decline of Nations*
- 可选扩展: Farrell & Newman 武器化相互依存 / Drezner / Allison 修昔底德

---

## 3. 接口契约 (建议, 对称已有 `rag.retrieve_evidence`)

### 3.1 事实层接口

```python
def retrieve_political_events(
    as_of: str,                    # ISO date, vintage = "我在那一天能看到什么"
    lookback_days: int = 30,       # 默认前 30 天
    event_types: list[str] | None = None,
    # 默认: ["trade_policy", "sanctions", "central_bank_appointment",
    #        "election_result", "treaty", "executive_order", "regulatory_change"]
) -> dict:
    """
    Returns:
      {
        "events": [
          {
            "date": "2018-03-21",
            "headline": "Trump signs Section 301 memorandum...",
            "source_url": "https://...",
            "source_publish_date": "2018-03-21",  # 必须 ≤ as_of
            "event_type": "trade_policy",
            "actors": ["US executive", "China"],
          },
          ...
        ],
        "ongoing_structural_signals": [
          {
            "indicator": "CBI",
            "value": 7.5,
            "vintage_window": ["2018-01", "2018-03"],  # 这个值是当时哪个文档报告的
          },
          ...
        ],
        "_failed": False,
      }
    """
```

**核心约束**:
- `source_publish_date <= as_of` (一票否决, 不可商量)
- ❌ 不返回事后构造指数 (GPR/CINC 等都需要专门的 vintage 处理, 不能直接给当前值)
- ✅ 返回的事件描述用当时新闻原文, 不要 LLM 重写

### 3.2 典籍层接口 (对称已有的)

```python
def retrieve_political_canon(
    school: str = "institutional_pe",
    political_events: list[dict],   # 3.1 拉到的事件
    horizon: str = "T+5",           # 政治派其实不出方向, horizon 仅用于检索时段相关性
) -> dict | None:
    """
    Returns 类似 CausalEvidence:
      {
        "supports": [{"source": "North 1990 p.94", "quote": "...", "relevance": 0.87}],
        "contradicts": [{"source": "Olson 1982 ch.3", "quote": "...", "relevance": 0.72}],
        "_failed": False,
      }
    """
```

---

## 4. 关键约束 (必须坚守)

1. **18-ADR 边界**: 政治派的 RAG 不可返回任何**经济方向预测 / 价格目标 / 配置建议**类语料。如果原文里有 ("therefore gold will rise") 也要剔除
2. **19-ADR vintage 一票否决**: 任何 `source_publish_date > as_of` 的语料禁止返回
3. **静默降级**: 跟现有 `rag.is_enabled()` 一致, RAG 不可用时返回 `None`, 政治派照常裸跑
4. **开关复用**: 用同一个 `HINDCAST_USE_RAG=1` 环境变量, 不要新增

---

## 5. 我们不要求的事

- ❌ **不要急** — 19-ADR vintage 修复完成前不动手, 也不要被这个 P2 拖慢主线
- ❌ **不要"丰富"政治派 prompt** — 你们做 RAG 检索, prompt 工程是我们这边的事
- ❌ **不要预热启动这两个服务** — 跟 [[factual_rag_service_not_autostart]] 记忆一致, 不自启
- ❌ **不要为这个新写一份 DAG** — 政治派不进 causal_dag, 它的"因果"是制度→经济传导, 不是变量→变量

---

## 6. 我们这边接下来会做的事 (不依赖你们)

1. 前端 `ForecastResult` 顶部加 🌍 政治简报折叠卡 (展示 key_events + ongoing_structural + reasoning + what_could_be_wrong + 翻盘账本)
2. 加单测红线: 政治派 schema **不含** `verdict / range_pct / range_bps / confidence` 字段 — 防止以后被人改回投票
3. 沉淀 21-ADR-POLITICAL-ANALYST-AS-CONTEXT (含 +7pp 战绩 + 1 次"带歪 1971" 的诚实记录)

---

## 7. 一次往返就够 (建议回执内容)

- 接口签名你们觉得合理吗 / 想调?
- 语料这块, North/Acemoglu/Olson 你们手上已有多少? 缺的部分谁来补?
- 19-ADR vintage 修完的 ETA (大概就行, 不催)
- 是否需要我们额外提供 8 anchor 各自"理想的政治简报"做评测集 (帮你们 RAG 召回质量打分)

收到, 不催, 等你们手头工作收尾。

— Hindcast
