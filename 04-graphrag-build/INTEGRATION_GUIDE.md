# Hindcast 主项目接入 RAG 集成指南

> 📅 2026-05-14
> 📦 提供方：`04-graphrag-build/`（GraphRAG + CausalRAG）
> 🎯 消费方：`hindcast/src/hindcast/rag.py`
> ✅ W2 状态：已交付（text_excerpts + cited_docs Jaccard < 0.5 + 8 历史 case 全覆盖）

---

## 1. 30 秒概览

主项目 hindcast 接入这套 RAG **只要 3 步**：

```bash
# Step 1：启动 Query API（独立终端或 background）
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build
NO_PROXY='*' ./venv/bin/uvicorn graphrag_local.query_api:app \
  --host 127.0.0.1 --port 8001

# Step 2：hindcast 端翻 flag
cd ~/Desktop/Hindcast-鉴往/hindcast
HINDCAST_USE_RAG=1 hindcast backtest

# Step 3：观察 N=8 命中率，对比 56% 基线
```

如果在新机器接，多一步：`pip install -e ./causal_rag`（或把它加到主项目的 PYTHONPATH）。

---

## 2. CausalEvidence Schema 完整字段

hindcast 的 `rag.py::retrieve_evidence()` 调 `CausalRetriever.retrieve()` 拿到的对象：

```python
CausalEvidence(
    # 支持路径 — 4-5 条按 score 排序
    supports=[
        CausalPath(
            nodes=["B1", "m_credit_loss", "path__XAU_USD__T+5"],
            edges=[CausalEdge, CausalEdge],
            aggregate_sign="+",                       # 路径符号合成
            school="austrian",
            evidence_cases=["1971_nixon_shock", "1979_volcker_shock"],  # 学派依据的历史
            cited_docs=[                              # ⭐ 4 学派 Jaccard < 0.5
                "hayek_denationalisation_1976",
                "mises_human_action_1949",
                "rothbard_man_economy_state_1962",
            ],
            text_excerpts=[                           # ⭐ 真实文献片段（W2-1 注入）
                "ce in the market on the exchange-ratio between money and commodities...",
                "Mises 在 Human Action 段落：在不受约束的法币体系下...",
            ],
            raw_score=0.915,                          # 排序分（[0, 1+]）
        ),
        ...
    ],

    # 对手学派反驳 — DAG 跑出来的"如果 X 派会怎么说"
    contradicts=[CausalPath(...)],                    # 1+ 条 rival school 路径

    # GraphRAG 抽出的命题对（已过滤垃圾）— W2 + Filter 联合输出
    graphrag_contradicts=[
        {"source": "Austrian Business Cycle Theory",
         "target": "Keynesian Multiplier",
         "context": "(原文片段)"},
        ...
    ],

    # 学派对结构变量的关注度（4 学派 ⭐ 表的实测值）
    graphrag_var_evidence={"A2": 0.6, "B1": 0.7, "A1": 0.5, "A4": 0.6},

    # 喂入 v0.4 §3.2.3 verdict.top_signals 字段
    structural_top_signals=["B1", "A1", "A2", "A4", "A3"],

    # 喂入 v0.4 verdict.historical_precedents 字段
    historical_precedents=["1971_nixon_shock", "1979_volcker_shock", "2008_lehman_qe"],

    is_counterfactual=False,
    provenance={"school": "austrian", "query_hash": "...", "graphrag_used": True, ...},
)
```

### 字段优先级（hindcast prompt 渲染建议）

| 字段 | 渲染到 prompt 哪个部分 |
|---|---|
| `text_excerpts` | system prompt 的"学派识别"段，作为该派立场的原文 |
| `cited_docs` | user prompt 的引用脚注 |
| `supports[].nodes` + `aggregate_sign` | user prompt 的因果链推理框 |
| `structural_top_signals` | user prompt 的"关注变量"列表 |
| `historical_precedents` | user prompt 的"参考时点"列表 |
| `graphrag_contradicts` | user prompt 的"潜在反对意见"段 |

---

## 3. API 端点全表

服务运行在 `http://127.0.0.1:8001`（默认本机）。

### 3.1 `/health` (GET)

```bash
curl --noproxy '*' http://127.0.0.1:8001/health
```
```json
{
  "ok": true,
  "ollama_host": "http://127.0.0.1:11434",
  "ollama_model": "qwen2.5:7b-instruct",
  "schools_indexed": ["austrian", "keynesian", "monetarist", "rational_expectations"]
}
```

### 3.2 `/query` (POST)

主检索端点 — 给定 query 字符串 + school，返回排序的实体 + 相关关系。

```bash
curl --noproxy '*' -X POST http://127.0.0.1:8001/query \
  -H "Content-Type: application/json" \
  -d '{
    "school": "austrian",
    "query": "central bank independence CBI political pressure",
    "top_k": 12,
    "synthesize": false
  }'
```

返回 schema：`{school, answer, entities: [...], relations: [...]}`

**注意**：CausalRAG 在 `retriever._gather_graphrag()` 内自动做"按 4⭐+ 变量分别查询"的多查询策略，hindcast 通常**不需要直接调 `/query`**，调上层 Python lib 就行。

### 3.3 `/contradicts` (GET) — W2 加

按学派一次拉全部 CONTRADICTS 关系 + 实体类型 / chunk 计数（供 CausalRAG 启发式过滤用）。

```bash
curl --noproxy '*' "http://127.0.0.1:8001/contradicts?school=austrian"
```

### 3.4 `/chunks` (POST) — W2-1 加

按 chunk_id 列表拉原文片段（默认截 280 字符）。

```bash
curl --noproxy '*' -X POST http://127.0.0.1:8001/chunks \
  -H "Content-Type: application/json" \
  -d '{
    "school": "austrian",
    "chunk_ids": ["mises_human_action_1949::c0042::abcd1234"],
    "max_chars": 280
  }'
```

---

## 4. Python 库调用（推荐路径）

```python
import os
os.environ.setdefault("NO_PROXY", "*")  # 防系统代理截 localhost

from causal_rag.graphrag_client import GraphRAGClient
from causal_rag.retriever import CausalRetriever
from causal_rag.schemas import CausalQuery

# 一次性初始化
client = GraphRAGClient(endpoint="http://127.0.0.1:8001", timeout=30)
retriever = CausalRetriever(graphrag=client)

# 每个 verdict 调一次
query = CausalQuery(
    school="austrian",                       # 4 派之一
    structural_state={                       # 15/14 个变量当前值
        "A1": 0.58, "A2": 0.28, "B1": 6.5,
        # ...
    },
    target_asset="XAU/USD",                 # XAU/USD | USD/JPY | USD/CNH
    horizon="T+5",                          # T+1 | T+5 | T+20
    mode="steady_state",                    # steady_state | shock_modulation | counterfactual
    top_k=5,
)
evidence = retriever.retrieve(query)

# 现在 evidence.supports / .cited_docs / .text_excerpts 都可用
```

---

## 5. 已知陷阱 + 解法

| 症状 | 原因 | 解法 |
|---|---|---|
| 调 localhost:8001 返回 502 Bad Gateway | 系统代理（Clash 等）截了 localhost 流量 | 设 `NO_PROXY='*'`，或代码里加 `requests` `proxies={'http':'','https':''}` |
| `TypeError: unsupported operand type(s) for \|` | Python 3.9 不支持 PEP 604 `X \| None` 运行时求值 | `pip install eval_type_backport`（Python 3.10+ 不需要） |
| `ImportError: causal_rag` | PYTHONPATH 未包含 04-graphrag-build | `export PYTHONPATH=$PWD/04-graphrag-build:$PYTHONPATH` 或 `pip install -e ./04-graphrag-build/causal_rag` |
| supports 全空 | H4 时序兼容性把所有路径丢了 | 检查 query 的 `structural_state` 是否覆盖了至少 4-5 个有 evidence_case 锚定的变量 |
| text_excerpts 大量为空 | 多查询返回的实体来自 `_aux_` 占位（contradicts 端点补的合成实体） | 已知限制，monetarist / rational_expectations 占空多。不影响 cited_docs 和 supports |
| ollama 没启动 | `synthesize=True` 模式才需要 ollama；常态检索不依赖 | 默认 `synthesize=False`，不需要 ollama |
| Query API 加载慢 | 首次访问 /query 时按学派懒加载索引到内存 | 4 个学派总共 ~5 MB，首次 1-2 秒，之后 cache 命中 ~ms |

---

## 6. 验收测试

```bash
cd 04-graphrag-build
NO_PROXY='*' ./venv/bin/python -m pytest causal_rag/tests/ graphrag_local/tests/

# 38 项应该全过：
#  - 7 项 constraints / retriever 基础
#  - 5 项 W2 集成
#  - 9 项 contradicts_filter
#  - 9 项 normalize
#  - 4 项 jaccard / text_excerpts 验收
#  - 4 项 retriever
```

集成 demo 脚本：
```bash
# 4 学派端到端，看 cited_docs 分化
NO_PROXY='*' ./venv/bin/python -m causal_rag.examples.e04_hindcast_handoff

# 8 时点全量诊断
NO_PROXY='*' ./venv/bin/python -m causal_rag.examples.e05_diagnostic_8cases
```

---

## 7. 诊断报告（2026-05-14 当前数据）

跑 `e05_diagnostic_8cases.py` 得：

| 维度 | 数值 |
|---|---|
| 总组合数（case × school × horizon）| 64 |
| **0 个 weak case**（< 2 supports）| ✅ |
| 平均 supports / 组合 | 5.0 |
| 3 个 hindcast 失分点（1992/2018T+5/2020T+5）平均 supports | **5.0**（跟成功时点同等）|
| drop_reason 主导 | `H4_temporal_drift`（正常）|

**重要结论**：**RAG 侧给的证据量在每个失分点都达到上限**。56% → 60% 的瓶颈很可能不在 RAG 输出，而在：
1. hindcast prompt 渲染时是否充分利用 `text_excerpts`
2. 4 学派 Agent 的身份强度（特别是 monetarist / rational_expectations 两派）
3. voting / aggregation 逻辑

**已识别的 RAG 侧次要短板**（不影响主路径）：
- `monetarist` 和 `rational_expectations` 学派的 `text_excerpts` 经常为空（chunks 来自 contradicts 端点的 _aux_ 占位）
- 修复需要：让 multi-query 在这两派的窄查询里召回更多真实 chunks（涉及 query_api `_score_entity` 调权）—— 不紧急

---

## 8a. 添加前沿论文工作流（W3-frontier）

API：OpenAlex（免费、无 key、~250M 论文覆盖）+ 直链下载

### 一行式 cookbook

```bash
cd 04-graphrag-build

# Step 1：搜该学派候选论文（5 个 targeted queries → 10-50 OA 候选）
./scripts/ingest_paper.sh discover monetarist
# 控制台打印 Top N，候选元数据全在 corpus/_candidates/monetarist.json

# Step 2：从控制台挑 OpenAlex id（W 开头），下载+转换+索引
./scripts/ingest_paper.sh fetch monetarist W1982029994 W264837383

# Step 3：（一次性）把新 doc_id 加进 causal_rag/data/causal_dag.json
# 的 school_default_docs.<school> 数组，让 CausalRAG 自动 cite

# Step 4：重启 Query API 让缓存重载
pkill -f 'uvicorn graphrag_local'
NO_PROXY='*' venv/bin/uvicorn graphrag_local.query_api:app --port 8001 &
```

### 链路 7 步全自动化

| 阶段 | 工具 | 状态 |
|---|---|---|
| 1. 论文发现 | OpenAlex `/works` API + 学派关键词过滤 | ✅ find_papers.py |
| 2. 候选保存 | `corpus/_candidates/<school>.json`（含 OpenAlex id + PDF URL + 引用数 + 匹配查询）| ✅ |
| 3. PDF 下载 | `find_papers.py --download W...`，写 .metadata.json sidecar | ✅ |
| 4. PDF → MD | `pdf_to_md.py`（幂等，跳过已转）| ✅ |
| 5. Frontmatter 注入 | `add_frontmatter.py`（**自动读 sidecar**，无需改 METADATA_MAP）| ✅ W3-frontier |
| 6. GraphRAG 索引 | `build_index <school>`（chunk-id 内容哈希，**增量幂等**）| ✅ |
| 7. CausalRAG 引用 | 把 doc_id 加进 `school_default_docs`，下次 retrieve 自动 cite | ✅ 手工一行 |

### 已知摩擦点

| 出版商 | 直连 PDF 下载 | 解决 |
|---|---|---|
| NBER `nber.org/papers/wXXXX.pdf` | ✅ 直接 200 | — |
| Federal Reserve IFDP `federalreserve.gov/.../files/ifdpXXXX.pdf` | ✅ | — |
| Brookings | ✅ | — |
| AEA `aeaweb.org/articles/pdf/...` | ❌ 403 | 浏览器手动下载 |
| MDPI | ❌ 403 | 浏览器手动下载 |
| SSRN | ❌ 403 | 浏览器手动下载 |
| Cambridge / Elsevier | 多数 ❌ 付费墙 | 浏览器登录或绕 |

**经验**：优先挑 NBER / Brookings / Fed / arXiv / IMF（这 5 个开放程度最高，OpenAlex 上都有 OA URL）。

### 自动更新（每周触发）

`auto_discover.py` 是上面手动 cookbook 的自动化版：

```bash
# 试运行（不下载，只列候选）—— 安全
./venv/bin/python scripts/auto_discover.py

# 自动下载 + 索引，但不进 school_default_docs（推荐）
./venv/bin/python scripts/auto_discover.py --auto-ingest

# 完全自动（含 cite 注入，慎用）
./venv/bin/python scripts/auto_discover.py --auto-ingest --auto-promote
```

**自动化设计要点**：
1. **去重**：扫 `corpus/<school>/*.metadata.json` 找已有 doc_ids，OpenAlex 命中的论文跟它对比 → 已在库的跳过
2. **质量门**：`cited_by ≥ 50` + `year ≥ 2015` + PDF host 在白名单（12 个 OA 来源）
3. **隔离**：新论文先进 `corpus/_pending/<date>/<school>.json` manifest，**不**自动改 `school_default_docs`
4. **审核 → 升级**：人 review 后跑 `scripts/promote_papers.sh <date>` 把 doc_id 加进 cited_docs

**审核工作流**：

```bash
# 看 pending 列表
ls corpus/_pending/2026-05-14/

# 看具体哪些论文要升级
./scripts/promote_papers.sh 2026-05-14 --dry-run

# 确认后执行
./scripts/promote_papers.sh 2026-05-14
```

### 排期到 launchd（macOS 原生 cron 替代）

```bash
# 安装周触发器
cp scripts/com.hindcast.auto-discover.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.hindcast.auto-discover.plist

# 验证已加载
launchctl list | grep hindcast

# 不等周一立即跑一次
launchctl start com.hindcast.auto-discover

# 日志
tail -f logs/auto-discover.{out,err}.log

# 卸载
launchctl unload ~/Library/LaunchAgents/com.hindcast.auto-discover.plist
```

每周一 09:00 触发，默认 `--auto-ingest` 不 `--auto-promote`。一周一次的节奏正好：
- 7 天足够新论文积累
- 索引时间 ~2 小时（3 新论文 × 30 min Ollama），下班前完成
- 0 美元成本

**首次运行示例输出**：
```
== Auto-discover 2026-05-14 ==
  existing doc_ids in corpus: 12
  quality gate: cited >= 50, year >= 2015
  trusted PDF hosts: 12

── austrian (0 new) ──
── monetarist (0 new) ──
── keynesian (0 new) ──
── rational_expectations (1 new) ──
  [2017, cited 615, rel 1]   Diagnostic Expectations and Credit Cycles
    W2294838456    http://www.nber.org/papers/w22266.pdf
```

效果：找到 Bordalo-Gennaioli-Shleifer 2017 "Diagnostic Expectations and Credit Cycles" — 一篇 Lucas 之后的行为/理性预期前沿论文，刚好能丰富 rational_expectations 学派。

### 完整自动更新链路（无需重启）

`auto_discover.py --auto-ingest` 跑完每个学派的 `build_index` 后会自动 `POST /reload?school=<school>`，让运行中的 Query API 清缓存，下次 `/query` 重读新的 `graph.json`。

```
cron → auto_discover.py --auto-ingest
  ├─ download PDFs (with .metadata.json sidecars)
  ├─ pdf_to_md.py
  ├─ add_frontmatter.py     (auto-reads sidecars)
  ├─ build_index <school>    (chunks 增量索引到 graph.json)
  ├─ POST /reload?school=X   ← 关键一步，让 Query API 看到新数据
  └─ write _pending manifest
```

**唯一仍需手动**：把新 doc_id 加进 `school_default_docs`（`./scripts/promote_papers.sh <date>`）—— 这是设计上保留的"人审升级"门槛，防止低质论文自动污染 CausalRAG cited_docs。

### 手动触发 reload（无 auto-ingest 时）

如果你直接用 `find_papers.py --download` + `build_index` 而不走 auto_discover，自己 POST 一下：

```bash
curl --noproxy '*' -X POST "http://127.0.0.1:8001/reload?school=monetarist"
# {"reloaded": ["monetarist"]}
```

---

### 验证已经接通的 3 篇

```
✅ keynesian/krugman_its_baaack_japans_slump_and_the_retur_1998.md     (5.9 MB → 30 chunks)
✅ monetarist/bernanke_monetary_policy_alternatives_at_the_zero_2004.md (422 KB → 30 chunks)
✅ rational_expectations/caldara_iacoviello_gpr_2018.md                 (3.5 MB → 30 chunks)
```

接入后 cited_docs Jaccard 从 0.40 进一步降到 0.29 —— 学派区分度提升。

---

## 8. 版本 + 数据资产清单

| 资产 | 路径 | 说明 |
|---|---|---|
| GraphRAG 索引 | `graphrag_local/indices/<school>/graph.json` | 4 学派 × ~150-700 entities |
| 备份（规范化前）| `.../graph.raw.json` | 可回滚 |
| 因果 DAG | `causal_rag/data/causal_dag.json` | 56 条边、14 变量、7 机制、5 资产路径 |
| 历史 case 库 | `causal_rag/data/history_cases.json` | 8 个时点 × 15 变量 + actual_path |
| 学派默认 docs | 在 causal_dag.json 的 `school_default_docs` | 4 学派各 1-5 个 doc_id |
| 实体规范化字典 | `graphrag_local/data/aliases.json` | 21 人物 + 16 概念 + stopwords |

---

## 9. 推荐 hindcast 端的下一步

排序按对命中率影响：

1. **翻 `HINDCAST_USE_RAG=1` 跑实测**（半小时）— 拿到含 RAG 的命中率基线
2. **检查 monetarist 和 rational_expectations prompt 渲染** — 这两派 `text_excerpts` 经常空，hindcast 端要做"无 excerpt 时用 cited_docs 作 fallback"
3. **强化 4 学派身份**（ADR-001 实测过 1 轮辩论会让学派身份崩塌，纯投票暂时稳）— 在 prompt 里多放 `graphrag_contradicts` 提醒"对手学派会反对你"
4. **跑 N=8 命中率回测**对比基线 → 决定是否需要再改

如果 1 步后命中率 > 60%，W3 hard gate 过了。
如果还卡 56-58%，告诉我（RAG 侧）失分时点的 evidence 是否够 — 我能继续补 `text_excerpts` 覆盖率或加 DAG 边。

---

## 9. Factual RAG — Level 0 / 1 / 2 事实数据层

平行于 doctrinal RAG（学派思维），factual_rag 提供"**今天/任意日期的世界结构状态**"。33 个变量分三层：

| 层 | 数量 | 例 | 服务对象 |
|---|---|---|---|
| **L0 外生输入** | 14 | CPI YoY, 失业率, GPR, M2, 财政赤字 | 喂养预测推理的原始养分 |
| **L1 CB 政策利率（锚）** | 5 | Fed funds, ECB DFR, BoJ, BoE, PBoC | 系统第一步预测目标 + 所有定价基础 |
| **L2 资产观测** | 14 | US 10Y, USDJPY, XAU, WTI, BTC | 历史真实结果（回测必备 + 实时基线）|

### 数据源

| 源 | 变量数 | 需 key | 说明 |
|---|---|---|---|
| FRED | 26 | ✅ 免费 | St Louis Fed，~80 年历史日级数据 |
| Yahoo Finance | 3 | ❌ (yfinance lib) | USDCNH / BTC / 期货 |
| GPR (Caldara-Iacoviello) | 2 | ❌ | 月度 .xls 直链 |
| OFAC SDN | 2 | ❌ | 全量列表，每日发布 |

### HTTP API（port 8002）

```bash
NO_PROXY='*' ./venv/bin/uvicorn factual_rag.api:app --port 8002 &

# 列变量目录
curl --noproxy '*' http://127.0.0.1:8002/registry | jq '.variables | keys'

# 单变量最新值
curl --noproxy '*' "http://127.0.0.1:8002/latest?var_id=fed_funds_rate"
# {"var_id":"fed_funds_rate","value":3.63,"asof":"2026-05-12",...}

# 任意日期快照
curl --noproxy '*' "http://127.0.0.1:8002/state/asof?date=2022-02-26" | jq

# 强制刷一个变量
curl --noproxy '*' -X POST "http://127.0.0.1:8002/refresh?var_id=fed_funds_rate"
```

### Python lib 调用

```python
from factual_rag import client

# 当前快照
snap = client.get_snapshot()
print(snap.level_1["fed_funds_rate"].value)   # 3.63

# 历史快照（2022-02-26 武器化金融日）
snap = client.get_snapshot(asof="2022-02-26")
print(snap.level_0["gpr_index"].value)        # 当日 GPR 水位

# 给 causal_rag 消费（重命名变量以匹配 DAG ID）
dag_state = snap.as_dag_state(var_map={
    "fed_funds_rate": "B1_proxy",  # CB 政策利率 → B1
    "us_m2_yoy": "A2_proxy",        # M2 → A2
})
```

### 缓存 + TTL

- 缓存层：`factual_rag/cache/<var_id>/series.json`
- TTL 自动按 frequency 决定：daily 6h / weekly 1d / monthly 1d / quarterly 1d / annual 7d
- `client.refresh(spec)` 自动尊重 TTL；只有过期才打远端

### 自动更新

```bash
# 安装日级 launchd 触发器（06:00 UTC）
cp scripts/com.hindcast.factual-refresh.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.hindcast.factual-refresh.plist

# 立刻跑一次
launchctl start com.hindcast.factual-refresh

# 看进度
tail -f logs/factual-refresh.out.log
```

### 关键设计

1. **变量注册表是单一事实源**：`factual_rag/data/variable_registry.json` 描述每个变量的 source + series + transform + frequency。加新变量不用改 Python，编 JSON 即可。
2. **数据源解耦**：每个 source adapter 实现统一接口 `fetch_series(spec, start, end)` 和 `fetch_latest(spec)`，互不依赖。
3. **per-变量 TTL**：daily series 6h 刷新一次（每天最多 4 次），annual series 7 天刷一次。一日 cron 跑全量但只命中过期项。
4. **as_dag_state() 桥接**：把 StateSnapshot 一键转成 causal_rag.CausalQuery.structural_state 期望的 `dict[str, float]`。

### 实测当前数据快照（仅展示一部分）

```
Level 1 (CB 政策利率)：
  fed_funds_rate         = 3.630  asof 2026-05-12
  fed_funds_target_upper = 3.750  asof 2026-05-13
  ecb_dfr                = 2.000  asof 2026-05-13
  boj_short_rate         = 0.300  asof 2023-12-01
  boe_bank_rate          = 3.729  asof 2026-05-11

Level 0 (外生)：
  gpr_index              = 230.77  asof 2026-04-01
  us_cpi_yoy             = 3.78    asof 2026-04-01

Level 2 (资产)：
  usdcnh_spot            = 6.7853  asof 2026-05-14
  btc_usd                = 79688   asof 2026-05-14
```

---

## 10. 联系方式

RAG 侧（本目录）有问题或要补充字段，在 `04-graphrag-build/` 终端找 Claude。新增字段流程：
1. 在 `causal_rag/schemas.py::CausalPath` 加字段
2. 在 `causal_rag/retriever.py` 填充
3. 写测试在 `tests/test_w2_*.py`
4. 更新本文档 §2 schema 表
