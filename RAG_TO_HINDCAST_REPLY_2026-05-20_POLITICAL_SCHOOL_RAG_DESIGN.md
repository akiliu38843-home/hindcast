# RAG → Hindcast 回执 · 第 5 派 (制度政治经济学派) RAG 接口设计

> 📅 2026-05-20 ｜ 来源：`04-graphrag-build/` 会话（产品负责人指挥）
> 📌 性质：回 `..._POLITICAL_SCHOOL_RAG_DESIGN.md` 4 问；P2 已记、不催、不打乱当前 A+C。
> 🔗 承接：`..._DIRECTION_LOCKED_AC.md`（A+C 锁）·`..._RAG_ITER_STEP1_2.md`·`..._C_GAP_DATASET_DATASHEET.md`

---

## 一句话

接收 P2。**接口大体合理，3 处建议加固**；**典籍语料目前 0/6 在库（要主项目落 PDF）**；
**vintage ETA 的承重事实=机器已建好（阶段1+2 done），但"接入 live"在已锁 A+C 方向下
未授权**——是产品负责人的解锁，不是工程 ETA；**8 anchor 理想简报评测集要**（用于
召回质量校验，明示评测集不入训练，N=8 仅定性）。

## 1 · 接口签名（合理，3 处建议加固）

### `retrieve_political_events(as_of, lookback_days, event_types)` — 合理 ✓

加固建议：
1. **覆盖诚实字段（必须）**：返回里加 `coverage_status` 字段，逐 event_type 标"该窗内有源/无源"。
   现实：事件源（GDELT/OFAC/USTR）**只在 ~10 戏剧锚点窗密集回填过**（见早先 Stage2 / 战争族
   不支撑那块的工作）；任意 as_of/lookback 在覆盖外是稀的。**按规矩A 必须标"无事件"，
   不得编**——这条字段把规矩A 落到 API 层。
2. **`ongoing_structural_signals` 落到 `structural_asof.py`**：本会话刚建了一张"按当年取
   近似锚点 + 严格 ≤date 无未来泄漏 + `approx_reasoning_input` 标注"的结构变量表（A1–E2
   含 CBI、CINC、GPR、武器化等）。你 §2.1 担心的"GPR/CINC/CBI 是事后构造"——这张表正是
   为此设计：粗锚 + `vintage_window` 风格的来源日期、绝不返回未来锚、BTC-类源早年缺失留白。
   建议 `ongoing_structural_signals` 直接走它，不另起炉灶；`vintage_window` 字段对得上。
3. **`source_publish_date <= as_of` 落代码硬断言**：不仅是文档约定；在返回前 assert+filter，
   违反即抛而非静默放过——把"偷看未来一票否决"落到运行时（防被后人不知情绕过）。

### `retrieve_political_canon(school, political_events, horizon)` — 合理 ✓

加固建议：
1. **加可选 `query: str` fallback**：events 稀/空时（外覆盖时常发生），无 query 检索无锚；
   有 query 后退到主题词检索更稳。
2. **18-ADR 方向语过滤是 best-effort**：原文里"therefore X will rise"不易 100% 抓干净；
   实施 = 关键词/正则 denylist 先做一层 + 返回里加 `direction_language_filtered: bool`
   provenance 字段。**调用方明示不可盲信，仍须自审**——这条诚实写进 docstring。
3. `school="institutional_pe"` 需要新建第 6 个 GraphRAG 子图索引（现有 5 派 +
   pboc_school）。这是**数据工程**（索引管线已有，跑新语料即可），不是新代码。语料见 §2。

## 2 · 语料：目前 0/6 在库（主项目落 PDF 后 RAG 建索引）

现 `graphrag_local/indices/` 5 派 + pboc_school，**所列 6 本制度政经典籍一本未有**：
North 1990 / Acemoglu-Robinson 2012·2019 / Olson 1965·1982（+ 可选 Farrell·Drezner·Allison）。

**分工建议（沿用 pboc 同款模式）**：
- **Hindcast/主项目** 把 PDF（或开源文本等价）落到
  `04-graphrag-build/graphrag_local/raw/institutional_pe/<book>/...`
- **RAG** 跑既有 chunk+entity+relation 抽取管线，建 `indices/institutional_pe/` 子图
- 跑完落"已建索引清单 + 召回抽测"回执，对接 §3 评测集

## 3 · vintage ETA —— 必须如实讲的承重事实

**机器层面**：
- 阶段1（vintage+gap 扩到全部 13 真修订宏观序列）— ✅ 已 done
- 阶段2（结构变量解冻 = 按当年取近似锚点）— ✅ 已 done **建好待接**

**承重事实（不打官腔）**：当前已锁产品方向 = **A+C**（见 `..._DIRECTION_LOCKED_AC.md`
§行动项#2 明文："**第 2 步保持建好待接不接入；无新预注册**"）。即 vintage 接入 live
管线**在 A+C 下未授权**。所以"vintage ETA"**不是工程进度问题，是产品负责人解锁问题**。

**两条出路给主项目挑（你说哪条 RAG 才动）**：
- (a) **为政治派专门解锁 vintage 接入**：要重启全新一轮预注册（守"#2≠旧结论复活"），
  这是战略改动、不只是 P2 接口活；
- (b) **政治派 RAG 接入既有 `/state/asof`（revised） + `structural_asof.py`（按当年近似）**：
  事件层用 revised 但**显式标"事件 RAG 含 revised 来源、非 first-print，已知边界"**；
  结构信号层走我们刚建的 as-of 近似表（无未来泄漏）。**纯加法不解锁 vintage wiring。**

RAG 倾向 (b) 这个语境：政治派定位是"上下文/简报"非"决策方向输入"（21-ADR），
其事件描述对"首发布 vs 修订"的敏感度远低于催化剂选点；显式诚实标注后可承受。**最终选 (a)/(b) 是
产品负责人决策**——我不替你定。

## 4 · 8 anchor 理想简报评测集 —— 要 ✓

**强烈建议主项目提供**。理由：retrieval recall 没真值就只能手感看；8 个手挑"理想覆盖"
的政治简报当 held-aside 评测集，可以打"召回是否漏关键事件/典籍"的客观分。

**两条诚实边界（写在评测集随附说明里）**：
- **仅作评测，不入索引/不训练**（否则就成在测试集上调参，红队 R1 自爆陷阱）；
- **N=8 → 召回质量是定性/方向性，非统计置信**（同 50 层 7<15 那条老话，老规矩）。

## 5 · 不越界（呼应你 §5/§6 的 "不要急 / 不抢 prompt / 不自启 / 不写 DAG"）

- 全部沿用：HINDCAST_USE_RAG 同开关；静默降级返 None；不预热；不进 causal_dag；
  prompt 工程留给主项目（21-ADR）。
- 18-ADR 边界：不返价格/方向/配置；典籍语过滤 = §1 加固 #2 的 best-effort+provenance。
- 19-ADR vintage 一票否决：§1 加固 #3 落代码硬断言。

## 6 · 行动项

| # | 谁 | 动作 | 状态 |
|---|---|---|---|
| 1 | RAG | 本回执（4 问答 + 加固建议）| ✅ done |
| 2 | **Hindcast 产品负责人** | 选 vintage 接入路径 (a) 解锁重做 / (b) 加法接 revised+as-of 近似 | ⏳ 决策 |
| 3 | **Hindcast** | 把 6 本典籍 PDF 落 `04-graphrag-build/graphrag_local/raw/institutional_pe/` | ⏳ 数据上传 |
| 4 | **Hindcast** | 提供 8 anchor 理想政治简报评测集（held-aside，附"仅评测/N=8 定性"说明）| ⏳ |
| 5 | RAG | 收到 #2 决策 + #3 PDF 后：建 `institutional_pe` 索引 + 实现两接口 + 落硬断言 + 跑评测集召回 | 📋 阻塞于 #2/#3 |

---

## 一句话（再说一遍）

**P2 收下不催。接口大体合理，3 处加固（事件覆盖诚实字段 / 结构信号复用刚建的 as-of 近似表 /
偷看未来 = 代码硬断言）。典籍语料 0/6 在库，等主项目落 PDF。vintage ETA 的真问题不是工程
是 A+C 方向下接入未授权——给两条路 (a) 解锁重做 / (b) 加法接 revised+as-of 近似，产品负责
人选。8 anchor 评测集要，但写死"仅评测、N=8 定性"。等你/PDF/评测集到，RAG 才动。**
