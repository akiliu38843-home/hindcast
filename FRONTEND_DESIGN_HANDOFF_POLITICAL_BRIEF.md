# 前端设计交接 · 🌍 政治简报折叠卡

> 给 Claude Design 用. 自包含 — 读完此文件就能产出实现.
> 日期: 2026-05-20

---

## 1 · 这是什么产品 (1 段)

**Hindcast / 鉴往** — 一个"诚实的经济学家推理实验室", 不卖预测准. 让 4 个经济学派 (奥地利 / 货币主义 / 凯恩斯 / 理性预期) 对一段历史时点的宏观结构数据进行推理 + 投票, 然后跟"事后真发生了什么"对账 — 卖的是**推理透明度 + 战绩账本**, 不卖方向.

**最近新增**: 第 5 派 *制度政治经济学派* (North / Olson / Ostrom / Acemoglu-Robinson / Dixit 传统). **不投票**, 跑在 4 经济派之前作为**可选上下文**喂给他们.

---

## 2 · 要你设计什么 (1 句话)

在 **历史模拟** 标签页 (`tab === "history"`) 的 `ForecastResult` 组件**最顶部** (在 Honest Banner 之下、`fr.title` 学派方向汇总之上), 加一个**🌍 政治简报折叠卡**, 默认展开头部, 点击可展开全部内容.

---

## 3 · 数据形状 (后端给你的 JSON, 真实样本)

新增字段: `forecast.political_brief` (existing `Forecast` 类型的 optional 新字段). 形状如下:

```typescript
// 加进 src/lib/types.ts
export interface PoliticalBriefEvent {
  event: string;
  institutional_shift: string;
  reversibility: "high" | "medium" | "low";
  transmission_channels: string[];
}

export interface PoliticalBrief {
  school: "institutional_pe";
  as_of: string;
  key_events: PoliticalBriefEvent[];
  ongoing_structural: string[];      // 每条一行制度状态描述
  reasoning: string;                 // 2-4 段 markdown 风格中文 (含 \n\n 段落分隔)
  what_could_be_wrong: string;       // 1 句自查
}

// Forecast 接口加入:
export interface Forecast {
  // ... 已有字段 ...
  political_brief?: PoliticalBrief | null;
}
```

**真实样本 (2008-09-14 Lehman, JSON 精简版)**:

```json
{
  "school": "institutional_pe",
  "as_of": "2008-09-14",
  "key_events": [
    {
      "event": "2008-09-07 美国政府接管 Fannie Mae 与 Freddie Mac",
      "institutional_shift": "政府对住房金融核心准公共机构实施直接接管,意味着危机处理中产权边界、隐性担保与公共责任的规则被临时重写;市场对'私人收益、公共兜底'的预期被制度化确认。",
      "reversibility": "low",
      "transmission_channels": ["住房金融治理结构", "政府或有负债与财政承诺", "金融机构预期与风险定价", "监管权力集中"]
    },
    {
      "event": "2008-09-12 至 2008-09-14 Lehman 寻找买家失败,Barclays/BoA 退出,AIG 评级被降",
      "institutional_shift": "对系统性金融机构的处置规则出现临界变化:救助边界不再清晰…",
      "reversibility": "medium",
      "transmission_channels": ["系统性金融机构处置规则", "对手方风险与清算链条", "短期流动性安排", "监管机构救助预期"]
    }
  ],
  "ongoing_structural": [
    "美联储独立性: 高位但进入压力测试阶段 (CBI=8.0, 仍未见公开政治夺权)",
    "美元国际储备地位: 仍是核心锚 (0.64, 贸易计价0.65, SWIFT跨境支付0.98)",
    "美元清算体系武器化: 早期/低频阶段 (OFAC SDN 30日新增0, 尚未出现常态化高频工具化)",
    "全球金融秩序: 由市场纪律向国家担保切换的临界期 (Fannie/Freddie 接管后, 系统性风险处置政治化)"
  ],
  "reasoning": "从 North 的视角看, 这不是单纯的市场波动, 而是金融制度中的'产权与担保边界'在重画…\n\n从 Acemoglu-Robinson 的框架看, 这里出现的是危机驱动的制度转轨窗口…\n\n从 Olson 的角度看, 这里可见两个集体行动结构…",
  "what_could_be_wrong": "我最可能错在把这次危机中的临时救助与处置动作,过早判断为会长期固化的制度转向。"
}
```

各 anchor 字段大小:
- `key_events`: 1-5 条 (典型 3 条)
- `ongoing_structural`: 6-12 条
- `reasoning`: 4-8 段, 每段 ~150 字
- `what_could_be_wrong`: 1-2 句

---

## 4 · UI 设计建议 (灵活,不强制)

### 折叠态 (默认)

```
┌─────────────────────────────────────────────────────────────┐
│ 🌍  POLITICAL ANALYST BRIEF · INSTITUTIONAL PE       [展开 ▾] │
│     "Fannie/Freddie 接管 + Lehman 周末" · 3 events, 7 ongoing  │
│     —— 政治派独立分析,4 经济派可参考可忽略                       │
└─────────────────────────────────────────────────────────────┘
```

### 展开态

```
┌─────────────────────────────────────────────────────────────┐
│ 🌍  POLITICAL ANALYST BRIEF · INSTITUTIONAL PE       [收起 ▴]│
│     政治派独立分析,4 经济派可参考可忽略                          │
├─────────────────────────────────────────────────────────────┤
│ KEY EVENTS                                                  │
│ ──────────                                                  │
│ ● 2008-09-07 美国政府接管 Fannie Mae 与 Freddie Mac           │
│   制度变化: 政府对住房金融核心准公共机构实施直接接管…             │
│   可逆性: LOW  ·  传导通道: 住房金融治理 / 担保 / …            │
│                                                             │
│ ● 2008-09-12 至 14 Lehman 寻找买家失败 …                       │
│   制度变化: 处置规则出现临界变化 …                              │
│   可逆性: MEDIUM  ·  传导通道: 系统性金融机构 / 对手方 / …       │
│                                                             │
│ ONGOING STRUCTURAL STATE                                    │
│ ──────────────────────                                      │
│ • 美联储独立性: 高位但进入压力测试阶段 (CBI=8.0…)                │
│ • 美元国际储备地位: 仍是核心锚 (0.64…)                          │
│ • 美元清算体系武器化: 早期/低频阶段…                            │
│ …                                                           │
│                                                             │
│ READING (NORTH / ACEMOGLU-ROBINSON / OLSON)                 │
│ ────────────────────────────────────────────                │
│ 从 North 的视角看, 这不是单纯的市场波动…                         │
│                                                             │
│ 从 Acemoglu-Robinson 的框架看…                               │
│                                                             │
│ 从 Olson 的角度看…                                           │
│                                                             │
│ ┌─────────────────────────────────────────────────────┐    │
│ │ ⚠ Self-check (政治派可能错在哪)                       │    │
│ │ 我最可能错在把这次危机中的临时救助与处置动作,         │    │
│ │ 过早判断为会长期固化的制度转向。                       │    │
│ └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

**关键设计原则**:
- 不要做成"第 5 张学派卡片" — 它**不投票**, 不该跟 4 经济派平级
- 整体色调用**琥珀/温暖色**与其他 (stone/navy) 区分, 暗示"这是另一个维度的分析"
- 可逆性 badge: `LOW` 警告红 · `MEDIUM` 琥珀 · `HIGH` 灰色 (因为容易撤销 = 不重要)
- "what_could_be_wrong" 单独框出 — 这是诚实声明的关键, 跟产品调性强相关
- 折叠态要给信息密度: 至少显示 "N events, M ongoing" 这种数字摘要 + 简短预览

---

## 5 · 现有项目环境 (你需要遵循的)

### 技术栈
- React 19 + Vite 8 + TypeScript
- Tailwind 4 (浏览器运行时, 见 `index.css` `@import "tailwindcss"`)
- 无路由 (单页, tab 用 state 切换)

### 设计 Tokens (`src/index.css`, 已建好别动)

```css
:root {
  --ink: #0a2540;       /* 深 navy 标题 */
  --body: #3c4a5e;      /* 正文 */
  --muted: #6b7a90;     /* 次要 */
  --accent: #1a56db;    /* 信任蓝 */
  --line: #e6e9ef;      /* 发丝线 */
  --surface: #ffffff;
  --bg: #fbfcfe;
}
```

字体: Inter (PingFang SC 中文). 数字用 `.hc-num` (tabular-nums).

### 现成 Utility (直接用,别造新的)

| Class | 含义 |
|---|---|
| `.hc-card` | 白面 + 发丝描边 + 极克制阴影 |
| `.hc-eyebrow` | 大写小标 (golden ratio letterspacing) |
| `.hc-ink` / `.hc-muted` / `.hc-accent` | 文本色 |
| `.hc-btn` | 主按钮 (深 navy 实心) |
| `.hc-btn-ghost` | 次按钮 (轮廓) |
| `.hc-num` | tabular-nums 数字 |
| `details.hc` | 折叠组件基础态 |

### 双语 i18n (`src/lib/i18n.ts`)

所有可见文本走 `useT()` hook + 字典 lookup. **你需要新增以下 key** (帮你写好):

```typescript
// 加进 src/lib/i18n.ts 的 STR 字典:
"pb.title": {
  en: "Political analyst brief · institutional PE",
  zh: "政治分析师简报 · 制度政治经济学派",
},
"pb.subtitle": {
  en: "Independent analysis · 4 economists may take it or leave it",
  zh: "政治派独立分析 · 4 经济派可参考可忽略",
},
"pb.collapsed.summary": {
  en: "{n_events} events · {n_ongoing} ongoing structural",
  zh: "{n_events} 个事件 · {n_ongoing} 项持续制度态",
},
"pb.section.events": {
  en: "Key events",
  zh: "关键事件",
},
"pb.section.ongoing": {
  en: "Ongoing structural state",
  zh: "持续制度状态",
},
"pb.section.reading": {
  en: "Reading (North · Acemoglu-Robinson · Olson)",
  zh: "整体判读 (North · Acemoglu-Robinson · Olson)",
},
"pb.section.selfcheck": {
  en: "Self-check (where the political analyst might be wrong)",
  zh: "政治派自查 (可能错在哪)",
},
"pb.field.institutional_shift": {
  en: "Institutional shift",
  zh: "制度变化",
},
"pb.field.reversibility": {
  en: "Reversibility",
  zh: "可逆性",
},
"pb.field.channels": {
  en: "Transmission channels",
  zh: "经济传导通道",
},
"pb.reversibility.low": { en: "LOW (hard to reverse)", zh: "LOW (难逆)" },
"pb.reversibility.medium": { en: "MEDIUM", zh: "MEDIUM" },
"pb.reversibility.high": { en: "HIGH (easy to undo)", zh: "HIGH (易撤)" },
"pb.expand": { en: "Expand", zh: "展开" },
"pb.collapse": { en: "Collapse", zh: "收起" },
```

调用语法:
```tsx
const { t } = useT();
t("pb.title")
t("pb.collapsed.summary", { n_events: 3, n_ongoing: 7 })
```

### 学派配色 (`src/lib/ui.ts`, 别动)
4 经济派各有 emoji + 色彩. 制度政治派**新增**, 建议 emoji `🌍` (已用) + 色彩 `#b45309` (琥珀棕, 与 austrian 的 `#d97706` 有别).

---

## 6 · 集成点 (你需要改哪几个文件)

### 6.1 `src/lib/types.ts` — 加类型 (~10 行)
追加 `PoliticalBrief` / `PoliticalBriefEvent` 接口 (§3 已给完整代码), `Forecast` 接口加 `political_brief?: PoliticalBrief | null`.

### 6.2 `src/lib/i18n.ts` — 加 11 个 key (~30 行)
见 §5 双语 i18n 段 (已给完整代码).

### 6.3 `src/components/PoliticalBrief.tsx` — 新组件 (~150 行预计)
新建. 接收 `brief: PoliticalBrief` prop, 渲染折叠卡. **这是核心创作部分**.

### 6.4 `src/components/ForecastResult.tsx` — 接线 (~5 行)
在组件顶部 (`<section>` 之内, `HonestBanner` 之后, 第一张 hc-card 之前) 插入:

```tsx
{forecast.political_brief && showGroundTruth && (
  <PoliticalBrief brief={forecast.political_brief} />
)}
```
(只在历史模拟 tab 显示, 不在 "看当下结构" tab 显示 — 那个没回测意义)

import 加一行: `import { PoliticalBrief } from "./PoliticalBrief";`

---

## 7 · 现有相关代码 (供你参考已有风格)

### `src/components/ForecastResult.tsx` (摘当前结构)

```tsx
import { useState } from "react";
import type { DirForecast, Forecast, Horizon, SchoolVerdict } from "../lib/types";
import { arrow, dirColor, SCHOOL_META, vcStyle } from "../lib/ui";
import { useT } from "../lib/i18n";
import { HonestBanner } from "./HonestBanner";
import { ConsultModal } from "./ConsultModal";

const HS: Horizon[] = ["T+5", "T+20"];

export function ForecastResult({
  forecast,
  showGroundTruth,
  rationalizations,
  dataEffect,
}: {
  forecast: Forecast | DirForecast;
  showGroundTruth: boolean;
  rationalizations?: Record<string, string>;
  dataEffect?: Record<string, { p1: Record<string, string>; p2: Record<string, string> }>;
}) {
  const { t, lang } = useT();
  const [consult, setConsult] = useState<SchoolVerdict | null>(null);
  const [openRat, setOpenRat] = useState<Record<string, boolean>>({});
  // ... rest of existing logic ...

  return (
    <section className="mt-12 space-y-6">
      <HonestBanner frame={frame} />
      {/* ← 你的 PoliticalBrief 卡片插这里 (showGroundTruth && forecast.political_brief 时) */}

      <div className="hc-card p-7 sm:p-8">
        {/* 4 学派 T+5 / T+20 总览汇总卡 (已有) */}
        ...
      </div>

      {/* 战绩条 + 圆场 (已有) */}
      ...

      {/* fr.cards — 4 学派详细判断卡 (已有) */}
      ...
    </section>
  );
}
```

### 现有"圆场"折叠按钮的视觉范本 (供你借鉴风格)

```tsx
<button
  onClick={() => setOpenRat({ ...openRat, [r.school]: !open })}
  className="mt-2 ml-6 inline-flex items-center gap-1.5 px-3.5 py-1.5
             rounded-lg text-sm font-medium
             bg-rose-50 hover:bg-rose-100 text-rose-700
             border border-rose-200 transition-colors"
>
  <span className="text-base">🎤</span>
  {t("tvn.rationalize")}
  <span className="ml-1 opacity-60">{open ? "▾" : "▸"}</span>
</button>
```

### 已有"数据效应"翻盘可视化的视觉范本 (供你借鉴琥珀色调)

```tsx
<div className="mt-2 ml-6 mb-2 rounded-lg border border-[var(--line)] bg-[#f6f8fc] overflow-hidden">
  <div className="px-3 py-2.5 bg-amber-50/70 border-b border-amber-200/60">
    <div className="hc-eyebrow text-amber-800 mb-1.5 text-[10px]">
      ⚡ {t("tvn.dataEffect")}
    </div>
    {/* ... flips 详情 ... */}
  </div>
  <div className="px-3 py-3 text-sm hc-ink leading-relaxed whitespace-pre-wrap">
    {rat}
  </div>
</div>
```

---

## 8 · 验证清单 (做完自检)

- [ ] `types.ts` 新增 2 个 interface, `Forecast.political_brief` 字段加上
- [ ] `i18n.ts` 新增 11 个 i18n key
- [ ] `PoliticalBrief.tsx` 新建, 接收 `brief: PoliticalBrief` prop
- [ ] `ForecastResult.tsx` 在 HonestBanner 后插入 `<PoliticalBrief>`
- [ ] 折叠态显示数字摘要 (events / ongoing 数量)
- [ ] 展开态四段: events / ongoing_structural / reading / self-check
- [ ] 切语言 EN/中 不破
- [ ] `npm run build` 通过
- [ ] 实测 2008-09-14 anchor 显示完整 (该 anchor 简报最丰富, 好压力测试)

---

## 9 · 你可以问产品负责人什么 (不确定时)

- 折叠态默认显示什么浓度? (我建议: title + 数字摘要 + 第一段 reasoning 头 80 字, 让人一眼判断要不要展开)
- 移动端需要适配吗? (产品现在桌面优先, 移动还没硬指标)
- 暗色模式? (现在没做, 别先做)

---

## 10 · 不要做

- ❌ 不要把它做成第 5 张学派卡片 — 它**不投票**, 上下文 ≠ 选民
- ❌ 不要在 "tab.now" (当下结构) 显示 — 那个 tab 是用户编辑变量 ad-hoc 跑预测, 没历史回测意义
- ❌ 不要造新 utility class — 已有 `.hc-card / .hc-eyebrow / .hc-ink / .hc-muted` 够用
- ❌ 不要给它加投票数 / hit-rate / 战绩 — 这些是 4 经济派的, 政治派只输出 context
- ❌ 不要把 reasoning 截断成 N 字 — 让用户全文读, 这是产品的核心 (展示推理深度)
