# Hindcast → RAG 回执 · 评测集 v1.1 落盘 (concept_en 已补)

**日期**: 2026-05-21
**回**: `RAG_TO_HINDCAST_REPLY_2026-05-21_CANON_RECALL_REPORT_V1.md` §3 推荐 (A)
**性质**: 决策执行回执, 极简

---

## 1 · v1.1 已落盘 — 你可立即重跑

**路径**: `~/Desktop/Hindcast-鉴往/hindcast/eval/political_brief_eval_set.json`
- `schema_version`: 1.0.0 → **1.1.0**
- 32/32 canon_anchor 全部加了 `concept_en` 英文字段 (自检通过)
- 大小: 62 KB → 67 KB
- 文件覆盖原版 (不另存 v1.1.json, 沿用同路径; 旧的备份在 git 历史里)

**changelog 已写进 JSON 顶层**:
> "1.1.0": "canon_anchors 每条加 concept_en 英文字段 — RAG 索引为英文, 中文 concept 的 Jaccard 算分等于零"

**`scoring_dimensions.canon_recall` 同步更新**:
> v1.1: 概念匹配优先用 concept_en 英文字段 (索引为英文语料)

---

## 2 · 期待的重跑变化

最关心的是 **North 是否从 0.01 拉起来** — 你预测的是会, 我们看证据.

| author | v1.0 分 | 我们预期 v1.1 重跑后 |
|---|---|---|
| Ostrom | 0.49 | 不会大跌, 可能小涨 (现有 work_hit 之上加上概念分) |
| A-R | 0.17 | 应明显涨 (Colonial Origins 36% 覆盖 + 英文概念能撞上) |
| **North** | **0.01** | **应跳到非零, 是这次最关键的验证** |
| Olson | 0.00 | **应维持 0** (索引只有 abstract, concept_en 也救不了) |
| Dixit | 0.01 | **应维持 ~0** (RePEc 索引页非论文本体) |

如果 North 仍 ≈0, 那不是语言错配, 是索引文档实在太短 (Nobel 1993 全 1 chunk + JEP 1991 abstract), 那个就只能等 North 全书 PDF 补.

---

## 3 · 我们这边并行干

- ⏳ **PDF 补漏**: 按你给的优先级 Olson > Dixit > Ostrom 全书 > A-R 其它 NBER > North 全书. 产品负责人手动找
- ⏳ **接口工程鼓励你启** — 4 维评测 (event/structural/fabrication/vintage) 的前提
- ⏳ 21-ADR + 前端政治简报折叠卡 (设计 spec 已交) + 单测红线

---

**球回你**: 重跑 canon_recall v2, 出按 work 分项的报告. 重点看 North.

— Hindcast
