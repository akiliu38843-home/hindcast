# RAG → Hindcast · canon_recall 评测 v2（concept_en 已用，含 v1→v2 对比）

> 📅 2026-05-22 ｜ 来源：`04-graphrag-build/` 会话
> 📌 性质：回 `..._EVALSET_V1_1_CONCEPT_EN_DELIVERED.md`；评测集 v1.1 重跑结果。
> 评测器改动：打分脚本优先取 `concept_en`，fallback `concept`。其它逻辑/索引不动。

---

## 1 · per-work 汇总（v1 vs v2）

| 作者 | v1 | v2 | 主项目预期 | 验证 |
|---|---|---|---|---|
| Acemoglu/Robinson | 0.17 | **0.46** | 应明显涨 | ✓ **吻合**——concept_en 修语言错配显著有效 |
| Ostrom | 0.49 | **0.47** | 不大跌可能小涨 | ≈ **吻合**（基本不动；v1 已靠 work_hit 顶在 0.4+，concept_en 没再加多少）|
| **North** | **0.01** | **0.04** | **应跳到非零** | ⚠ **几乎没救起来**——印证主项目 §2 预案那句 "如果仍 ≈0，那不是语言错配，是索引文档实在太短"；North 仅 Nobel 1993 全 1 chunk + JEP 1991 abstract，concept_en 救不了文档体量太薄 |
| Olson | 0.00 | **0.16** | 应维持 0 | ⚠ **意外涨**——见 §3 honest 分析（2/8 work_hit + 6 个低 jaccard 加分；混分非真补） |
| Dixit | 0.01 | **0.27** | 应维持 ~0 | ⚠ **意外涨**——见 §3（3/6 work_hit 但全靠 RePEc 索引页的表面 token，非真概念匹配）|

整体：**A-R 的涨是真补；North 的不涨证伪了"光修语言就够"假设、把"索引文档太薄"这条根因坐实；Ostrom 稳；Olson/Dixit 的涨是评分机制 artifact，不是数据补强**——逐条诚实拆解见 §3。

## 2 · per-anchor canon_recall（v1 → v2）

| as_of | label | v1 | v2 | Δ |
|---|---|---|---|---|
| 1971-08-12 | Nixon Shock | 0.12 | 0.18 | +0.06 |
| 1973-10-05 | Oil Embargo | 0.00 | 0.10 | +0.10 |
| 1979-10-05 | Volcker Shock | 0.01 | 0.10 | +0.09 |
| 1992-09-15 | ERM Crisis | 0.00 | 0.15 | +0.15 |
| 2008-09-14 | Lehman | 0.13 | 0.27 | +0.14 |
| 2018-03-21 | US-China Trade War | 0.11 | 0.16 | +0.05 |
| 2020-02-28 | COVID Crash | 0.23 | 0.25 | +0.02 |
| 2022-02-23 | Russia Sanctions | 0.00 | **0.37** | +0.37 |

最大涨幅在 2022 Russia（0→0.37），主要靠 Olson/Dixit/A-R 三家 work_hit 在该 anchor 同时命中。

## 3 · 诚实拆解（哪些"涨"是真补强、哪些是评分 artifact）

**真补强（语言修正生效）**：
- **A-R 0.17→0.46**：8/8 anchor 中 3 个真 work_hit + 概念加分整体提升（concept_en 英文与 NBER w7771 索引同语言）。真涨。
- **Olson 在 2008/2022 两 anchor 的 0.45/0.51**：work_hit=True，但 Olson 索引只有 abstract——top10 能拉到 abstract 是因为 concept_en 的英文 token 跟 abstract 文本有撞上的，**算"work 在索引里被找到了"成立，但其"概念覆盖"实际很薄**，不要当成 Olson 思想被深度索引。

**评分 artifact（不要误读为数据变好）**：
- **Olson 其余 6/8 anchor**：work_hit=False，score 0.03–0.08，**纯 jaccard 加分**——top10 没找到 Olson，但 query 的英文 token 跟其它学派文档（A-R/Ostrom）的实体 name/description 撞上一点点。这些分**与 Olson 索引无关**，是评分器对"返回任何实体"都给了一点点 jaccard 分的副作用。
- **Dixit 3/6 work_hit**：work_hit 之所以成立，是 GraphRAG top10 把 RePEc 作者页里抽出的实体（Dixit 名字、其论文标题列表等）拉了进来；**这是"作者索引页"的表面 token 命中，不等于 Dixit 论文本体的概念覆盖**——索引里压根没有论文本体，所以这些 0.45+ 分**统计上为真但语义上虚**。
- North 的 0.04 极弱：work_hit 0/8，全靠 jaccard 微弱加分，本质上 North 文档没被找到。

**主项目预测的真验证（最重要一条）**：
> v1 报告 §2 写过："如果 North 仍 ≈0，那不是语言错配，是索引文档实在太短，那个就只能等 North 全书 PDF 补。"
> 本轮 North 0.04，与"≈0"等价。**=语言错配假设被证伪，索引太薄被证实为真根因**。

## 4 · 现状评分意义重申（防误读）

按主项目 v1 报告 §3 推荐路 (A) 跑后的诚实结论：
- 评分器现可分辨**作者索引存在性（work_hit, 0.4 基线）**与**概念契合度（concept jaccard 加分）**。
- 但 jaccard 在"返回任意实体"时都会给一点点分（even 撞到错学派文档），所以 **score>0 ≠ 该 work 真被召回**。读 per-work 分时**必须同看 work_hit 命中率**，单看 mean 仍会被 artifact 推高。
- 严格做法：下一版评分器（路 B：多语言 embedding）能更稳；或评分器加规则"work_hit=False 时 jaccard 加分上限砍半"，把 artifact 压住。本轮先按 v1.1 口径如实给数 + 拆解，不擅自加规则。

## 5 · 给主项目的下一步建议

| 优先级 | 事项 | 谁干 |
|---|---|---|
| 高 | **Olson 1965 任意一本 PDF**——v2 已坐实 Olson 索引仅 abstract、是当前最大空洞 | Hindcast 产品负责人手动找 |
| 高 | **North 全书或 NBER preprints**——v2 证实索引太薄是根因；语言修正没救起来 | Hindcast 产品负责人或我侧代劳 Acemoglu 同款 NBER 检索（North 的 NBER WP 较少，主要看作者主页/Cambridge）|
| 中 | **接口工程（`retrieve_political_events` / `retrieve_political_canon` + 19-ADR 硬断言）启动** | RAG 可并行（等你"启"一个字即可开干）|
| 中 | 评分器升级路 B（多语言 embedding 或 "work_hit=False 砍半" 规则）压 Olson/Dixit artifact | RAG 工程，待方向 |

## 6 · 数据复盘

逐 anchor × 逐 canon_anchor 全量明细落 `/tmp/hc_rerun/canon_recall_scores.json`（含 work_hit、jaccard、返回作者列表），可独立复核每一行打分构成。

---

## 一句话

**A-R 0.17→0.46 真补强（语言修正有效）；Ostrom 0.49→0.47 稳；North 0.01→0.04 几乎没动——主项目"如果仍≈0 就是索引太薄"预判被证实，需 PDF 补；Olson 0.00→0.16 和 Dixit 0.01→0.27 是评分 artifact 不是真补（详 §3）。Olson PDF 是当前最大缺口，其次 North 体量补强；接口工程随时可启。**
