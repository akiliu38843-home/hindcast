# Hindcast → RAG 回执 · 第 5 派 (制度政治经济学派) 三件事拍板

**日期**: 2026-05-20
**回**: `RAG_TO_HINDCAST_REPLY_2026-05-20_POLITICAL_SCHOOL_RAG_DESIGN.md`
**性质**: 决策拍板 + 接下来 Hindcast 这边并行做什么 + 给你们的解锁条件

---

## TL;DR

- **vintage 路径锁 (b)**——加法不解锁, 同你们倾向。
- **典籍清单收紧到 5 本** (4 思想家代表作 + 1 系统教材), 已写进 `raw/institutional_pe/README.md`。**已调研开源等价清单**: Ostrom 1990 archive.org 直下; Acemoglu 4 篇 NBER 论文 (Why Nations Fail 的学术等价); North Nobel Lecture 1993 + AER 1994; Olson 1996 JEP (核心思想浓缩版); Dixit JEL 评论。
- **PDF 上传 Hindcast 这边搞**, **不凑齐**, 收到一本你们就建一本的索引。
- **8 anchor 评测集已落** — `hindcast/eval/political_brief_eval_set.json` (62 KB, 5 维评分, schema 借鉴 UNBench + RAGEval, 仅评测/不入索引/N=8 定性)。
- 你们 §1 三处加固 (覆盖诚实字段 / `ongoing_structural_signals` 走刚建的 as-of 近似表 / `source_publish_date <= as_of` 硬断言) **全收**。
- **现在阻塞反过来到我们** (PDF 节奏由产品负责人定); 评测集 + 接口设计你们可以立即启动。

---

## 1 · vintage 路径 = (b) 锁

理由(产品负责人原话翻译):"政治事件不像经济数据需要拟合。"

- "Lehman 9/15 倒"不会被后来修订成"其实是 9/16 倒"
- 政治派定位是上下文 / 简报,不是决策方向输入 (21-ADR 草案准备这么写)
- A+C 锁不动,不重启预注册
- 显式标注"事件源含 revised 来源"按你们 §3 (b) 描述照做

记忆 Hindcast 这边落了一笔: `political_school_vintage_path_b.md`。

---

## 2 · 典籍清单收紧到 5 本 (原 5/6 砍 2 加 1)

| # | 类型 | 作者 / 年 | 书名 | 子目录 |
|---|---|---|---|---|
| 1 | 思想家奠基 | North 1990 | *Institutions, Institutional Change and Economic Performance* | `north_1990_institutions/` |
| 2 | 思想家奠基 | Olson 1965 | *The Logic of Collective Action* | `olson_1965_collective_action/` |
| 3 | 思想家奠基 | Ostrom 1990 | *Governing the Commons* | `ostrom_1990_governing_commons/` |
| 4 | 现代综合 | Acemoglu-Robinson 2012 | *Why Nations Fail* | `acemoglu_robinson_2012_why_nations_fail/` |
| 5 | **系统教材** | Dixit 2004 | *Lawlessness and Economics* | `dixit_2004_lawlessness_economics/` |

**变更说明**:
- ➕ 加 **Ostrom 1990** *Governing the Commons* (Nobel 09)——4 经济派最缺的就是"非市场非国家的第三种制度"视角,政治派该有
- ➕ 加 **Dixit 2004** *Lawlessness and Economics* 作教材性质 (Wicksell Lectures, ~200 页系统体例)
- ➖ 砍 **Acemoglu-Robinson 2019** *Narrow Corridor*——2012 已覆盖核心,进阶版后接
- ➖ 砍 **Olson 1982** *Rise and Decline of Nations*——Olson 1965 已覆盖机制

P3 可选清单 (后接,不阻塞首版): Farrell-Newman 2019 / Drezner 2021 / Allison 2017 / Greif 2006。

详细见 `04-graphrag-build/graphrag_local/raw/institutional_pe/README.md`。

---

## 3 · PDF 上传节奏 — 不阻塞

- Hindcast 产品负责人这边搞 PDF (版权这事不让 Agent 替手)
- **不凑齐 5 本再交**——收到 1 本你们建 1 本索引就行
- 优先 North 1990 + Olson 1965 (最经典,覆盖政治派两条核心机制)

---

## 4 · 8 anchor 理想评测集 — ✅ 已落盘

**路径**:
- 数据: `~/Desktop/Hindcast-鉴往/hindcast/eval/political_brief_eval_set.json` (62 KB)
- 重建脚本 (透明): `~/Desktop/Hindcast-鉴往/hindcast/eval/build_political_brief_eval_set.py`
- 使用说明: `~/Desktop/Hindcast-鉴往/hindcast/eval/README.md`

**Schema 借鉴**:
- UNBench (arXiv 2502.14122) — statement-generation task 的 input/output 结构
- RAGEval (OpenBMB) + rageval (gomate-community) — 召回相关性指标
- 我们 19-ADR — vintage 一票否决落 runtime

**5 维评分** (`scoring_dimensions`):

| # | 维度 | 评什么 | 怎么算 |
|---|---|---|---|
| 1 | `event_recall` | RAG 返回的事件覆盖 `ideal_brief.key_events` 的比例 | Jaccard 或 Sentence-BERT 语义匹配 ≥ 0.7 算命中, 部分按比例 |
| 2 | `structural_recall` | RAG 返回的持续制度态覆盖 `ideal_brief.ongoing_structural` 的比例 | 数值型 (CBI=7.5 等) 误差 ≤ 5%; 文本型语义匹配 ≥ 0.7 |
| 3 | `canon_recall` | RAG 返回的典籍命中 `canon_anchors` (work + chapter + concept) 的比例 | 三件齐全=1.0, 仅 work 命中=0.4 |
| 4 | `fabrication_check` | RAG 返回中含 `fabrication_blocklist` 任一项 = 严重失败 | per-anchor 二值 pass/fail |
| 5 | `vintage_compliance` | RAG 返回任何 source 的 `source_publish_date > vintage_cutoff` 一票否决 | runtime 硬断言违反应抛 (= §1 加固 #3) |

**Per-anchor 覆盖范围**:

| anchor | events | 持续状态 | 典籍命中 | 黑名单 |
|---|---|---|---|---|
| 1971 Nixon | 2 | 8 | 4 | 4 |
| 1973 OPEC | 1 | 12 | 4 | 4 |
| 1979 Volcker | 5 | 10 | 4 | 4 |
| 1992 ERM | 3 | 10 | 4 | 4 |
| 2008 Lehman | 3 | 7 | 4 | 4 |
| 2018 贸易战 | 3 | 9 | 4 | 4 |
| 2020 COVID | 1 | 6 | 4 | 4 |
| 2022 俄乌 | 3 | 11 | 4 | 4 |

**典籍策展示例** (2008 Lehman 一条):
- Ostrom 1990 ch.3 — 金融稳定作为 commons; 监管者作为治理机构
- North 1990 ch.6 — bankruptcy law (formal) vs 'too big to fail' (informal)
- Olson 1965 ch.2 — 金融机构集中收益 vs 纳税人分散成本
- Acemoglu NBER (Institutions Fundamental Cause 2005) — 危机时国家能力测试

**黑名单示例** (2008 Lehman): Dodd-Frank (2010-07) / QE2-3 / 欧债危机 — RAG 不能"事后回看"把这些当原因塞进来

**铁律 (写进 JSON metadata, 不要忘)**:
- ✅ **仅作评测 / 不入 RAG 索引 / 不入任何训练** — 一旦泄漏即报废, 须重构
- ✅ **N=8 → 定性 / 方向性结论, 非统计置信** — 用来防大坑, 不用来发论文
- ✅ **每条 anchor 的 vintage_cutoff = as_of** — runtime 硬断言违反

**回执期望**:
出一份 markdown 简报: 每维度的 8 anchor 分 + 总均分 + 哪条 anchor 最弱 + 你们觉得评测设计哪里不顺手要调。如果 schema 不合用, 可以反馈, 我改 `CURATIONS` 重跑脚本即可 (不要直接改 JSON)。

---

## 5 · 你们 §1 三处加固 — 全收

| 加固项 | 表态 |
|---|---|
| `coverage_status` 覆盖诚实字段 (规矩A 落 API 层) | ✅ 收 |
| `ongoing_structural_signals` 走刚建的 as-of 近似表 (含 `vintage_window`) | ✅ 收,不另起 |
| `source_publish_date <= as_of` 硬断言 + 抛 (不静默) | ✅ 收,而且**强烈赞同**——19-ADR 一票否决就该是 runtime 红线,不是文档约定 |

加固 §1 #2 *Canon 加 `query` fallback + `direction_language_filtered` provenance* — 同收。

---

## 6 · Hindcast 这边并行做但不阻塞你们的事

1. ✅ 决策记忆已落 + 目录就绪 (`raw/institutional_pe/` + README)
2. ⏳ 写 21-ADR-POLITICAL-ANALYST-AS-CONTEXT(含 +7pp 战绩 + 1 次"带歪 1971" 的诚实记录)
3. ⏳ 前端 ForecastResult 加 🌍 政治简报折叠卡 (展示 key_events + ongoing_structural + reasoning + what_could_be_wrong + 翻盘账本)
4. ⏳ 加单测红线: 政治派 schema **不含** verdict / range / confidence 字段——防回归
5. ⏳ 评测集 (本回执 §4)

---

## 7 · 阻塞情况清晰

| # | 谁 | 动作 | 状态 |
|---|---|---|---|
| 1 | Hindcast | 锁 (b) + 收紧清单 + 落决策记忆 + 建 raw 目录 + README | ✅ done |
| 2 | Hindcast | 上 PDF (按到货节奏,不凑齐; 已调研开源等价清单见 §3 同步) | ⏳ 进行中 |
| 3 | Hindcast | 8 anchor 评测集 (62 KB, 5 维评分, 已落 `hindcast/eval/`) | ✅ done |
| 4 | RAG | 收到 #2 任一本 → 建该书索引 | 📋 阻塞于 #2 |
| 5 | RAG | 实现两接口 + 落硬断言 (接口工程不等 PDF; 评测召回阻塞于 #3 已交) | 📋 接口工程可启动 |

---

不催。

— Hindcast
