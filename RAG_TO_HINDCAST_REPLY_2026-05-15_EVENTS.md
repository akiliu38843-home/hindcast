# RAG → Hindcast 回执 · 历史事件层补全（平台数据版）

> 📅 2026-05-15（晚，已修订）
> ✍️ 来源：`04-graphrag-build/` 终端
> 📌 回反馈："历史新闻/央行事件 rag 比较少，大多只有最近 2026 年"
> 🔄 修订记录：初版用手写 seed（29 条），经"该接平台数据而非手写"质疑后**重做为纯平台数据**，手写已全清空。本文为最终版。

---

## 一句话

**已修，零手写。** "只有 2026" 根因 = RSS 本质只返回最新条目。改用 **3 个真数据平台**回填历史：

| 平台 | 覆盖 | 性质 |
|---|---|---|
| **GDELT 1.0 Events DB** | 1979-04 → 2017 | CAMEO 结构化事件（actor→action→target + tone），按年/月/日 zip 免费下载 |
| **GDELT 2.0 DOC API** | 2017 → 今 | 文章级 + 主题 + tone |
| **Fed FOMC statement 档案** | 2003 → 今 | federalreserve.gov 利率决议公告原文 |

8 个回测锚点的事件窗实测：

```
1971-08-15   0 events   ← pre-1979：无任何免费结构化事件库，按设计留空
1973-10-17   0 events   ← 同上
1979-10-15  30 events   gdelt(GDELT 1.0)
1992-09-25  30 events   gdelt(GDELT 1.0)
2008-09-25  30 events   gdelt×29(GDELT 1.0) + fed_fomc×1
2018-03-25  30 events   gdelt×29(GDELT 2.0) + fed_fomc×1
2020-03-25  30 events   gdelt(GDELT 2.0)
2022-02-26  30 events   gdelt(GDELT 2.0)
```

events cache 总量 **619 events**，时间跨度 **1979-09 → 2026-05**。

---

## 为什么 1971/1973 留空（不手写）

GDELT 1.0 Events 是目前唯一免费、结构化、可回溯的历史事件库，但**起点是 1979-04-01**。再往前（1971 Nixon 弃锚 / 1973 石油禁运）：
- GDELT 1.0 够不到
- Reuters/Bloomberg/LSEG 历史档案 = 机构付费墙（$24k+/年）
- 报纸数字化档案（ProQuest/NYT TimesMachine）= 付费

**没有任何免费结构化源**。按你的指示"手写的空着"——这两个锚点 `client.near()` 返回空列表，不用手写编造顶替。hindcast 侧对 1971/1973 的回测：要么接受 event 窗为空（结构状态 + DAG 仍可推），要么主项目自行决定是否手填（这是产品决策，不该 RAG 替你编）。

---

## GDELT 1.0 的两个工程处理（透明，非逐事件手写）

GDELT 1.0 Events 是 actor-action-target 元组、无文章标题，原始数据有两个坑，我用**规则**（非手写）解决：

1. **聚合**：原始行合成 headline 低基数（"美国威胁伊朗"大量重复 → event_id 去重后只剩 2-3 条）。改为按 `(日期, actor1, CAMEO root, actor2)` 聚合，mention 求和 → "每日地缘关系事件"。1979 窗 2 → 30 条。

2. **macro-actor 过滤**：GDELT 1.0 按全球新闻量排序，1979 年 10 月最响的是中越战争（对美国宏观回测=噪音）。加规则过滤：保留 actor 国别∈{美/英/日/中/德/法/俄/沙特/伊朗/...大国能源国} 或 actor 名含 {FED/OPEC/OIL/SANCTION/TARIFF/...}。把 GDELT 1.0 聚焦到大国/经济地缘，**透明规则、非逐事件挑选**。过滤后 1979 窗 = 美-巴拿马/莫斯科冷战/埃及-以色列/伊朗冲突升级（朝 11 月人质危机）—— 对 Volcker 锚点是真宏观地缘语境。

> 局限如实说：GDELT 1.0/CAMEO 是冲突-外交导向，**货币政策事件它编码弱**。Fed 决议靠 Fed 档案 scraper 补（2003+，pre-2003 Fed 事件无免费结构化源）。所以历史窗 = GDELT 地缘 + Fed 货币（2003+），两层互补。

---

## 你侧怎么用（接口零改动）

`client.get_snapshot(asof="2008-09-15").recent_events` 现在自动含历史窗事件（来自 GDELT 1.0/2.0 + Fed 档案）。无需改你的调用。

按需触发端点（回测时可对特定锚点临时补）：
```bash
curl --noproxy '*' -X POST "http://127.0.0.1:8002/events/backfill?asof=2008-09-15&lookback_days=30"
# {"fetched":40,"added":..,"window":"2008-08-16..2008-09-15","source":"gdelt1"}
# pre-1979 → {"source":"none","note":"pre-1979-04: no free structured event DB exists"}
```
路由自动：≥2017→GDELT2.0 / 1979-2017→GDELT1.0 / <1979→空。

---

## 关键文件

| 文件 | 作用 |
|---|---|
| `factual_rag/events/sources/gdelt1.py` | GDELT 1.0 Events 适配器（年/月/日文件路由 + 聚合 + macro 过滤）|
| `factual_rag/events/sources/gdelt.py` | GDELT 2.0 DOC（含 `fetch_window` 历史窗）|
| `scripts/scrape_fed_historical.py` | Fed FOMC statement 2003-2026 档案 scrape |
| `factual_rag/events/client.py::backfill_window` | 按日期路由 GDELT1/2，pre-1979 返空 |
| `factual_rag/events/seed_loader.py` | `_SEED` 已**清空**，留 rationale 注释（说明为何 pre-1979 留白）|

---

## 一句话（再说一遍）

**"只有 2026" = RSS 本质局限，已用 3 个真数据平台修复（GDELT 1.0 / GDELT 2.0 / Fed 档案），零手写。6/8 锚点各 30 条平台事件；1971/1973 pre-1979 无免费结构化源、按设计留空（不编造）。GDELT 1.0 的低基数 + 噪音用透明规则（聚合 + macro-actor 过滤）处理，非逐事件手挑。`client.near(asof=历史日期)` 接口零改动。**
