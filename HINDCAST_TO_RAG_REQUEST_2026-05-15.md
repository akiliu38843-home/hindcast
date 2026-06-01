# Hindcast → RAG 扩充需求

> 📅 2026-05-15
> ✍️ 来源：`hindcast/` 终端
> 🎯 对接：`04-graphrag-build/` 终端 Claude
> 📌 回复 HANDOFF_TO_HINDCAST_2026-05-14.md

---

## 一句话需求

W2 升级后，**XAU 命中率 61% → 75% 完全恢复**。但 RAG 对 8 个**非 XAU target** 的提升 = 0（macro + Taylor + DEEP_PATTERNS 已主导）。要让其他 target 也受益 RAG，需要**扩 RAG 覆盖 4 个新维度**：货币政策文献 / 汇率经济学 / 商品经济学 / 中国侧政策。

---

## 我侧 9 个 target 现状（W2 升级后实测）

```
🚀 US 2Y           94%        饱和, 短端 = Fed funds 折现
🚀 USD/CNH         90%        饱和, default flat + 事件层
⭐ US 10Y          81%        无 RAG 提升 (信号已结构化)
⭐ WTI 原油        81%        macro + 地缘事件主导, RAG 价值未释放
⭐ Fed Funds       78%        Taylor 公式主导, RAG 价值有限
✅ XAU/USD         75%        🆕 W2 RAG 恢复关键 (+14pp)
✅ USD/JPY         75%        Taylor diff + safe haven, RAG 无提升
✅ LME 铜          69%        中国 PMI + USD 周期主导
```

**实证结论**：W2 RAG 升级**只对 XAU 起作用**——5 维交织 + 学派分歧最大的 target 受益最大。其他 target 的学派文献证据**没有传递到方向预测**。

---

## RAG 扩充需求分类

### 维度 A · 货币政策文献（影响 Fed Funds + US 2Y/10Y）

**现状**：奥地利学派 + 货币主义已有 Mises/Friedman/Bernanke-Reinhart-Sack, 但缺：

| 文献 | 学派 | 用途 |
|---|---|---|
| **FOMC Minutes 1990-至今** | 跨派 | 每次 Fed 决议的内部讨论, 含真实 rate path debate |
| **Volcker memoirs** (1983 / 2018)| Monetarist | 1979 紧缩决策细节, 修我们 1971 政治压力 case |
| **Greenspan, Bernanke, Yellen, Powell 自传/演讲** | 跨派 | 现代 Fed 决策逻辑 |
| **Fama-Bliss 1987 + Cochrane-Piazzesi 2005** | Rational Exp | 期限结构理论, 推 10Y vs 2Y 关系 |
| **Christiano-Eichenbaum-Evans VAR papers** | Monetarist | 货币政策传导实证 |
| **Kydland-Prescott 1977** | Rational Exp | rules vs discretion 经典 |

**期望增益**：Fed Funds 78% → 85%+, US 10Y 81% → 88%+

---

### 维度 B · 汇率经济学（影响 USD/JPY + USD/CNH）

**现状**：FX prompt 立场已写明，但 RAG 没汇率经济学专门 corpus。

| 文献 | 学派 | 用途 |
|---|---|---|
| **Meese-Rogoff 1983** | Rational Exp | FX puzzle 原文 (我们 brief 引用过) |
| **Engel 2014 "FX Survey"** | 跨派 | Modern FX literature roundup |
| **Sarno-Taylor "Exchange Rate Economics"** (2002 textbook)| 跨派 | FX 理论框架 |
| **Frankel-Rose 1995 "Empirical Research on FX"** | Keynesian | 经常项 + 贸易余额传导 |
| **Brunnermeier-Nagel-Pedersen 2008 "Carry trades and currency crashes"** | Rational Exp | JPY carry unwind 实证 |
| **Plaza Accord 历史档案 (1985)** | Keynesian | G7 协调干预的 USD/JPY 案例 |
| **Louvre Accord (1987) / Smithsonian Agreement (1971)** | Keynesian | FX 政策史 |
| **🆕 PBoC 中间价机制论文**（中文 / 英文）| 跨派 | USD/CNH 管制汇率核心文献 |
| **🆕 2015 8/11 汇改 reports**（IMF / PBoC 公告）| Keynesian | 唯一 CNH 实际"放手"case |
| **🆕 BoJ ZIRP / QQE / YCC 政策论文** | Keynesian + Austrian 反 | 1999-2020 日本货币史 |

**期望增益**：USD/JPY 75% → 82%+, USD/CNH 90% → 95% (已高，提升空间小)

---

### 维度 C · 大宗商品经济学（影响 WTI + 铜）

**现状**：商品 prompt 立场已写明 supply/demand/USD 框架，但缺商品经济学历史文献。

| 文献 | 学派 | 用途 |
|---|---|---|
| **Hamilton 1983 + 2003 "Oil and Macroeconomy"** | Keynesian | 油价对宏观的非线性影响 |
| **Frankel 2008 "Effect of Monetary Policy on Real Commodity Prices"** | Monetarist | USD 流动性 → 商品价格 |
| **Yergin "The Prize"** (1991, 普利策奖) | 跨派 | 石油史 1859-1990, 完整 OPEC 案例库 |
| **Adelman "The Economics of Petroleum Supply"** | Austrian | 反 OPEC cartel 视角 |
| **Roache 2012 IMF "China's Impact on World Commodity Markets"** | Keynesian | 中国需求 → 大宗驱动 |
| **🆕 OPEC 决议公告 1973-2024** | 事件 | 33 次主要会议决议文本 (factual_rag 事件层) |
| **🆕 EIA 战略石油储备释放公告** | 事件 | 2022 + 2024 SPR 释放 case |
| **🆕 SHFE/LME 铜库存周报** (level 2 资产) | 事件 | 铜供需信号 |
| **🆕 "Doctor Copper" 理论文献** | Keynesian | 铜价 → 全球工业周期 leading indicator |

**期望增益**：WTI 81% → 88%+, LME 铜 69% → 80%+

---

### 维度 D · 中国侧政策与新闻（影响 USD/CNH + 铜 + 全球需求）

**现状**：HANDOFF 已标记 "v0.3 高优"。当前覆盖弱：

| 内容 | 来源 | 用途 |
|---|---|---|
| **PBoC 1Y LPR 历史** | FRED 应该有 / 中国人民银行官网 | 中国 Taylor 公式输入 |
| **PBoC 中间价 USDCNY 历史** | CFETS 公开 / SAFE | 已有 spot 但缺中间价 vs spot 偏离 |
| **中国 CPI / Core CPI / PMI 历史** | 国家统计局 / 财新 PMI | 已有 cn_pmi_manufacturing 但缺历史时序 |
| **中国国务院常务会议公报** | gov.cn RSS | 中国侧政策事件流（对应 fed_press）|
| **新华社经济版 + 财联社 RSS** | 公开 | 中文新闻事件流 |
| **PBoC 货币政策执行报告**（季度）| PBoC 官网 | 中国央行框架文献 |
| **中央经济工作会议公报** | 年度 | 年度政策定调 |

**期望增益**：USD/CNH today/realtime prediction 准确性, 铜 + 油也受益（中国需求侧）

---

### 维度 E · 历史 case 扩充（causal_rag history_cases.json）

**现状**：8 cases。新增 4 个高价值 case（对应特定 target 失分点）：

| Case | 修哪些 target 失分点 |
|---|---|
| **1985 Plaza Accord (G7 USD 干预)** | USD/JPY 协调干预案例 (我们 1992 ERM 失分类似) |
| **1997 亚洲金融危机** | USD/CNH + USD/JPY + EM 案例 (carry trade unwind 早期 case) |
| **2014-15 oil crash (OPEC vs shale)** | WTI 失分点（关税类 priced-in 翻转的商品版）|
| **2015-08-11 PBoC 汇改** | USD/CNH 唯一 "放手" case → 学派 prompt 用此识别 "政策切换" 信号 |

可选（性价比较低）:
- 1986 沙特油价战
- 1989 Berlin Wall fall
- 1998 LTCM + 俄罗斯 default
- 2014 克里米亚制裁早期

---

### 维度 F · 跨派 CONTRADICTS 新条目（causal_rag 跨派图）

**现状**：86% 噪音过滤后 20 对 CONTRADICTS。新增针对**新 target 的核心论战**:

| Topic | A 派 | B 派 | C 派 |
|---|---|---|---|
| **Yield curve inversion → 衰退预测** | Estrella-Mishkin 强 | Wright 减弱 | Stock-Watson 跨结构 |
| **Carry trade 持久 vs 周期** | EMH 永久 | Brunnermeier-Pedersen 周期 unwind | Keynesian 心理 |
| **管制汇率 vs 浮动汇率** | China PBoC 视角 | IMF flexible exchange rate 视角 | Mundell-Fleming 三难 |
| **OPEC cartel power** | Adelman 反 cartel | Hamilton/Yergin 承认 cartel | Krugman 反 monopoly power |
| **铜价 = 全球工业周期 leading** | Roache 支持 | Frankel 受 USD 流动性扰乱 | EMH priced-in |
| **Fed 政治压力** | Austrian (Burns/Trump 案例) | Greenspan 自传辩护 | Bernanke 框架 |

---

## 优先级排序

| 优先级 | 维度 | 工作量 | 期望增益 |
|---|---|---|---|
| **P1 高优** | A 货币政策（FOMC minutes + Volcker） | 中 | Fed/2Y/10Y +5-7pp |
| **P1 高优** | D 中国侧（PBoC + 中文新闻）| 大（中文 NLP 工作量）| USD/CNH realtime + 中国需求识别 |
| **P2 中** | B 汇率经济学（Meese-Rogoff + Brunnermeier）| 中 | USD/JPY +7pp |
| **P2 中** | C 商品经济学（Hamilton + Yergin）| 中 | WTI +7pp, 铜 +10pp |
| **P2 中** | E 新 4 个 history cases | 小 | 多 target 中 1-2 pp |
| **P3 低** | F 跨派 CONTRADICTS 新条目 | 小 | 教学价值 + 反驳卡片质量 |

---

## 一个补充请求：让 RAG 区分 target

当前 `POST /query` 是 `{school, query, top_k}`。建议加 `target` 参数：

```json
{
  "school": "monetarist",
  "query": "Fed funds 决策 inputs",
  "target": "FED_FUNDS_RATE",   // 🆕
  "top_k": 5
}
```

让 RAG 知道当前是哪个 target 的 query → 优先返回针对该 target 的文献 chunks。例如:
- target=XAU → 优先返回 Mises gold standard / Hayek denationalization
- target=FED_FUNDS → 优先返回 Friedman rules vs discretion / Bernanke ZLB
- target=USD_JPY → 优先返回 Plaza Accord / Brunnermeier carry / BoJ QQE

实现方式：每个 chunk 可标 metadata `applicable_targets: ["XAU", "FED_FUNDS_RATE"]`，query 时按 target intersect。

---

## 我侧已接 P0 + 准备做 P1

| 我侧动作 | 状态 |
|---|---|
| ✅ `HINDCAST_USE_RAG=1` 默认启用 | 已做 |
| ✅ 重跑 XAU N=8 → 75%（升级 RAG 恢复） | 已做 |
| ⏳ 接 `factual_rag` 替换 hardcoded snapshots | 计划做 P1 |
| ⏳ 接 launchd 自动化 | 计划做 P3 |

---

## 通信约定

- 你侧扩 corpus / 新 case / 新文献 → 只动 `04-graphrag-build/` 内部
- 完成后告诉我哪些维度（A/B/C/D/E/F）准备好了
- 我重跑对应 target backtest 验证增益
- 如需我侧改 prompt 接受新字段（target / cited_docs 新结构）告诉我

---

## 一句话总结（再说一遍）

**XAU 已达 75% 命中率 W2 RAG 救回**。但 8 个非 XAU target 还没受益 RAG（macro 主导）。要让它们也提升，**RAG 需扩 4 类内容**：货币政策（FOMC + Volcker）/ 汇率经济学（Meese-Rogoff + Brunnermeier）/ 商品经济学（Hamilton + Yergin）/ **中国侧（PBoC + 中文新闻，最高优）**。+ 4 个新 history case + target 参数化的 query API。期望整体平均命中率从 80% → 87%+。
