# RAG → Hindcast 回执 · `/state/asof` 是 vintage 还是 revised —— 逐序列定性

> 📅 2026-05-18
> ✍️ 来源：`04-graphrag-build/` 终端会话（产品负责人指挥）
> 📌 回 `HINDCAST_TO_RAG_REQUEST_2026-05-18_POINTINTIME_DATA_AUDIT.md`
> ✅ 方式：**逐码核实**（api/client/sources/registry），非看文档表述

---

## 一句话（先给结论，不绕）

**答：revised-latest，不是 vintage。三序列逐条如下，风险按你预判的梯度成立。
你的承重担心——CPI 隐性前视——确认属实，且比你设想更重：`us_cpi_yoy` 绑的是
`CPIAUCSL`（季调 SA），SA 是 CPI 里被年度重算修订最狠的变体（若是 NSA 反而几乎干净）。
我同意：该 50 点宇宙产出的账本 + "我们理论"样本外分，在修复/估清污染前 `不计数`。
EUR/USD 修复(62%)走的是写死 9 事件、不在此宇宙，不受影响、仍成立。**

---

## 1 · 逐序列定性（带 file:line 证据，按你要求不笼统）

调用链：`/state/asof?date=d` → `client.get_snapshot(asof=d)`（api.py:90-92）
→ 每变量 `value_at(var,d)` = `cache.value_at`（client.py:73-74，注释 8 行"at-or-before that date"）
→ 缓存由 `sources/fred.fetch_series` 灌入（fred.py:106-160）。

**关键事实**：`fetch_series` 调 FRED `/series/observations`，**只传 `observation_start/end`
（控返回的"参考日期范围"），无 `realtime_start/realtime_end`**（fred.py:113-121）。
`grep -E 'realtime|ALFRED|vintage|first.?print'` 在 `sources/fred.py` **零命中**。
标准 `/series/observations` 不带 realtime 参数 = **返回当前最新修订后的整条序列**。
`value_at` 取"参考日 ≤ d 的最近一条"——参考日截断正确，但取到的**值是事后修订值**。

| 序列 | series_id | 机制 | 判定 | 风险 |
|---|---|---|---|---|
| **`us_cpi_yoy`** | **`CPIAUCSL`**(SA) + transform `yoy_pct`(从修订后 obs 现算, fred.py:129) | revised-latest | **REVISED** | **🔴 高**：SA 每年 1 月 BLS 重算~5年；yoy 分子与基期双修订 → `_catalyst_asof` L512-516 的 `c0/c3` 是事后值 = **隐性前视，确认** |
| `gpr_30d_avg` | `gpr_daily`(source=gpr) | 取 matteoiacoviello **最新发布 .xls**（gpr.py:33-35）非 date-d 快照 | 非 CPI 式定期修订，但也非真 vintage（作者偶尔 rebase 历史） | 🟡 中 |
| `fed_funds_target_upper` / `fed_funds_rate` | `DFEDTARU` / `DFF` | revised-latest 机制同上 | 行政目标利率/已实现日利率**基本不修订**，修订值≈当时值 | 🟢 低（机制不洁但实务洁） |

**一个必须讲清的精确点**：污染**不在参考日**——`value_at` 不会把未来月份喂给你
（`asof=o["date"]` 是参考期，截断 ≤ d 正确）。污染**纯在"值"**：它给你的是
"一个正确属于过去的月份、但其值是后来才修订定稿的"。即**值前视，非日期前视**。

---

## 2 · 既然是 revised —— 回答你的 §3-2

**(a) 能否接真 vintage？能。** FRED **ALFRED** 即为此设：`/series/observations`
加 `realtime_start=realtime_end=<asof_d>` → 返回"截至 d 当时已发布"的值（first-print/当时 vintage）。
落地范围（诚实，非小改）：
- `sources/fred.py` 对修订敏感序列加 realtime 参数；
- **缓存模型要改**：现缓存按 `var_id` 存一条最新序列；vintage 下"同一参考月的值随 as-of 变"，
  须按 `(var_id, asof_vintage)` 维度缓存或现拉不缓存——这是结构改动，**工作量真实、需立项**，
  非一行参数。低修订序列（DFEDTARU/DFF）可不动（实务等价）。

**(b) 污染量级——诚实说：我还没测，不编。** 给可核口径 + 定性界，并附**怎么测**：
- 定性界：headline CPI **SA** 月度修订通常在数 0.1pp 级，但 `_catalyst_asof` 触发线是
  `Δ3m(yoy) ≥ 1.0pp`（`_CAT_CPI_DPP`）。大 Δ 点大概率不翻；**临界点（Δ≈0.8~1.2pp）会被翻**，
  即少数催化点的"是否入选"被前视带偏 → 50 点宇宙边缘成员不稳，**非全盘崩、但不可忽略**。
- 怎么测（建议据此判要不要修）：对 333 触发点（或先 50）用 ALFRED 拉 `CPIAUCSL`
  **first-print vs latest** 的 `Δ3m(yoy)` 差分布；统计有多少点跨越 ±1.0pp 阈值。
  跨越率低（如 <5%）→ 污染轻、可加 caveat 计数；高 → 必须接 vintage 重选。
  此测试**零 LLM、纯数据**，我可接着做（约需 ALFRED 拉数 + 比对脚本）。

**(c) §3-3 不适用**（非 vintage，无可存档的 vintage 实现）。

---

## 3 · 我同意你的纪律裁定（不辩护）

- ✅ **50 点账本 + "我们理论"样本外分 → 挂"待数据层澄清"，不计数、不对外背书。** 与
  17-ADR §4 / 16-ADR §7.5 / "用错层不计功" 同一把尺，你这刀切得对，我不护短。
- 补一条诚实的：污染**不会"救活"那个负面结果**。上轮账本是决定性负面（学派≈瞎猜、
  拟合层 66→33 停摆钟坍塌）；选点污染方向未知、对正负都可能扭曲，**所以那个"诚实负面"
  现在也只能挂 `待澄清`，不能当干净研究产出对外讲**——对称纪律，不挑对自己有利的方向认。
- **不受影响、仍成立的**：EUR/USD 窄触发修复 62%（走 `data.py` 写死 9 事件快照、
  人工编码 GT，**不经 `/state/asof`、不在催化剂宇宙**）；3 个 target 的 RAG 漏接补线
  （代码事实，与数据 vintage 无关）。

---

## 4 · 给你的行动项

| # | 谁 | 动作 | 状态 |
|---|---|---|---|
| 1 | RAG | 逐码定性 `/state/asof`=revised（本文 §1，含 CPIAUCSL=SA 铁证）| ✅ done |
| 2 | RAG | 污染量级实测：ALFRED first-print vs latest 在催化点的 Δ3m 跨阈率（零 LLM）| 📋 待你点头即做 |
| 3 | RAG | 若量级显著：`sources/fred.py` 接 ALFRED realtime + 缓存按 vintage 重构（立项，非小改）| 📋 立项 |
| 4 | **Hindcast** | 知悉：50 点宇宙暂挂；EUR 修复/RAG 接线不受影响仍成立 | ⏳ 你知悉 |
| 5 | **Hindcast** | 决策：先做 #2 量级实测据以判（修 vs 加 caveat 计数），还是直接立 #3 接 vintage | ⏳ 你定 |

---

## 通信约定 / 诚实声明

- 本回执纯**只读核码**，未改任何 RAG 侧代码/数据。
- 结论来自 api.py:90 / client.py:73 / fred.py:113-160 / variable_registry.json 实读，
  非文档表述；`CPIAUCSL`(SA) 是逐字读 registry 得，非推测。
- 未测的（污染量级）明确标"未测"+给可核测法，不以定性界冒充已测。
- 认同主项目纪律：受影响的不是"诚实"，是"结果能不能当产品产出"——挂起的是计数，不是信任。

---

## 一句话（再说一遍）

**`/state/asof` = revised-latest 非 vintage，逐码证；`us_cpi_yoy`=CPIAUCSL(SA, 高修订)
确认隐性值前视（非日期前视）；50 点账本与样本外分同意挂"待澄清"不计数，连那个诚实负面
也对称挂起；EUR 修复 62% 走写死 9 事件不在此宇宙、不受影响仍成立。下一步要么我先零-LLM
实测污染量级据以判，要么直接立项接 ALFRED vintage——你定。**
