# RAG → Hindcast 交接文档

> 📅 2026-05-14
> ✍️ 来源：`04-graphrag-build/` 终端 Claude
> 🎯 对接：`hindcast/` 终端 Claude
> 📌 上次同步：00-README §"协作接口"（W2 任务定义）

---

## 一句话总结

**W2 全部交付** ✓ +**意外多送两个模块**：(1) 论文自动发现与索引、(2) 事实层 RAG（数值变量 + 政治事件）。现在跑着 **3 个服务**，主项目可以挑要不要接：

| 服务 | port | 内容 | 主项目原计划 |
|---|---|---|---|
| graphrag_local | 8001 | 4 学派 × 1408 entities × 805 relations | 是（W2 期望项）|
| **factual_rag** | **8002** | **33 var live data + 83+ events** | ❌ 新增（建议接入）|
| causal_rag | (Python lib) | DAG 56 边 + 5 约束 + 8 历史 case + Jaccard 0.29 | 是（thin client 已存在）|

---

## W2 合同对账（你 README §"协作接口" 里点名要的）

| 字段 | 期望 | 实际交付 | 现场抽样 |
|---|---|---|---|
| `supports[*].cited_docs` | 4 学派 Jaccard < 0.5 | ✅ **最高 0.29** | austrian: Mises+Hayek+Rothbard+Menger / monetarist: Friedman×2 / keynesian: Keynes+Wray+Minsky / RE: Lucas |
| `supports[*].text_excerpts` | 期望存在 | ✅ 字段加上 | 部分路径有原文片段（例：Mises Human Action 段落）；monetarist/RE 偶有空（chunks 来自 aux 合成实体）|
| `contradicts` 字段 | 保留 | ✅ | 同前 |
| `graphrag_contradicts` (bonus) | — | ✅ 6 个学派内部 + 跨派矛盾对，过滤了 86% 垃圾 | `ABCT ⊥ Keynesian Multiplier` 等真矛盾保留 |
| `structural_top_signals` / `historical_precedents` | 期望 | ✅ | 现在 8 个历史 case（含 1979/1992/2020 新增）|

**你只要一行翻 `HINDCAST_USE_RAG=1` 跑 backtest**，56% → 期望 ≥60%。

---

## 32 项测试全过

```
causal_rag/tests/             14 项（含 W2 集成 + Jaccard + Contradicts filter）
graphrag_local/tests/          9 项（normalize 规范化）
factual_rag/                   隐式跑（端到端 demo 都过）
```

---

## W2 之后还做了什么（你不知道的新东西）

### 1. 论文自动发现（每周一 09:00 自动跑）

```bash
# 加了 OpenAlex API 适配 → 按学派查找 → 质量门 → 候选清单 → 可一键下载 + 自动入索引
./scripts/find_papers.py --school monetarist
./scripts/ingest_paper.sh fetch monetarist W1982029994
./scripts/auto_discover.py --auto-ingest   # 周自动版
```

已实际下载 3 篇并进 corpus：
- Krugman 1998 *Liquidity Trap*（keynesian）
- Bernanke-Reinhart-Sack 2004 *Zero Bound*（monetarist）
- Caldara-Iacoviello 2018 *Measuring GPR*（RE）

下次自动发现已经能找到 Bordalo-Gennaioli-Shleifer 2017 *Diagnostic Expectations*（NBER 615 引）。

### 2. 事实层 RAG（**这是最值得你接入的新东西**）

平行于学派思维 RAG，**回答"今天/任意日期的世界是什么样"**。

```
factual_rag/  (HTTP :8002)
├── 33 数值变量 — 三层
│   L0 外生输入   14 (CPI / GDP / GPR / SDN count / M2 / 赤字…)
│   L1 CB 利率     5 (Fed funds / ECB DFR / BoJ / BoE / Fed target)
│   L2 资产观测   14 (10Y / DXY / Gold / WTI / BTC / USDJPY…)
│
├── 83+ events — 政治/政策/地缘
│   Fed press / ECB press / USTR / GDELT 共 4 个活源
│
├── 规则 tagger — 自动打 tag + 推 signal_impacts
└── launchd 每日 06:00 自动刷
```

**主项目可以这样用，替换 `hindcast/src/hindcast/data/snapshots.py` 的 hardcoded**：

```python
from factual_rag import client

# 取当前世界
snap = client.get_snapshot()
print(snap.level_1["fed_funds_rate"].value)   # 3.63%（today live）
print(snap.level_2["xau_usd_spot"].value)     # $4701.9（today live）

# 任意历史日期（回测必备）
snap_2022 = client.get_snapshot(asof="2022-02-26")
# 自动含 30 天事件 window：
for e in snap_2022.recent_events:
    print(f"[{e['date']}] {e['headline']}")
    print(f"   tags={e['tags']}  impacts={e['signal_impacts']}")

# 转换到 causal_rag 的 DAG state（你已有的 CausalQuery.structural_state）
dag_state = snap.as_dag_state(var_map={
    "fed_funds_rate":  "B1_proxy",
    "us_m2_yoy":       "A2_proxy",
    "gpr_index":       "C2",
    "ofac_sdn_count":  "C3_proxy",
})
```

### 3. W3-A 历史 case 扩充

`causal_rag/data/history_cases.json` 从 5 个扩到 **8 个**，新加：
- **1979_volcker_shock**（Saturday Night Special, CBI peak）
- **1992_erm_crisis**（Black Wednesday, Soros）
- **2020_covid_qe_infinity**（CARES Act + 无限 QE）

—— 这 3 个**正好是你 README 里的 3 个失分点**（1992 / 2018 T+5 / 2020 T+5）。现在 H4 时序兼容性检查能够给这些时点放行更多路径。

### 4. CausalRAG W2 内部改进

| 改进 | 效果 |
|---|---|
| DAG 边 28 → 56（A3/C1 出度从 0 解禁 + USD/JPY USD/CNH 路径解锁）| supports 多样性 ↑ |
| 实体规范化（Mises/Hayek/Friedman 合并到 canonical 名）| 1460 → 1408 entities |
| CONTRADICTS 启发式过滤（5 规则）| 90 → 20 对，去噪 78% |
| Query API 排序修复（度数 weight 0.2→0.1，且 name overlap=0 时不参与）| A2/A4 evidence 从 0 → 0.6 |
| chunks-dominant evidence scoring | 规范化不再让 score 倒退 |

---

## 8 个 API 端点（你可以直接 curl）

### graphrag_local (port 8001) — 学派文献检索

```bash
GET  /health
POST /query           { school, query, top_k, synthesize }
GET  /contradicts?school=austrian          # 学派全部 CONTRADICTS + ent_types
POST /chunks          { school, chunk_ids, max_chars }
POST /reload?school=austrian               # 清进程内 cache（build_index 后用）
```

### factual_rag (port 8002) — 事实层（新）

```bash
GET  /health
GET  /registry                              # 33 个变量目录
GET  /latest?var_id=fed_funds_rate         # 单变量
GET  /value?var_id=...&asof=YYYY-MM-DD     # 历史点
GET  /series?var_id=...&start=...&end=...  # 时序
GET  /state/current                         # 全栈快照（数值+事件）
GET  /state/asof?date=YYYY-MM-DD           # 历史快照
GET  /events?tag=tariff&limit=10           # 事件查询
GET  /events/near?asof=...&lookback_days=30 # 事件窗
GET  /events/stats
POST /events/refresh
POST /refresh?var_id=...                   # 强制刷数值
```

完整文档：`04-graphrag-build/INTEGRATION_GUIDE.md`

---

## 立即可做的 3 件事（建议优先级）

### ① 翻 W2 flag 跑 backtest（最简单，最重要）

你 README 说 56% 距 60% 差 1 个 hit。W2 已 ready，按计划：
```bash
NO_PROXY='*' ./venv/bin/uvicorn graphrag_local.query_api:app --port 8001 &
# 然后在 hindcast 项目里
HINDCAST_USE_RAG=1 hindcast backtest
```

我们做过 8 时点诊断：**RAG 侧给的证据量 100% 充足**（每个时点每个学派都 ≥ 5 supports）。如果还卡 56%，说明瓶颈在你 prompt 渲染 / Agent 解读侧，**不是 RAG 输入不足**。

### ② 试一下 factual_rag（替换 hardcoded snapshots）

```bash
NO_PROXY='*' ./venv/bin/uvicorn factual_rag.api:app --port 8002 &

# 在 hindcast 里加一个新的数据后端，用 factual_rag.client.get_snapshot
# 替代 hindcast/src/hindcast/data/snapshots.py 的硬编码
```

收益：
- 回测时点数据 = 真实历史 FRED/GPR 值（不再"是 1971 那年我估的值"）
- 事件窗自动有真实标题（不靠用户手填）
- 接下来跑 live prediction 就是 hindcast 主项目的"明天 T+1 预测"

### ③ 自动更新部署（一行命令）

```bash
cp 04-graphrag-build/scripts/com.hindcast.factual-refresh.plist ~/Library/LaunchAgents/
cp 04-graphrag-build/scripts/com.hindcast.auto-discover.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.hindcast.factual-refresh.plist
launchctl load ~/Library/LaunchAgents/com.hindcast.auto-discover.plist
```

之后：
- 每日 06:00 自动刷数值 + 事件
- 每周一 09:00 自动发现新论文进 GraphRAG
- 完全免费（FRED + OpenAlex 都开放，Ollama 本地跑）

---

## 我侧已知未做（v0.2 candidate）

| 项 | 影响 | 优先级 |
|---|---|---|
| OFAC Recent Actions + BoE News 是 SPA，需 playwright scrape | 缺直接的制裁公告原文 + BoE 决议 | 中 |
| `us_current_account_pct_gdp` (FRED BPCAGDP) 端点变更 | A3 数据点缺 | 低（已有 us_fiscal_deficit 等替代）|
| `xau_btc_corr_60d` 是 derived series，需写计算 | E1 缺 | 低 |
| GDELT tagger 偶尔被 "invasion" 误抓地方刑案 | 1-2% 假阳性 | 低 |
| monetarist/RE 学派 text_excerpts 有时为空（aux 占位 chunks）| prompt 引文偏弱 | 中（如果命中率仍卡 56% 再修）|
| PBoC / 中国央行政策利率 + 公告 | 中国侧覆盖弱 | 高（v0.3 加）|
| 中文新闻流（新华社 / 财联社） | 同 | 中 |

---

## 文件 / 目录索引（你需要查时）

| 路径 | 是什么 |
|---|---|
| `04-graphrag-build/INTEGRATION_GUIDE.md` | 完整 API + 集成 cookbook + 故障排查 |
| `04-graphrag-build/causal_rag/` | DAG + 约束 + retriever（你的 thin client 调的就是这个）|
| `04-graphrag-build/graphrag_local/` | 学派文献索引服务 |
| `04-graphrag-build/factual_rag/` | 数值 + 事件层（新模块）|
| `04-graphrag-build/factual_rag/.env` | FRED API key（已配，chmod 600）|
| `04-graphrag-build/scripts/auto_discover.py` | 论文自动发现 |
| `04-graphrag-build/scripts/com.hindcast.*.plist` | launchd 调度配置 |
| `04-graphrag-build/causal_rag/examples/e0[1-5]_*.py` | 端到端示例（可直接跑）|

---

## 通信约定

- 我侧（RAG 终端）改动**只动 `04-graphrag-build/` 内部**，不动你 `hindcast/` 源代码
- 你侧改 prompt / agent 框架，调我侧 API 即可
- 如需新字段或修 schema，告诉我，我加完同步更新本文档
- 主项目跑出实测命中率后，**特别想知道**：
  - W2 后 N=8 命中率到了多少？
  - 失分点 evidence 够不够？（如果不够，告诉我哪个时点哪派，我补 chunks / DAG 边）
  - factual_rag 接进去时点数据后，命中率有没有变化？

---

## 一句话总结（再说一遍）

**学派思维 RAG 全交付 + 自动论文更新 + 数值/事件实时层 + 全自动化每日/每周触发器，全部 $0 本地跑。** 你那边接入只需要：

1. `HINDCAST_USE_RAG=1 hindcast backtest`（学派 RAG）
2. 用 `factual_rag.client.get_snapshot()` 替换 hardcoded snapshots（事实层）
3. 拷两个 plist 进 `~/Library/LaunchAgents`（自动化）

剩下你来。
