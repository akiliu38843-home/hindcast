# 22-ADR · 学科架构 (动态 chain + 立场对偶 + 全 fan-in + router)

**日期**: 2026-05-22
**状态**: Accepted (产品负责人 2026-05-22 拍板)
**Builds on**: 21-ADR (叙事模拟器 pivot)
**Refines**: 21-ADR §2.3 学派分层 → 升级为"学科上下游 pipeline + 立场对偶"
**类比**: 像医院的专科会诊 — admitting doctor 先 triage 决定叫哪些科, 不是所有科都看

---

## 1 · Context

21-ADR 定调 "叙事模拟器" 后, 一个执行层问题: **多个社科 lens 之间怎么组织?**

旧 17-ADR 架构是"4 经济派并行投票" — 单层、平等、固定. 但叙事模拟器要:
- 多学科 (经济 / 政治 / 历史 / 社会 / 人类 / 心理 / 法学 / 地理 / ...)
- 每学科内部还有 立场分裂 (历史长时段 vs 偶然性; 社会结构功能 vs 冲突; ...)
- 不同事件类型用不同学科组合 (Fed 决议 ≠ 战争 ≠ AI 监管)
- 学科之间有上下游消费关系 (经济派看到政治派的产出更有的放矢)

旧"4 派 ThreadPoolExecutor 并行" 模式装不下这些需求.

---

## 2 · Decision (6 条核心定调)

### 2.1 学科 vs 立场 二分

- **学科 (discipline)**: 一个 unit of analysis 视角. 例: economics / politics / history / sociology / anthropology / psychology / law / geography / sts / religion / military / ecology / education
- **立场 (lens)**: 学科内部的分裂. 一个学科可有 1-N 个 lens.

**立场对偶设计** (各学科按自己最深的内部分裂):

| 学科 | 立场分裂 | 状态 |
|---|---|---|
| **历史** | 长时段结构性 (Braudel/Wallerstein) vs 偶然性事件 (L. Stone) | 🆕 待建 |
| **政治** | 制度政治经济学派 (North/Olson/Ostrom/Acemoglu-Robinson) | ✅ v0.5.6 已建 |
| **经济** | 4 派 (奥 / 货 / 凯 / 理) | ✅ 已建 (含账本机制) |
| **社会** | 结构功能派 (Parsons/Durkheim) vs 冲突派 (Marx/Bourdieu) | 🆕 待建 |
| **人类** | 文化唯物派 (Harris) vs 解释派 (Geertz) | 🆕 待建 |
| **心理** | 行为派 (Kahneman) vs 精神分析 (Jung 集体潜意识) | 📋 候选 |
| **法学** | 法律实证主义 vs 自然法 (或 普通法 vs 大陆法) | 📋 候选 |
| **地理** | 海权 (Mahan/Spykman) vs 陆权 (Mackinder) | 📋 候选 |

`prompt 里写谁的名字其实只是定调, 核心是立场` — RAG 跑起来后会按各自典籍索引提供引用支持.

### 2.2 维度层 (固定顺序串行 chain)

学科按 4 个维度层归位, **chain 顺序固定**:

```
事件
  ↓
[时空层] spacetime       — 历史 / 地理
  ↓
[制度层] institution     — 政治 / 法学
  ↓
[物质层] material        — 经济
  ↓
[心理文化层] psyche_culture — 社会 / 人类 / 心理 / 宗教 / STS / ...
  ↓
[元层] 中枢大脑          — 综合 + 元反思
```

**为什么固定顺序**: Router 只挑成员不排序 (避免顺序失控). 顺序对齐真实社科认识论 (时空 → 制度 → 物质 → 心理文化).

### 2.3 历史 = 永远最上游 + 必调

历史 lens (2 立场) 不可缺. 因为 21-ADR "鉴往" 核心叙事 = **用历史看现在**. 没有历史 framing, 下游学科判读会浮于表面.

中枢大脑也是必调.

其它学科 = router 按事件决定. 经济默认调但 router 可豁免 (如纯地缘事件).

### 2.4 Router agent (LLM)

**位置**: 历史之后 (而非之前) — 因为历史 framing 已给 ("这像 1971 + 2008 的复合"), router 看到这框架能更准判断要叫哪些下游学科.

**做的事**:
- 看事件 + 历史 2 立场输出
- 从学科池挑子集 (政治 / 法学 / 经济 / 社会 / 人类 / 心理 / ...)
- 不排顺序 (按 §2.2 固定维度优先级)

**实现**: LLM 而非规则表 (政治爱好者事件类型变化大, 规则表难穷举). 成本 +~$0.01/事件.

### 2.5 全 fan-in 上下游消费

每个下游学科**消费所有 upstream 学科产出 + 事件原文**, 不是只看直接上游:

```
事件
  │
  ↓ (事件)
[历史] 输出 2 段
  │
  ↓ (事件 + 历史 2 段)
[Router] 决定后续学科组合
  │
  ↓ (事件 + 历史 2 段)
[政治 / 法学] 各派输出
  │
  ↓ (事件 + 历史 2 段 + 政治+法学 N 段)
[经济] 4 派各跑, 不内部综合, 4 段并列送下游
  │
  ↓ (事件 + 历史 2 + 政治+法学 + 经济 4)
[社会 || 人类 || 心理 || ...] 同层并行, 各自消费上游全部
  │
  ↓ (上游全部)
[中枢大脑] 综合 + 简单元反思
```

**4 经济派内部不综合** — 直接 4 段送下游, 让下游自己借用; 前端展示 4 派并列叙事吵架.

### 2.6 中枢大脑 = 简单元反思 (先做版)

**先版** (本 ADR 锁定):
- 5+ 学科叙事讲完后出场
- ~300 字 4 要素: (a) 拆解各派看什么 lens; (b) 元层判断 (例: "分歧不是数据是范畴"); (c) 给读者反思工具 ("你信哪派暴露你的本体论"); (d) 诚实 disclaimer

**先简单, 不引哲学流派** (即不引 Berlin / Foucault / Kuhn 等 epistemology school). 后续可升级到加哲学帽子.

**架构上**: downstream processor, 处理上游全部信息, 综合所有叙事. 不扮人格主持人.

### 2.7 现实事件 vs 历史事件 行为差异

| 场景 | 经济派 4 派 | 其它学科 | 中枢大脑 |
|---|---|---|---|
| **历史事件** (history tab) | 出方向 + 进账本 + GT 对账 + 圆场 (保留 17-ADR 现状) | 只讲 frame, 不出方向 (政治派现状) | 选调 (历史 tab 可暂不接) |
| **现实事件** (本周热点 tab) | **只讲 frame, 不出方向不算分** | 同 | 必调 |

经济派的"prompt 世界观" 不需要为 narrative 模式重写 — 现实事件场景下复用现有 prompt, 加 `mode="narrative"` flag 提示不出方向即可.

---

## 3 · 实现细节 (代码层面)

### 3.1 Tier 1 已完成 (v0.5.7 refactor, 2026-05-22)

`src/hindcast/disciplines/` 包已建:
- `__init__.py` — registry (Lens dataclass + register / discipline_lenses / get_lens / list_lens_ids)
- `economics.py` — 注册 4 经济派 lens (引用 schools.py prompt 原文)
- `politics.py` — 注册 1 政治派 lens (引用 schools.py prompt 原文)

`state.py` 的 `SCHOOLS` 改为 `list_lens_ids("economics")` (registry-backed, 旧 tuple 内容不变, 14 文件 import 完全不破).

`political_brief.py` 的 prompt 改从 `get_lens("institutional_pe", "politics").prompt` 拿.

**8 anchor 回归验证**: 结构 / 字段 / 学派齐全度 100% 一致; vote_counts 在 LLM 非确定范围内浮动 (Δ命中率 -1 是 LLM 抖动不是 refactor bug).

### 3.2 Tier 2 待做 (按本 ADR §2.1 表)

- 新增 `disciplines/history.py` (2 立场)
- 新增 `disciplines/sociology.py` (2 立场)
- 新增 `disciplines/anthropology.py` (2 立场)
- 候选: `psychology.py` / `law.py` / `geography.py` / `sts.py` / ... (按热点驱动渐加)
- 新增 `disciplines/central_brain.py` (中枢大脑, 也注册为 special discipline)
- 新增 `chain.py` 模块: 动态 chain orchestrator (router + 维度优先级 + 全 fan-in)
- 新增 `router.py` 模块: LLM router (看事件 + 历史 → 决定学科组合)

### 3.3 Tier 3 待做 (清理)

- fx / bridge / commodity / treasury_yield / policy_rate 5 个 target 模块的 "4 派 ThreadPoolExecutor 模板复制" 抽提共享
- school_ledger.py / continuous.py 的 `_SCHOOLS` 重复硬编码切到 registry
- consult 端点改造为 "ask this lens" 模式 (21-ADR §3)

---

## 4 · 风险与守法

| 风险 | 守法 |
|---|---|
| R1 学科无限膨胀 → 维护成本爆炸 | 每加学科必须有"独有维度"理由, 跟现有学科不重叠; 按热点驱动渐加, 不预先全建 |
| R2 全 fan-in 让 LLM context 过载 | 200k token 容量足够 5+ 学科上下游; 但 prompt 拼装时按层级压缩 (上游学科只传 reasoning 主段, 不传完整 schema) |
| R3 Router LLM 错判 → 关键学科被漏掉 | 必调底盘 (历史 + 中枢大脑) 保底; Router 输出可观测 (log 哪些学科被选/被弃, 后续可分析) |
| R4 经济派 4 派内部不综合 → 信息量大用户读不过来 | 前端展开/折叠 UX; 中枢大脑提供"简单元反思" 帮用户消化 |

---

## 5 · 未定 (留待后续 ADR)

- 22.1-ADR 中枢大脑 prompt 完整文本 + 双语
- 23-ADR 事件策展机制 (本议题已基本定调, 见 23-ADR)
- 24-ADR 各学科 prompt 撰写顺序 (按热点驱动)
- 25-ADR 哲学流派升级 (中枢大脑 "先简单" 后的进阶)

---

## 6 · 跟其它 ADR 关系

| ADR | 关系 |
|---|---|
| 17-ADR 诚实模拟器 | ✅ 4 经济派账本机制不动 |
| 18-ADR 咨询边界 | ⚠️ 21-ADR 已废其"不卖预测"措辞 |
| 19-ADR vintage 一票否决 | ✅ 历史 tab 仍必须 |
| 20-ADR A+C 诚实诊断 | ✅ 历史复盘子模块 |
| 21-ADR 叙事模拟器 | ✅ 本 ADR 为其 §2.3 / §2.4 执行层细化 |
