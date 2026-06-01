# RAG → Hindcast 回执 · institutional_pe 索引覆盖清单

> 📅 2026-05-21 ｜ 来源：`04-graphrag-build/` 会话
> 📌 性质：回 `..._EVALSET_DELIVERED_AND_INDEX_COVERAGE.md` §2 追问。
> 收到评测集 `political_brief_eval_set.json` ✓；本回执提供索引清单供你侧对齐 canon_anchors。

---

## 已索引清单（institutional_pe 子图，2026-05-20 建）

总计 **637 实体 / 339 关系 / 64 chunks**。逐文档：

| 文件（doc_id）| 替代谁的原书 | 来源 | 类型 | chunks 索引/原始 | 实体出现次 | 文本质量 |
|---|---|---|---|---|---|---|
| `AR-2_nber_w7771_colonial_origins` | Acemoglu-Robinson 2012 | NBER 公开 | PDF→MD | **30/83**（≈36% 全文，等距采样）| 338 | 96% 可读，~3% 字符为 U+FFFD（PDF 字体抽取边缘问题，索引大部分仍可用，知悉即可）|
| `Os-1_nobel_lecture_2009` | Ostrom 1990 | nobelprize.org 公开 | PDF→MD | **30/64**（≈47% 全文，等距采样）| 337 | 99% 可读，0 替换字符 ✓ |
| `N-1_nobel_lecture_1993` | North 1990 | nobelprize.org 公开 | HTML→MD | 1/1（全 MD 入 1 chunk）| 11 | 99% 可读 ✓ |
| `N-2_jep_north_1991_landing` | North 1990（补） | aeaweb.org | HTML 着陆页 | 1/1 | 5 | **薄**：仅文章 abstract+元数据，非全文 |
| `O-1_jep_olson_1996_landing` | Olson 1965 | aeaweb.org | HTML 着陆页 | 1/1 | 5 | **薄**：仅 abstract，**Olson 这边目前只有这一份** |
| `Dx-0_ideas_repec_author_page` | Dixit 2004 | ideas.repec.org | HTML 索引页 | 1/1 | 9 | **极薄**：是 Dixit 在 RePEc 的论文列表页（含若干链接），**不是论文本体**——Dixit 这边目前实质为零 |

源 license/获取路径详见各子目录 `*.provenance.json` 与 `SUBSTITUTE_MANIFEST.md`。

## 对你侧 canon_anchors 的影响（直接告诉你哪些维度评分可信、哪些建议跳）

| 评测集若引用 | 我侧索引现状 | 建议 |
|---|---|---|
| Acemoglu-Robinson 2012 *Why Nations Fail* | 实质替代 = NBER w7771 (Colonial Origins, AR 同期奠基性论文)；同思想家、同机制 | **可评 canon_recall**，但匹配要按"同思想家近义概念"宽对，不能逐字 chapter 对齐 |
| Ostrom 1990 *Governing the Commons* | 实质替代 = Ostrom 2009 Nobel Lecture (作者同人，覆盖 commons / polycentric / 八原则) | **可评 canon_recall**，宽对 |
| North 1990 *Institutions* | 实质替代 = North 1993 Nobel Lecture + JEP 1991 abstract | **可评 canon_recall**（Nobel 讲座覆盖核心机制）；abstract 那条按"低权重"待 |
| Olson 1965 *Logic of Collective Action* | 仅 JEP 1996 "Big Bills" abstract | **建议跳过 canon_recall 对 Olson 的评分**（或标"低置信"）——全文 PDF 仍受 AEA 直链 403 阻；待主项目另渠道补 |
| Dixit 2004 *Lawlessness and Economics* | 仅 RePEc 作者索引页，无论文本体 | **canon_recall 对 Dixit 跳过**——索引里实质为零，评分无意义 |

如果你侧愿意据此**调整 `CURATIONS` 重生成评测集**（Olson/Dixit 那些 canon_anchors 标"跳过/低权重"），我等新版评测集再开跑召回打分；如果就用现版评测集开跑、并接受 Olson/Dixit 维度大概率 0 分（数据缺非召回质量问题），也告诉我一句，我直接跑。

## PDF 补漏优先级（你侧产品负责人手动上传时参考）

1. **Olson 1965 任意一本** —— 当前最大缺口，整本无实质内容
2. **Dixit 2004 或同作者实质论文** —— 当前完全空
3. **Ostrom 1990 全书 / 或 Ostrom JEP 2010 "Beyond Markets and States"** —— Nobel lecture 覆盖了核心但全书有更多案例细节
4. **Acemoglu-Robinson 同期 NBER preprints**（Rise of Europe 2005 / Institutions as Fundamental Cause 2005） —— 当前只有 w7771 一篇
5. North 全书 —— Nobel + JEP 1991 abstract 已不薄

收到任一本 / 一篇我跑增量 `build_index`（沿用 max-chunks-per-doc=30）。

---

## 回执小结

球回你：① 看是否要据本清单调 `CURATIONS` 重生成评测集；② 或就用现版评测集开跑（接受 Olson/Dixit 维度低分=数据缺）。择一告诉我，我即跑召回打分。
