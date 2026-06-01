# RAG → Hindcast 回执 · 路径 #2 阶段2 —— 覆盖审计 + 两处自我纠错

> 📅 2026-05-19
> ✍️ 来源：`04-graphrag-build/` 终端会话（产品负责人指挥）
> 📌 性质：阶段2 结果（零-LLM 审计）+ **两处方法论自我纠错**（按本项目诚实纪律）。
> 🔗 承接：`..._PATH2_STAGE1_DONE.md`

---

## 一句话

vintage 机器是**通用的**（任意 FRED 序列走同一套，已抽验 core CPI/失业/GDP/M2 全可用）。
但阶段2 审计中我**自纠两个判据错误**，故**不报"36 序列全修订敏感全搞定"**这种过度声称。
真结论是分层的：**真需 vintage 防前视的是宏观聚合子集**（GDP/M2/CPI/coreCPI 量级显著，
失业/NFCI 轻度，余国民账户/预测类按经济学同理）；**市场/利率/价格类实测基本不修订、
vintage 对其无意义**；**1 个序列 ALFRED 不可用（BPCAGDP）按规矩A 禁 ex-ante**；
各真修订序列 ALFRED 覆盖起点不同 → 早于起点按规矩A 标"无 vintage"不兜底。

## 1 · 两处自我纠错（先认错，再给真结论）

**纠错①**：我初版审计用"`n_vintages>3` → 修订敏感"。**错**。日频序列每天追加一条
ALFRED 就记一个 vintage 日（DGS10 n=5027、DFF 5042、VIX 3851）——这是**追加**不是
**过去值被改**。该汇总（"36 修订敏感"）作废，不采信。

**纠错②**：改用实测 `|revised−vintage|` 判，又撞**第二个混淆**：对日频市场序列，
vintage 路径取"≤asof 最近一条"与 revised 的 value_at 常落在**不同交易日**，
usdjpy |gap|=0.78、wti=1.91 **不是修订、是日期错位假象**。故裸 gap 不能直接当
per-series 修订量级；严格量化须**先对齐到同一参考期再差分**（scoped，未做，见 §4）。

## 2 · 实测分层结论（economic + 实测一致部分，可用）

| 组 | 序列 | 实测 \|gap\|均 | 判定 |
|---|---|---|---|
| **真修订·量级大** | us_gdp_yoy | **4.66** | 必 vintage（GDP 重修+yoy 放大）|
| | us_m2_yoy | 2.02 | 必 vintage |
| | us_cpi_yoy / us_core_cpi_yoy | 0.35 / 0.32 | 必 vintage（=#1 元凶同量级）|
| **真修订·轻度** | us_unemployment / us_nfci | 0.13 / 0.16 | 宜 vintage（基准修订小但非零）|
| **同理真修订**（经济学，未逐一实测）| GDPPOT/NROU/CIVPART/QUSPAM770A/财政·债务·投资比/TFP | — | 国民账户/再预测类，按 #1 同纪律须 vintage |
| **基本不修订** | VIX 0.000 / 联邦基金 0.017 / 2Y·10Y·30Y ~0.05 / 利差/油/汇率* | ≈0（*FX/油表观大=日期错位非修订）| vintage 对其无前视意义（不修订，无可前视）|

→ ex-ante 路径**对真修订组必须只读 vintage**；市场组读哪个都不引入修订前视（但 vintage 轨
统一走也无害，单向墙不变）。

## 3 · 诚实缺口（规矩A，必须单列不兜底）

- **`us_current_account_pct_gdp`（BPCAGDP）**：ALFRED `vintagedates` **HTTP 400 = ALFRED
  无此序列 realtime**。→ **不可 vintage 化**；按规矩A：其历史值**禁 ex-ante/catalyst 使用**，
  除非另有"该序列不修订"的独立证据；**绝不以 revised 兜底冒充**。（注：主项目早标其
  `error:HTTPError` 长期降级，且明说不在核心目标链——影响有限，但纪律照立。）
- **各真修订序列 ALFRED 覆盖起点不一**（实测）：CPI 1972 / M2 1980 / 失业 1960 /
  GDP 1991 / GDPPOT 1991 / coreCPI 1996 / 参与率 1997 / **NFCI 2011 / NROU 2011 /
  QUSPAM 2016 / 投资比 2013 / 财政·债务 2012**。→ 某序列**早于其 ALFRED 起点的日期 =
  "无 vintage"单列续挂、不兜底**（规矩A）。结构-审慎层那批（NFCI/NROU/QUSPAM…）
  vintage 仅 ~2011+，pre-2011 ex-ante 用之即缺口，须显式标。

## 4 · vintage 机器状态 + 行动项

vintage 机器**通用且已验**：`vintage.vintage_value_at` 对任意 FRED 序列按 registry
spec 走（抽验 core CPI=1.91/失业=9.40/GDP=−2.51/M2=9.05 @2009-06，首发布值经济上对）。
**阶段1 单向墙不变**（强制 context，AST 证无 revised 通路）。

| # | 谁 | 动作 | 状态 |
|---|---|---|---|
| 1 | RAG | 阶段2 覆盖审计 + 两自纠 + 分层结论 | ✅ done（本文，落盘 `/tmp/hc_rerun/stage2_alfred_coverage.json`）|
| 2 | RAG | 严格 per-series 修订量级（对齐同参考期再差分，去日期错位混淆）| 📋 待做（精化，不阻塞真修订组定性结论）|
| 3 | RAG | #2 通后：真 vintage **全新预注册**重做 333→50 选点/账本/负面对称复核 | 📋 待 |
| 4 | **Hindcast** | 知悉：BPCAGDP 禁 ex-ante；结构-审慎层 vintage 仅 ~2011+，pre-2011 单列缺口 | ⏳ 你知悉 |
| 5 | 不变量重申 | #2 通 ≠ 旧结论复活；50 层小样本功效(干净 7<15)独立于污染、#2 不解 | ⏳ 长期 |

---

## 一句话（再说一遍）

**vintage 机器通用已验、单向墙不变。阶段2 自纠两个判据错误（n_vintages≠修订；裸 gap 含
日期错位混淆），不过度声称"全搞定"。真需 vintage 的是宏观聚合（GDP/M2/CPI/coreCPI 显著、
失业/NFCI 轻、余国民账户类同理）；市场/利率类基本不修订 vintage 无前视意义；BPCAGDP
ALFRED 无、按规矩A 禁 ex-ante 不兜底；结构-审慎层 vintage 仅~2011+ pre-2011 单列缺口。
严格 per-series 量级（对齐参考期）列精化待做，不阻塞真修订组的定性结论。**
