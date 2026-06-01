# 23-ADR · 事件策展机制 (本周热点清单)

**日期**: 2026-05-22
**状态**: Accepted (产品负责人 2026-05-22 拍板)
**Builds on**: 21-ADR §2.6 事件来源 / 22-ADR 学科架构

---

## 1 · Context

21-ADR §2.6 定调 "事件由产品方策划, 用户不输入". 但**谁实际维护清单**、**多久更新一次**、**怎么挑事件** — 这些执行层细节未定. 本 ADR 锁住.

---

## 2 · Decision

### 2.1 筛选标准 (硬阈值, LLM 必须可执行)

事件必须**同时**满足:

- **(a) 影响力大**: 至少影响 5000 万人 OR 引发 ≥ 1% 主要资产 (股指 / 美元 / 油价 / 金价 / 主要利率) 单日波动
- **(b) 跟经济指标相关**: 30 天内可能影响 CPI / Fed funds / 失业率 / GDP / 资产价格 / 大宗商品 / 汇率 / 关税 / 移民政策 / 能源 中**任一**指标

**包括典型**: 关税战 / Fed 决议 / OPEC 减产 / 移民政策大改 / AI 裁员潮 / 债务上限 / SWIFT 制裁 / 主权债危机

**排除典型**: 俄乌具体战况 (除非影响油气) / 政客丑闻 (除非动到经济政策) / 党争细节 (除非具体经济立法) / 体育文化新闻

### 2.2 来源 (专业财经源, 不要综合新闻)

| 类别 | 来源 |
|---|---|
| 英文头部 | Bloomberg / Reuters / Financial Times / Wall Street Journal |
| 中文头部 | 财新 / 华尔街见闻 / 路透中文 / 第一财经 |
| 政策原文 | 美联储 statement / WTO / OPEC 公报 / 白宫 EO / 国务院 |

**不要**: Google News / 微博热搜 / Twitter trending (太杂太碎, 标准难执行)

### 2.3 节奏 = 每周一次

- 每周一 (or 周五) 扫一次, 时间窗 = 前 7 天
- 不每天扫 (避免短期噪声扰动 — 政治爱好者关心的是 sustained 重大事件)

### 2.4 LLM 直上, 无人审

LLM 自动筛 + 直接上滚动条, 不需要产品方逐条审核.

**但 LLM 必须严格按 §2.1 硬阈值执行**:
- 判定 prompt 必须明确"影响 ≥ 5000 万人 OR 资产 ≥ 1% 单日" 这种**可执行硬标准**
- 不给 LLM "你自己判" 这种软标准
- 不给 LLM "凑够 N 条" 的指令 (避免它为凑数放低标准)

### 2.5 失败处理: Fallback = 滚动条留旧条

- 某周扫不到合格事件 → **不强求**, 滚动条留旧条
- 旧条不必刷新 (政治爱好者会理解"本周确实没大事")
- 不允许 LLM 为了"凑数" 把不达标事件放上

### 2.6 滚动并存

- 多个事件可同时存在于滚动条 (不限"一周一条覆盖")
- 每条事件有"上架时间" 标记, 默认展示 4 周内的事件
- 4 周后自动归档到"历史事件" 库 (供未来回看 / 评测)

---

## 3 · LLM 判定 prompt 草案

```
你是 Hindcast 事件策展员. 任务: 扫描下方专业财经源在过去 7 天的报道,
按硬阈值标准筛选合格事件加入"本周热点"清单.

【硬阈值, 缺一不可】
1. 影响力大: 至少影响 5000 万人 OR 引发 ≥ 1% 主要资产 (股指 / 美元 / 油价 / 金价 /
   主要利率) 单日波动
2. 跟经济指标相关: 30 天内可能影响 CPI / Fed funds / 失业率 / GDP / 资产价格 /
   大宗商品 / 汇率 / 关税 / 移民政策 / 能源 中任一指标

【硬排除】
- 俄乌具体战况 (除非影响油气价格)
- 政客丑闻 (除非动到经济政策)
- 党争细节 (除非涉及具体经济立法)
- 体育 / 娱乐 / 文化 / 突发安全事件 (除非引发系统性冲击)

【输出】严格 JSON:
{
  "candidates": [
    {
      "title": "<事件 1 句话标题>",
      "summary": "<2-3 句事件本质>",
      "date": "<事件主日期 YYYY-MM-DD>",
      "primary_source": "<URL or 来源 + 报道日期>",
      "threshold_evidence": {
        "impact_people": "<估计影响人数, 含来源>",
        "impact_assets": "<引发哪些资产 ≥ 1% 波动>",
        "economic_indicators_affected": ["<受影响指标>"]
      },
      "exclude_reason_check": "<本事件不符合任何硬排除项的说明>"
    }
  ]
}

【凑数禁令】
如果本周内合格事件少于 3 条, **如实返回**实际数量. 严禁为凑数放低标准.
返回 0 条也合规 — 滚动条会留旧条.
```

---

## 4 · 风险

| 风险 | 守法 |
|---|---|
| R1 LLM 失控 (返回不合格事件) | 后端有 schema 校验; 不合规返回的字段或缺关键 evidence 字段时, 该事件不入清单 |
| R2 主流财经源 paywall | 优先用 RSS / 公开 brief / API; 必要时 fallback 到二级渠道 |
| R3 LLM 没扫到 (网络问题) | 扫描脚本带重试; 失败时滚动条不变, 不删旧事件 |
| R4 政治倾向偏移 (LLM 偏好某种 narrative) | per-event 必须有 `primary_source` URL, 用户可点链接核实; 来源混合英中, 减少单一 narrative bias |
| R5 事件涉及尚未发生的"预期" 而非"已发生" 事件 | prompt 限定 "过去 7 天报道". 但若 LLM 把"市场预期某事即将发生" 当成事件, 后端不强制拒, 只要 `date` 字段标 "expected by ..." |

---

## 5 · 实现 (后续待启)

### 5.1 模块草图

```python
# scripts/curate_weekly_events.py (cron 每周一执行)
def curate_weekly():
    raw_articles = fetch_from_sources(SOURCES, days=7)  # RSS / API
    candidates = llm_curate(raw_articles, prompt=CURATOR_PROMPT)
    validated = validate_against_thresholds(candidates)
    save_to_db(validated)

# src/hindcast/data/weekly_events.json (滚动条数据)
[
  {
    "id": "evt-2026-05-22-fed-50bp",
    "title": "美联储意外降息 50bp 应对衰退担忧",
    "summary": "...",
    "date": "2026-05-22",
    "added_at": "2026-05-22",
    "primary_source": "https://...",
    "threshold_evidence": {...},
    "narrative_chain": null  # 待 narrate_event() 跑完填
  }
]
```

### 5.2 上下游

- 上游: 22-ADR 学科架构的 `narrate_event(event)` → 跑动态 chain 输出 EventNarrative
- 下游: 前端"本周热点" tab 列表 (清单浏览, 复用 21-ADR §2.6 + 用户进一步指令)

---

## 6 · 跟其它 ADR 关系

| ADR | 关系 |
|---|---|
| 21-ADR §2.6 事件来源 | ✅ 本 ADR 执行层细化 |
| 22-ADR 学科架构 | ✅ 本 ADR 产出 (事件清单) 是 22-ADR `narrate_event()` 的输入 |
| 19-ADR vintage 一票否决 | 不直接相关 (现实事件场景不涉 vintage) |
