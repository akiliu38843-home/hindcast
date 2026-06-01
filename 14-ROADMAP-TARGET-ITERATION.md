# ROADMAP · 预测指标迭代路线（Phase 4+）

> 📅 2026-05-15
> 🎯 一句话：**由易到难补全"通往 XAU 的因果链缺口"——简单指标作为 prior 服务复杂指标，最终全部汇入 XAU 集成预测**
> 关联：[12-ADR-MULTI-TARGET-FRAMEWORK](./12-ADR-MULTI-TARGET-FRAMEWORK.md) · [13-ADR-PHYSICAL-REALITY-ANCHORS](./13-ADR-PHYSICAL-REALITY-ANCHORS.md)

---

## 1. 现状盘点（12 target 全 PASS W3）

| 方法论类 | target | 命中率 |
|---|---|---|
| 强因果（央行+短端）| US 2Y / Fed Funds | 94% / 78% |
| 派生锚定（长端+商品）| US 10Y / WTI / LME 铜 | 81% / 81% / 69% |
| 桥梁（→XAU）| TIPS / BEI / DXY | 75% / 75% / 69% |
| 结构化叙事 | XAU/USD | 75% |
| FX | USD/JPY / USD/CNH | 88% / 90% |

## 2. 关键缺口诊断

现有 XAU 集成公式：
```
XAU = -TIPS×β1 + BEI×β2 + (-DXY)×β3 + GPR×β4 + 央行购金×β5
```

**逐项追因，发现 4 个断链**：

| 断链 | 问题 | 杠杆 |
|---|---|---|
| 🔴 **DXY 没有上游** | DXY 直接预测，但 DXY = EUR 57.6% + JPY 13.6% + GBP/CAD/SEK/CHF。**EUR/USD（最大权重）根本没预测** | 极高 |
| 🔴 **BEI 没有上游** | BEI = 通胀预期，但 **CPI print（月度）没预测**，BEI 靠学派猜 | 高 |
| 🟡 **GPR/safe-haven 无开关** | XAU 第 4 项靠避险，但"系统性避险何时开启"无量化指标（衰退概率/信用利差/VIX 都没预测）| 高 |
| 🟡 **央行购金量是输入非预测** | XAU 第 5 项 A4 变量当输入用，没作为 target 预测 | 中 |

## 3. 依赖 DAG（简单 → 复杂，全部汇入 XAU）

```
强因果(易)              派生(中)             结构化(难)          终极集成
─────────              ───────             ─────────          ────────
CPI print ──┐
通胀预期 ────┼──→ BEI ──┐
            │          ├──→ TIPS(实际利率)─┐
US 2Y ──┐   │          │                  │
        ├───┼→ 2s10s ──┤                  │
US 10Y ─┘   │          │                  ├──→ XAU 集成 v2
Fed Funds ──┘          │                  │
                       │                  │
EUR/USD ──┐            │                  │
GBP/USD ──┼──→ DXY ────┤                  │
USD/JPY ──┘            │                  │
                       │                  │
ISM PMI ──┐            │                  │
初请失业 ──┼→ 衰退概率 ─┼→ safe-haven开关 ─┤
HY 利差 ──┤            │                  │
2s10s ────┘            │                  │
WTI/Brent → 能源冲击 ───┘                  │
央行购金量 ────────────────────────────────┘
```

---

## 4. 分期路线（Phase 4a → 4e，由易到难）

### Phase 4a · 算术派生（已试验 → ⚠️ 部分证伪，见 15-ADR）

从**已有预测组合**直接算出。**实测结论：朴素算术派生不达标**。

| target | 公式 | 实测 | 状态 |
|---|---|---|---|
| **2s10s 利差** | = US10Y − US2Y（朴素 bps 相减）| **44% FAIL W3** | ❌ 朴素派生失败；结构化修法（从 Fed Funds 预测派生，~75%）存档未实施 |
| **10Y 实际利率（交叉验证）** | = US10Y − BEI | 未跑 | 降级（同样依赖 bps 副产品相减，高风险）|

> ⚠️ **关键教训（[15-ADR](./15-ADR-DERIVED-TARGET-LIMITS.md)）**：派生 target 必须派生自「高精度、语义对齐」的上游字段（如 Fed Funds 动作方向），**不能**依赖上游预测的未校准数值副产品（LLM 顺带给的 bps 区间）。"算术派生 = 零成本"假设部分证伪。
> → 路线重心前移到 **Phase 4c-EUR/USD**（独立 4 学派方向预测，方法论更稳）。

### Phase 4b · 强因果新目标（易，规则/均值回归驱动）

高频经济数据 print 方向，**强 mean-reverting + 季节性/基数效应**，方法论类似 Fed Funds（公式可锚）。

| target | 难度 | 服务于 | 数据 |
|---|---|---|---|
| **US CPI MoM/YoY 方向**（月度 print）| 易 | BEI → TIPS → XAU；Fed Funds | 已有 cpi_headline_yoy，需加历史 print 序列 |
| **ISM 制造业 PMI 方向** | 易 | Fed Funds、LME 铜、GDP | 已有 cn_pmi，需加 US ISM 字段 |
| **美国初请失业金方向** | 易 | Fed Funds（劳动力高频信号）| 需新 macro 字段 |

> 方法论关键：CPI print **不是**自由市场变量，是"基数效应 + 季节调整 + 能源传导"的**半确定性变量** → default 用基数效应锚，事件层修正（类似 USD/CNH 的 default + event_mod 思路）。

### Phase 4c · 派生市场目标（中，锚定强因果，补 XAU 链）

**最高杠杆在这里**——补 DXY 的上游。

> ⚠️ **EUR/USD 已试验 → 38% FAIL W3**（[15-ADR §7](./15-ADR-DERIVED-TARGET-LIMITS.md)）。
> 根因：注入的 US-EU Taylor diff 在样本内单向（全正）无区分力 + 学派漏"危机期 Fed 降息速度>ECB"非对称性 → 单调 down 偏置。
> 2022 俄乌 down/down 命中（13-ADR Europe 能源锚 showcase 正面）。代码保留，结构化修法存档未实施。

| target | 难度 | 服务于 | 方法论 |
|---|---|---|---|
| 🔴 ~~**EUR/USD 方向**~~ | 中 | **DXY（57.6% 权重）→ XAU** | ❌ 38% FAIL（单调偏置）；结构化修法（危机降息速度 Pattern）存档 |
| **GBP/USD 方向** | 中 | DXY 次要权重 | 派生：US-UK Taylor diff |
| **VIX regime**（low/elevated/crisis 三态）| 中 | USD/JPY carry、XAU safe-haven | 状态变量（非方向）：VIX>30 触发 carry unwind + 避险开关 |
| **HY 信用利差方向** | 中 | 衰退概率 → yields + XAU | 派生：利差走阔=衰退预期，feed 4d |
| **Brent 原油方向** | 中 | 能源冲击 → JPY/EUR 传导（13-ADR Pattern 6）| 派生：= WTI + Brent-WTI 价差，地缘溢价 |

> EUR/USD 是**整条路线的关键节点**：它一通，DXY 有了真上游，XAU 第 3 项才扎实。建议 Phase 4c 第一个做 EUR/USD。

### Phase 4d · 结构化多维（难，需多 prior 协同）

需要 4a-4c 的输出作为 prior 注入（类似当前 XAU 注入 TIPS/BEI/DXY prior）。

| target | 难度 | 依赖的 prior | 服务于 |
|---|---|---|---|
| **美国衰退概率（0-1，未来 12M）** | 难 | 2s10s + HY 利差 + 初请 + PMI | **XAU 总避险开关**（量化第 4 项 GPR/safe-haven）|
| **XAG/USD 白银方向** | 难 | XAU prior + LME 铜 prior（白银=贵金属+工业双属性）| 与 XAU 互验 + XAU/XAG 比价信号 |
| **美债期限溢价（term premium）** | 难 | 2Y + 10Y + 通胀预期 + 衰退概率 | 精修 TIPS/10Y |
| **全球央行年购金量方向** | 难 | C3 武器化金融 + GPR + 储备多元化 | XAU 公式**第 5 项**（目前是输入，转为预测）|

### Phase 4e · 终极集成（XAU 预测 v2）

把 4a-4d 全链作为 prior 注入 XAU：
```
XAU v2 = f(
  -TIPS[← BEI ← CPI print],
  +BEI[← CPI print],
  -DXY[← EUR/USD + GBP/USD + USD/JPY],
  +safe_haven_switch[← 衰退概率 ← 2s10s+HY+初请+PMI],
  +央行购金量[预测而非输入]
)
```
预期：XAU 75% → 目标 85%+（每个 prior 从"学派猜"变成"链式预测值"）。

---

## 5. 优先级与节奏建议

| 优先级 | Phase | 理由 | 工作量 |
|---|---|---|---|
| **P0 立即** | 4a 算术派生 | 零 LLM 成本，立刻给 4d 喂输入 | ~1 天 |
| **P1 高** | 4c-EUR/USD | 单点最高杠杆（DXY 真上游 → XAU 第 3 项）| ~2 天 |
| **P1 高** | 4b CPI print | BEI 真上游 → XAU 第 2 项 | ~2 天 |
| **P2 中** | 4c 其余（VIX/HY/Brent/GBP）| 补全派生层 | ~4 天 |
| **P2 中** | 4d 衰退概率 | XAU 避险开关量化 | ~3 天（依赖 4a+4c）|
| **P3 收口** | 4e XAU v2 集成 | 全链 prior 注入 | ~2 天 |

## 6. 与 RAG 终端的耦合

- EUR/USD / GBP/USD：需 RAG 加 ECB/BoE 政策文献（类似已交付的 FOMC minutes）→ 下一份 RAG 需求文档列入
- 衰退概率：复用 RAG 已交付的 yield curve inversion CONTRADICTS 论战（F 维度第 1 条）
- 央行购金量：需 RAG 加 World Gold Council 报告 + 储备多元化文献
- **不阻塞**：4a/4b/4c-EUR 用现有 macro + Taylor 框架即可起步，RAG 增益后置

## 7. 一句话结论

> **路线核心不是"多加 target"，是补全 XAU 因果链的 4 个断点（DXY←EUR/USD、BEI←CPI、safe-haven←衰退概率、第5项←央行购金）。由易到难：先零成本算术派生（4a），再单点最高杠杆 EUR/USD（4c），最后全链汇入 XAU v2（4e）。**
