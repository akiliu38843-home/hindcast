# ADR-015 · 新 target 扩展的两类失败模式（负面证据沉淀）

> **状态**: Accepted（负面结果沉淀）— 2026-05-15
> **触发**: Phase 4 扩展中两个 target 连续 FAIL W3——
>   - §1-6: 「US 2s10s 利差」朴素算术派生 **44% FAIL**
>   - §7: 「EUR/USD」全 4 学派方向预测 **38% FAIL**（不同失败类）
> **哲学一致性**: 延续 [11-ADR-HONEST-BASELINE](./11-ADR-HONEST-BASELINE.md) — 诚实记录失败优于粉饰过线
> **关联**: [12-ADR-MULTI-TARGET-FRAMEWORK](./12-ADR-MULTI-TARGET-FRAMEWORK.md) · [13-ADR-PHYSICAL-REALITY-ANCHORS](./13-ADR-PHYSICAL-REALITY-ANCHORS.md) · [14-ROADMAP-TARGET-ITERATION](./14-ROADMAP-TARGET-ITERATION.md)

---

## 1. 假设与做法

14-ROADMAP §4a 假设：**从已有 target 预测「算术组合」可零成本派生新 target**。
首个试验：`2s10s = US10Y − US2Y`，方向 = 斜率变化。

实现（`derived.py`）：
- 复用 `predict_yield(US_2Y)` + `predict_yield(US_10Y)`
- 对每个学派取 `dir`（权威）× `mean(|range_bps|)`（幅度）→ 平均 signed Δ
- `Δspread = E[Δ10Y] − E[Δ2Y]`，±8 bps 阈值分类 steepen/flatten/flat
- GT 从 `YIELD_GROUND_TRUTH` 确定性派生（`Δ10Y.actual_bps − Δ2Y.actual_bps`）

## 2. 结果：44% FAIL

| 时点 | 预测 | 派生 GT | 命中 |
|---|---|---|---|
| 1971 Nixon | down/down | up/up | ❌❌ |
| 1973 Oil | flat/up | down/down | ❌❌ |
| 1979 Volcker | down/down | down/down | ✅✅ |
| 1992 ERM | down/down | flat/up | ❌❌ |
| 2008 Lehman | flat/flat | up/up | ❌❌ |
| 2018 Trade War | flat/flat | flat/flat | ✅✅ |
| 2020 COVID | flat/flat | flat/up | ✅❌ |
| 2022 Russia | down/down | down/down | ✅✅ |

**T+5 50% / T+20 38% / 合计 7/16 = 44% → ❌ FAIL W3**（GT 派生逻辑本身经济学合理，已 smoke test 通过）

## 3. 根因

> **2s10s 方向不是两个「方向+幅度」噪声预测的朴素算术差。当 2Y/10Y 同向时，斜率取决于「哪条腿动得快」，而 LLM 的 `range_bps` 幅度估计未校准。**

- 模型抓得住**强、单向**信号：1979 Volcker（bear flatten）、2022 加息（flatten）、2018（flat）
- 模型全错**相对幅度**主导的 case：
  - 1971 Nixon：2Y −30 vs 10Y −15 → 前端跌得多 → 实际 steepen，模型给 flatten
  - 2008 Lehman：2Y −55 vs 10Y −20 → 前端崩 → bull steepen，模型给 flat（两腿都 down，bps 估成相近）
- `dir` 字段精度高（2Y 94% / 10Y 81%），但 `range_bps` 是 LLM 顺带产出的**未校准副产品**，不能承担"决定相对幅度"的权重

## 4. 决策

1. **不修补 2s10s 强行过线**（用户明确选择）。粉饰一个绿灯 gate 违背 11-ADR 诚实基线。
2. **保留 `derived.py` 与失败记录**作为负面证据，不删除。
3. **结构化修法存档（不实施）**，供未来需要时取用：

   > 2Y ≈ Fed funds 路径折现（前端锚定），10Y 更黏。斜率方向其实由 **Fed 政策路径符号**决定：
   > Fed 降息/危机 → 前端跌得快 → steepen；Fed 加息/通胀 → 前端涨得快 → flatten；hold → flat。
   > 即：从已有 `predict_policy_rate`（Fed Funds, 78%）派生 2s10s，而非朴素 2Y/10Y bps 相减。
   > GT-proxy 估算 ~12/16 = 75%（受 Fed 预测 78% 精度上界约束）。

## 5. 沉淀的方法论原则

> **派生 target 必须派生自「高精度、语义对齐」的上游字段，而非「噪声副产品字段」。**
>
> - ✅ 可派生：上游是结构化、被验证的方向预测（如 Fed Funds 动作 → 2s10s 斜率）
> - ❌ 不可派生：依赖上游预测的未校准数值副产品（如 LLM 顺带给的 bps 区间相减）
>
> 14-ROADMAP §4a「算术派生 = 零成本」的假设**部分证伪**：算术形式零成本，但若依赖未校准数值则**精度不达标**。真正零成本可靠的派生，要求上游字段本身就是被 W3 验证过的方向信号。

---

## 7. 第二类失败：EUR/USD 单调偏置 + 注入信号无区分力（38% FAIL）

### 7.1 做法

Phase 4c-EUR/USD：完整 4 学派方向预测（非派生），复用 USD/JPY 88% 的机制——
独立学派立场 prose + 13-ADR Europe 物理锚 + Pattern 7（EUR 能源冲击）+ 在 EUR/USD 路径
显式注入 US-EU Taylor differential（因 state.py 那段渲染对 FX 是死代码，见 §7.4）。
GT 诚实只取 EUR 诞生后 4 点（2008/2018/2020/2022）。

### 7.2 结果：3/8 = 38% FAIL

| 时点 | 预测 | GT | 命中 |
|---|---|---|---|
| 2008 Lehman | down/down | up/down | ❌/✅ |
| 2018 Trade War | down/down | flat/flat | ❌/❌ |
| 2020 COVID | down/down | up/up | ❌/❌ |
| 2022 Russia | down/down | down/down | ✅/✅ |

4 学派对每个时点**全给 down**——单调下行偏置。

### 7.3 根因（与 §3 不同的失败类）

1. **注入信号在样本内无区分力**：US-EU Taylor diff 在这 4 点**全为正**（+1.65/+1.70/+1.85/+3.15）→ 永远指向"USD 升值压力 → EUR/USD down"。喂给学派一个单向信号 → 预测塌缩成"永远 down"。（非 GT 造假——诚实观察到注入信号单向）
2. **漏危机期非对称性**：2008 T+5 / 2020 GT=up，因为**危机时 Fed 降息空间 > ECB（ECB 常已在 ZLB），Fed 降得更快 → USD 短期走弱 → EUR/USD up**。学派只看利差**水平**，没看相对**降息速度**。
3. **漏 flat regime**：2018 GT flat/flat（利差发散在 20 日窗外才兑现），Pattern 3 弱信号规则又一次未被遵守（与 1992 ERM 未修同源）。

与原 USD/JPY 2022 失败**镜像同构**：那时"JPY 避险→永远 down"，这里"Taylor diff+危机→永远 down"。本质都是没抓住**危机期由相对货币宽松速度而非利差水平主导**。

### 7.4 顺带发现的架构 quirk（未修，候选未来 ADR）

`state.py:format_for_prompt` 中 CN/JP/EU macro + Taylor differential 渲染块**嵌套在 `if self.prior_section:`** 之下（XAU 集成专用）。FX 路径不设 prior_section → **该块对 USD/JPY / USD/CNH 是死代码**。USD/JPY 88% 是靠学派 prose + US macro + 物理锚 + 事件窗达成的，并未真正用到计算出的 US-JP Taylor diff。
- 本次 EUR/USD 用 `fx.py:_user_prompt` 目标特定注入绕过，**未动死代码**（改它会改 USD/JPY/CNH prompt → 回归风险）
- 候选未来修复：把该块移出 prior_section 条件，对所有 FX 渲染，再回归测全 FX target

### 7.5 一个真实正面点

**2022 俄乌 EUR/USD down/down 完全命中**——13-ADR Europe 物理锚（能源依赖俄罗斯）的 showcase，与 USD/JPY 2022 同期大涨**同构验证**。方法论上最重要的 case 抓对，尽管 gate 未过。

### 7.6 候选结构化修法（存档，未实施）

> 加 Pattern：危机期（VIX↑/系统性事件）若 Fed 降息空间 > ECB → **T+5 EUR/USD up**（USD 短弱），**T+20 flight-to-USD 后置**。
> 风险：与 §4 的 2s10s 修法、JPY Pattern 7 同样的过度修正风险——窄触发是前提。

---

## 8. 沉淀：新 target 扩展的失败分类学

| 失败类 | 案例 | 根因 | 通用教训 |
|---|---|---|---|
| **A 数值副产品派生** | 2s10s 44% | 依赖 LLM 未校准 bps 相减 | 派生须自高精度语义对齐字段 |
| **B 单调偏置 + 无区分注入信号** | EUR/USD 38% | 注入信号样本内单向 + 漏机制非对称性 | 注入信号须在样本内有方向变化；危机期看"速度"非"水平" |

二者共性：**新 target 的成败不取决于框架能否套用，而取决于该 target 的"判别信号"是否在样本内具备区分力 + 是否捕捉了机制的非对称性**。延续 12-ADR「成功取决于方法论分类正确性」结论。

---

## 10. 第三类失败（最重大）：事件选择偏差 —— 连续回测揭穿虚高分数

### 10.1 做法

用户提出："既然有戏剧性事件了，测一段相对平稳/连续的时期。" 新建 `continuous.py`：
factual_rag `/state/asof` 喂任意历史日期的经济状态，用 D / D+7 / D+30 三次价格点位
自动重建涨跌答案。对 **USD/JPY** 跑 **2016-06 → 2018-01 月度 20 个点**（连续、无挑选）。

### 10.2 结果：88% → 30%（坍塌）

| 测法 | 命中率 |
|---|---|
| 9 个戏剧性事件（v0.5.5）| **88%** |
| 连续 20 个月（无选择偏差）| **12/40 = 30%** ❌ |

20 个月里 T+5 预测 18 次"up"、T+20 预测 19 次"up"；真实分布 T+5 {up6/down10/flat4}。
**又是单调偏置**（认死"Fed 加息→USD 涨→USD/JPY 涨"，不随月份调整），与 §7 EUR/USD 同病。

### 10.3 核心结论

> **9 个戏剧性事件的高分（USD/JPY 88% 等）含严重"事件选择偏差"。** 手挑的危机时点恰好与系统的单调叙事方向一致（危机→大波动→偏置方向碰巧对），掩盖了它在普通月份的真实水平。连续无偏样本一测，坍塌到 30%（≈ 比乱猜还差，因为单调偏置在震荡市被反复打脸）。
>
> **整张报告卡的"11 个 PASS"严重存疑** —— 它们都基于同一套 9 事件方法，大概率同样虚高。

### 10.4 诚实区分：真实信号 vs 混淆项

- **真实信号（主）**：宏观确实变化了（Fed funds 0.75→1.5、收益率上行，甚至本身偏向"USD 强"），但 USD/JPY 实际是 105–118 区间震荡。模型死守 Fed-加息叙事，**不会处理"非危机期 FX 常是区间震荡/regime 切换"**——这是真实模型缺陷，非纯数据假象。
- **混淆项（次，须诚实声明）**：14 个缓变结构变量本试点用 2018-03 定值（factual_rag 无这些字段）。冻结输入会**放大**单调性。但宏观字段是真实变动的、甚至指向 up，实际却震荡 → 主因仍是模型缺陷，冻结只是次要放大器。要彻底排除该混淆，需为结构变量接真实时变数据源。

### 10.5 方法论定论（升级 §8 表）

| 失败类 | 案例 | 根因 |
|---|---|---|
| A 数值副产品派生 | 2s10s 44% | LLM 未校准 bps 相减 |
| B 单调偏置 + 注入信号无区分力 | EUR/USD 38% | 注入信号样本内单向 |
| **C 事件选择偏差** | **USD/JPY 88%→30%** | **手挑戏剧性事件 = 选择偏差，掩盖普通期单调偏置** |

> **最高阶教训**：W3 hard gate 必须建立在**连续无偏样本**上，而非手挑事件。9 事件回测只能作"危机响应"专项，不能作整体能力背书。这是对 11-ADR 诚实基线的最强一次实证延伸——连"诚实命中"本身都可能被采样方式系统性夸大。

### 10.6 不补丁、不删码

`continuous.py` 与本结果保留为负面证据。不调阈值/不挑窗口去美化 30%（延续用户一贯偏好）。

---

## 9. 对 ROADMAP 的影响

- Phase 4a「2s10s」：**朴素派生 FAIL（44%）→ 结构化修法存档未实施**
- Phase 4a「10Y 实际利率交叉验证」：同理高风险（依赖 BEI bps 相减）→ 降级不做
- Phase 4c「EUR/USD」：**FAIL（38%）→ 代码保留, 2022 showcase 正面, 结构化修法存档**
- 连续两个新 target FAIL → **下一步不再盲目加 target**：优先回到 #96（RAG 索引完成后接 fx.py，看 RAG 证据能否破单调偏置）或重评 14-ROADMAP 假设
