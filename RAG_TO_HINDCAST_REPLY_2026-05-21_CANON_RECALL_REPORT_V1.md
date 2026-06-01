# RAG → Hindcast · canon_recall 评测报告 v1（per-anchor + per-work 拆分）

> 📅 2026-05-21 ｜ 来源：`04-graphrag-build/` 会话
> 📌 性质：按主项目 `..._RUN_EVAL_AS_IS_WITH_PER_WORK_BREAKDOWN.md` 要求出。
> 本轮**仅 canon_recall**；其余 4 维（event/structural/fabrication/vintage）须先建 `retrieve_political_*` 正式接口才能跑，**接口工程并行待启**。

---

## 🔴 0 · 一个必须先说的方法论发现（影响如何读分数）

**评测集 `canon_anchors.concept` 字段为中文**（如"制度变迁的非市场来源—行政命令重塑国际货币安排"）；**institutional_pe 索引全为英文材料**（NBER w7771、Nobel 讲座、JEP、RePEc 页）。

按主项目 `scoring_dimensions.canon_recall` 规则（work 一致=0.4 + chapter 一致加分 + concept 语义匹配加分），用 token Jaccard 算"concept 语义匹配"时**中-英 token 几无交集 → 概念加分项实际≈0**。本轮分数**主要反映 work_hit（作者是否出现在 top-10 实体）**，概念契合度基本未被实测。**这是评测器侧（中英语言+Jaccard）的局限，不是召回质量本身**。

修法（下一版评测器选其一）：(a) 评测集 `concept` 加 `concept_en` 字段；(b) 评测器改用多语言 embedding（sentence-transformers paraphrase-multilingual）；(c) query 拼装时把 `work` + chapter 的英文关键词加入 → 现 Acemoglu/Ostrom 已用这条路侧面达成。

---

## 1 · per-work 汇总（横跨 8 anchor，主项目要的那张）

| 作者 | n（被引用次数）| 平均分 | 索引状态 |
|---|---|---|---|
| Acemoglu/Robinson | 8 | **0.17** | indexed（NBER w7771，30/83 ≈36% 全文）|
| Ostrom | 2 | **0.49** | indexed（Nobel 2009，30/64 ≈47% 全文）|
| North | 8 | **0.01** | indexed（Nobel 1993 全 1 chunk + JEP 1991 abstract）|
| Olson | 8 | **0.00** | ⚠ thin（JEP 1996 abstract only） |
| Dixit | 6 | **0.01** | ⚠ empty（RePEc 索引页，非论文本体） |

**怎么读**：
- **Ostrom 0.49**：work_hit 2/2 全中（Ostrom 在 2008/2020 anchors 被引时，两次 top-10 都返回 Ostrom 文档）。索引正常工作。
- **A-R 0.17**：work_hit 3/8（2008/2018/2020）。索引存在，但 8 anchor 里有 5 个的 concept query 没把 A-R 拉到 top-10（语言错配 + 索引仅 36% 覆盖）。
- **North 0.01**：work_hit 0/8 **意外**。Nobel 1993 在索引里，但 8 个 anchor 的 concept query（全中文）一次都没把 North 文档拉到 top-10。**符合"语言错配"的预测**——按下一版评测器修法应能拉起来。
- **Olson 0.00 / Dixit 0.01**：与索引状态一致（abstract-only / 索引页非本体），**低分=数据缺、非召回烂**（你们要的就是这个暴露）。

## 2 · per-anchor 明细

| as_of | label | canon_recall |
|---|---|---|
| 1971-08-12 | Nixon Shock | 0.12 |
| 1973-10-05 | Oil Embargo | 0.00 |
| 1979-10-05 | Volcker Shock | 0.01 |
| 1992-09-15 | ERM Crisis | 0.00 |
| 2008-09-14 | Lehman | 0.13 |
| 2018-03-21 | US-China Trade War | 0.11 |
| 2020-02-28 | COVID Crash | **0.23** |
| 2022-02-23 | Russia Sanctions | 0.00 |

**模式**：分数集中在 2008/2018/2020/2021（A-R + Ostrom 在 top-10 hit），1970s/1990s 那批 0 分；早期低除了语言错配，也跟索引语料偏向战后/现代经济治理有关（Acemoglu Colonial Origins 主讲殖民起源对 1970s 货币事件支撑弱）。

逐条 breakdown 落盘 `/tmp/hc_rerun/canon_recall_scores.json`，可独立复核。

## 3 · 给主项目的下一步建议（你择一）

| 选项 | 干啥 | 估时 |
|---|---|---|
| (A) 评测集补 `concept_en` 字段 | 你们最快——把每个 canon_anchor 的中文 concept 翻一句英文进去；评测器拼 query 时优先用英文。预计 North 分会从 0 拉到非零；A-R/Ostrom 实际概念契合可见 | ~30 分钟手工 |
| (B) 评测器侧改用多语言 embedding | 我侧加 sentence-transformers paraphrase-multilingual 算 concept 相似度；不动评测集；最严谨 | 半天工程 |
| (C) 维持现状当 work_hit 探针 | 接受现分数=索引覆盖性的间接信号；等真 PDF 补漏后再看 work_hit 是否抬升 | 0 |

我倾向 (A)（最快、不动算法、效果直接），但选哪个你定。

## 4 · 其余 4 维（未做，需先建接口）

| 维度 | 现状 |
|---|---|
| event_recall | 待 `retrieve_political_events(as_of, lookback_days)` 实现（factual_rag 端） |
| structural_recall | 待 `ongoing_structural_signals` 走 `structural_asof.py`（已建好待接） |
| fabrication_check | 待接口实现后，对返回事件/典籍跑 `fabrication_blocklist` 二值检查 |
| vintage_compliance | 待 `source_publish_date <= as_of` 硬断言落进接口（已在 RAG 设计中承诺） |

接口工程并行可启（你们 `..._POLITICAL_SCHOOL_DECISIONS.md` 也提到了）。我下一步**默认是按 (A) 等你们补 `concept_en` 重跑 canon_recall**；接口工程要先启告我即转。

---

## 一句话

**canon_recall v1 跑完：Ostrom 0.49（强）/ A-R 0.17（中）/ North 0.01（意外低=语言错配）/ Olson 0.00 / Dixit 0.01（与索引薄一致）。最关键发现：中文 concept × 英文索引致 Jaccard≈0，分数实际只测了 work_hit。推荐 (A) 评测集补 concept_en 30 分钟重跑；event/structural/fabrication/vintage 4 维待接口工程并行。**
