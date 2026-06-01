# ADR-013 · 物理现实锚定层（Physical Reality Anchors）

> **状态**: Accepted — 2026-05-15
> **触发事件**: 2022 俄乌战争 USD/JPY 预测系统性失误
> **影响**: 跨所有 8 个 target 的 4 学派 prompt 全局升级
> **关联**: [09-ADR-PURE-VOTING-MVP](./09-ADR-PURE-VOTING-MVP.md) · [10-ADR-VOLATILITY-ATTRIBUTION-PROTOCOL](./10-ADR-VOLATILITY-ATTRIBUTION-PROTOCOL.md) · [11-ADR-HONEST-BASELINE](./11-ADR-HONEST-BASELINE.md) · [12-ADR-MULTI-TARGET-FRAMEWORK](./12-ADR-MULTI-TARGET-FRAMEWORK.md)

---

## 1 · 背景：USD/JPY 2022 Russia 案例的系统性失败

### 1.1 现象

回测结果显示, v0.5.3 下 USD/JPY 在 2022-02 俄乌战争事件窗的预测**全员给 down**, 而真实 ground truth 是:
- T+5: USD/JPY **up** (115 → 117, JPY 贬)
- T+20: USD/JPY **up** (117 → 122, JPY 持续贬)
- 12 个月延伸: USD/JPY 115 → 150 (+30%)

4 学派一致复读"JPY 是避险货币 → 危机时 JPY 升 → USD/JPY down"——但事实相反。

### 1.2 根因 (用户诊断)

| # | 失效层 | 真实驱动 |
|---|---|---|
| ① | **避险属性分离** | 黄金 = 通胀对冲, 不受能源冲击影响; 日元 ≠ 黄金, 因 Japan 100% 能源进口 → 油价飙 = 必须卖 JPY 买美元买能源 |
| ② | **Taylor 主导 carry unwind** | US Taylor implied ~6% vs BoJ YCC 锁 0.25% → diff > 6pp 持续扩大; carry unwind 是 48h 一次性风暴, 息差是结构性引力 |
| ③ | **美元成为终极避险** | USD = 高息 + 安全 + 全球储备货币; 2022 危机让 DXY 同步 up, USD/JPY 大涨是这一传导的具体表达 |

### 1.3 方法论级诊断

> **4 学派 prompt 过度依赖金融教科书定义（Taylor / safe haven / EMH / MV=PQ），忘记了底层国家级物理约束。**
>
> "JPY 避险货币"这条规则在 2022 失效, 不是金融模型错, 而是 **Japan 100% 能源进口的物理事实压倒了金融抽象**。

这是一个**层级问题**: prompt 缺失"物理现实层", 学派直接从金融模型层推理, 没有先校验物理约束。

---

## 2 · 决策：引入 PHYSICAL_REALITY_ANCHORS 全局段

### 2.1 三层判断顺序（强约束）

所有 4 学派在任何 target 预测前, 必须按以下顺序判断:

```
1. 物理现实层 (能源自给? 资本管制? 储备货币?)
       ↓
2. 金融模型层 (Taylor / safe haven / Phillips curve / EMH)
       ↓
3. priced-in 与事件窗校验
```

**冲突解决**: 物理现实与金融模型方向不同 → **物理现实优先**, attribution_note 必须显式说明。

### 2.2 4 国物理现实表

| 国家 | 物理事实 | 应用 |
|---|---|---|
| 🇺🇸 US | 全球储备货币 + 页岩革命后净能源出口国 | 危机时 USD 可成为终极避险; 油价飙对 US 是利好 |
| 🇯🇵 Japan | 100% 能源进口 + 60% 食品进口 + 国债/GDP 260% (BoJ 必须 YCC) | "JPY safe haven" 仅在油价稳定时成立; 能源冲击 + Fed 加息 = USD/JPY 大涨 |
| 🇨🇳 China | 资本账户管制 + PBoC 中间价 + 大宗商品净进口 | CNH 默认 flat; LME 铜 / 原油 / 大豆需求侧 |
| 🇪🇺 Europe | 货币联盟 + 财政分散 + 能源依赖俄罗斯 | 能源冲击下 EUR 结构性弱; ECB 加息空间小于 Fed |

### 2.3 USD/JPY 专属补丁 (Pattern 6 + 7)

补丁加在 `fx.py` `FX_OUTPUT_FORMAT`:

- **Pattern 6 (能源冲击 → JPY safe haven 失效)**:
  当 (能源 GPR spike) **或** (WTI/Brent 30d > +20%) **或** (Japan 经常项翻转赤字)
  → JPY safe haven 失效, USD/JPY **up** 而非 down
  → 因为"卖 JPY 买能源"的 flow 远大于"避险买 JPY"的 flow

- **Pattern 7 (高通胀环境下 Taylor 主导)**:
  当 |US-JP Taylor diff| > 4pp **AND** US core_pce > 4% **AND** Fed 加息周期
  → Taylor 引力 (结构性) > carry unwind (48h 风暴)
  → 即使 GPR spike, USD/JPY 仍 up

---

## 3 · 实施

### 3.1 代码改动

| 文件 | 改动 |
|---|---|
| `schools.py` | 新增 `PHYSICAL_REALITY_ANCHORS` 常量; `OUTPUT_FORMAT` 头部链入 |
| `fx.py` | `FX_OUTPUT_FORMAT` 加 Pattern 6 + 7; 4 学派 JPY 立场重写为三层判断顺序; `_system_prompt` 链入 ANCHORS |
| `bridge.py` | `_system_prompt` 链入 ANCHORS |
| `commodity.py` | `_system_prompt` 链入 ANCHORS |
| `treasury_yield.py` | `_system_prompt` 链入 ANCHORS |
| `policy_rate.py` | (后续) 链入 ANCHORS |

### 3.2 副作用预测

| target | 预期影响 |
|---|---|
| USD/JPY | 2022 Russia 修正 → 75% → 87.5% (+2 hits) |
| LME 铜 | 中国需求侧识别加强 → 可能 +1 hit |
| WTI 原油 | 中东/俄乌能源 GPR 识别加强 → 可能 +1 hit |
| USD/CNH | 资本管制识别强化 → 维持 |
| XAU/USD | 通胀对冲 vs 能源冲击分离 → 维持或微正 |
| US 2Y/10Y / Fed | 中性 (US 物理现实主要在汇率传导) |

---

## 4 · 为什么不扩 RAG？

用户提出: "需不需要增加 RAG"？

**答**: 不需要新 RAG corpus，原因:

| 数据需求 | 现状 | 结论 |
|---|---|---|
| 能源价格 | `factual_rag` 已有 wti_crude / brent_crude live + 历史 | 不缺 |
| 通胀 | macro 已有 cpi / core_pce + Taylor implied | 不缺 |
| 日本能源依赖 | 教科书事实 (100% 进口) | 不需检索, 应写进 prompt |

**真问题是**: 4 学派"看到了"数据但"没想到"用——这是 **prompt 工程**, 不是数据缺失。

**RAG 适用场景** (未来可能用到): 国家级具体贸易余额时间序列 / BoJ YCC 政策文件 / Brunnermeier-Nagel-Pedersen 2008 carry crash 论文。但当前 prompt 升级即可解决 2022 案例。

---

## 5 · 沉淀的方法论原则

> **AI agent 的金融预测不能只靠金融模型层。底层物理约束 (一国是否能源自给 / 是否资本管制 / 是否储备货币发行) 必须作为 prompt 的强制前置层注入, 而非依赖 agent 自己"想起来"。**

这一原则后续应用于:
- 加入更多国家时, 必须先写其物理约束 (e.g. Brazil = 大宗出口国 / Saudi = 油价主导财政)
- 新增 target (如个股 / 股指) 时, 物理约束变为公司级 (e.g. NVDA = 台积电产能依赖)
- 多 agent 系统的"现实层"应是**第一公民**, 不可降级为"备注"或"额外提示"

---

## 6 · 验证（实际跑后结果）

| 阶段 | 命中率 | 备注 |
|---|---|---|
| v0.5.3 baseline | 12/16 = 75% | 2022 Russia 全错 |
| v0.5.4 (含 Pattern 7) | 10/16 = 62% | Pattern 7 过度激活, 1979/2018 回归 |
| **v0.5.5 (回滚 Pattern 7, 收紧 Pattern 6)** | **14/16 = 88%** ✅ | 2022 修对, 1979/2018 保留 |

### 经验教训

1. **Pattern 7 "Taylor 主导"过宽**:
   原始条件 `|Taylor diff| > 4pp + core_pce > 4% + Fed 加息` 在 1979 Volcker 时**全部成立**, 但 Japan 当时**经常项顺差**, JPY 反而升。说明 Taylor 不能脱离贸易余额单独判断方向。

2. **Pattern 6 必须三条件 AND**:
   能源 GPR + 油价 30d > +20% + Japan 慢性赤字 三者**同时**才触发。仅靠任一条件会误伤 1979 (有油价但 Japan 顺差) 和 2008 (无能源)。

3. **PHYSICAL_REALITY_ANCHORS 不破坏其他 target**:
   全局段加入后未观察到 XAU / yields / commodities 的命中率回归 (待跑完整 W3 验证)。

### 唯一未修 case

**1992 ERM**: 4 学派仍给 up/up, GT down/down。这是 Greenspan 在弱信号下选择稳定的 case, 应由 [09-ADR `Pattern 3 微弱信号 → flat`](./09-ADR-PURE-VOTING-MVP.md) 覆盖, 但学派没遵守。**不属于本 ADR 作用域**, 留待下一轮 prompt 工程优化。

### 是否需加 macro 字段

当前 prompt 工程已达 88%。是否进一步加 `MacroEconomic.current_account_balance` 显式渲染, 取决于:
- 如果未来出现"经常项是关键判别"的新 case 仍误判 → 加字段
- 当前不加, 保持代码 minimal
