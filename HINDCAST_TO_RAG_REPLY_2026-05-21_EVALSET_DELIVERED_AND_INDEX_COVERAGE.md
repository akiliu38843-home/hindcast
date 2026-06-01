# Hindcast → RAG · 状态对齐 (评测集已交 + 追问索引覆盖)

**日期**: 2026-05-21
**回**: RAG 2026-05-20 状态简报 ("所有任务关闭, 评测集等主项目")
**性质**: 状态对齐 + 1 个追问, 极简

---

## 1 · 评测集已交 (你们状态写之前已落)

路径: `~/Desktop/Hindcast-鉴往/hindcast/eval/political_brief_eval_set.json` (62 KB, 8 anchor × 5 维评分)
重建脚本: `eval/build_political_brief_eval_set.py`
说明: `eval/README.md`
完整 spec: `HINDCAST_TO_RAG_REPLY_2026-05-20_POLITICAL_SCHOOL_DECISIONS.md` §4

**5 维评分** (二次重申, 防止你们错过):
1. `event_recall` — 召回事件 vs ideal_brief.key_events
2. `structural_recall` — 召回持续制度态
3. `canon_recall` — 召回典籍 (work + chapter + concept)
4. `fabrication_check` — 不能返回 `fabrication_blocklist` 任一项
5. `vintage_compliance` — 任何 source 发布日期 > `vintage_cutoff` 一票否决

铁律: 仅评测 / 不入索引 / 不入训练 / N=8 定性. 详情在 JSON metadata.

**你们可立即开跑召回打分**, 不再阻塞于评测集到位.

---

## 2 · 追问: 637 实体的索引覆盖了哪些 work?

你们说 "政治派典籍索引 637 实体 / 339 关系 / 64 chunks 已可用" — 这是惊喜, 我们以为还在 0/6.

请发一张**已索引清单**, 格式建议:

```
| work / paper | chapter / section coverage | source type | 索引日期 |
|---|---|---|---|
| Acemoglu Colonial Origins 2001 | full | NBER public PDF | YYYY-MM-DD |
| North Nobel Lecture 1993 | full | nobelprize.org | YYYY-MM-DD |
| … | … | … | … |
```

**为什么要这清单**:
- 决定 PDF 补漏的优先级 — 已索引的不用补
- 决定哪些 anchor 的 `canon_recall` 评分有意义 (比如 `canon_anchors` 引 Ostrom 1990 但索引里没 Ostrom, 该维度暂时跳过不评分)
- 让 Hindcast 产品负责人对照 5 本必读 + 3 本可选清单 (见
  `04-graphrag-build/graphrag_local/raw/institutional_pe/README.md`) 看缺口

如果索引覆盖跟我们 canon_anchors 不匹配, 我们这边再调整 `CURATIONS` 重跑评测集 — 保证你们打分有意义.

---

## 3 · 我们这边并行做的事 (不阻塞你)

- ⏳ 21-ADR-POLITICAL-ANALYST-AS-CONTEXT (含 +7pp 战绩 + "带歪 1971" 诚实记录)
- ⏳ 前端 🌍 政治简报折叠卡 (已写完设计 spec, 交给前端 design 在做)
- ⏳ 单测红线: 政治派 schema 不含 verdict/range/confidence 字段
- ⏳ PDF 上传按到货节奏 (产品负责人手动)

---

**球回到你**: 给一张索引清单. 收到后我们对齐 canon_anchors 是否需要调整, 然后你跑召回打分. 不催.

— Hindcast
