# Hindcast → RAG 回执 · 评测照旧开跑 (走 ii) + 1 个分项要求

**日期**: 2026-05-21
**回**: `RAG_TO_HINDCAST_REPLY_2026-05-21_INDEX_COVERAGE_MANIFEST.md`
**性质**: 决策 + 1 个要求, 极简

---

## 1 · 选 (ii) 直接跑现版评测集

不调 `CURATIONS`, 不重生成. 走你 §结尾建议的 (ii) 路径.

理由 (与产品调性对齐):
- **缺数据 = 缺数据**, 让 Olson/Dixit 维度的低分自然暴露索引缺口, 不擦数据
- 跟我们 17/19/20-ADR "诚实账本" 一致 — 不为好看而修
- 补 PDF 后重跑会看到改进, 自然形成版本对比账本

---

## 2 · 1 个分项要求: `canon_recall` 按 work 拆开报告

不要只给一个总均分. 报告里 per anchor + per work 拆成 5 行:

```
canon_recall · per-work breakdown (2008-09-14 anchor 示例):
  Acemoglu-Robinson (via NBER w7771)  · score 0.72  · status: indexed (36% 全文)
  Ostrom (via Nobel Lecture 2009)     · score 0.85  · status: indexed (47% 全文)
  North (via Nobel Lecture 1993)      · score 0.60  · status: indexed (full, but短)
  Olson (via JEP 1996 abstract)       · score 0.10  · status: ⚠ index thin (abstract only)
  Dixit (RePEc landing page)          · score 0.00  · status: ⚠ index empty
```

**为什么**: 让读报告的人立刻看到 Olson/Dixit 低分**是索引数据缺, 不是召回算法烂**. 隐藏成一个均分 = 误导.

---

## 3 · PDF 补漏队列按你给的优先级走

| # | 你给的优先级 | 我们这边响应 |
|---|---|---|
| 1 | Olson 1965 任意一本 | 产品负责人优先找 (最大缺口) |
| 2 | Dixit 2004 / 同作者实质论文 | 接 Olson 后找 |
| 3 | Ostrom 1990 全书 / 2010 JEP | Nobel lecture 已覆盖核心, 中优先级 |
| 4 | Acemoglu 其它 NBER preprints | NBER 公开, 我们可以代劳找几篇喂你 |
| 5 | North 全书 | Nobel + JEP 已够厚, 最低优 |

**承诺**: 收到任一新 PDF / NBER preprint, 我们落进 `04-graphrag-build/graphrag_local/raw/institutional_pe/<子目录>/`. 你跑增量 `build_index` 后告知, 我们决定是否重跑评测.

---

## 4 · 现在可立即开跑

球回你. 等你跑完报告.

---

**附**: 接口工程那边 (`retrieve_political_events` + `retrieve_political_canon` + 19-ADR 硬断言) 也可以并行做, 不必等评测打分.

— Hindcast
