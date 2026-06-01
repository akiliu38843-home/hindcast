# 多智能体宏观金融预测系统 — 一页决策报告

> 📅 调研日期：2026-05-13 · 📁 周期目录：`~/Desktop/survey/multi-agent-macro-finance-2026-05-13/`
> 🎯 一句话：**做**，但必须 4 周内出 demo 抢叙事，否则被 HKUDS/Vibe-Trading 吞噬。

---

## 1. 调研背景

我们计划做"**多智能体 LLM 宏观金融预测系统**"——把政治新闻翻译成黄金 / USD-JPY / USD-CNH 的方向性预测。本次调研回答 3 个问题：① 有没有人在做？② 我们的差异化够不够？③ 该不该启动？

---

## 2. 竞品格局图

```mermaid
graph TB
    subgraph Top["⭐ 头部竞品（按 GitHub stars）"]
        T1["TradingAgents<br/>74k★ · 通用框架<br/>不专精宏观"]
        T2["microsoft/qlib<br/>42k★ · 传统量化<br/>非 LLM agent"]
        T3["FinGPT<br/>20k★ · 金融 LLM 底座"]
    end

    subgraph Direct["🎯 直接对手（场景同源）"]
        D1["HKUDS/Vibe-Trading<br/>7k★ · 上升期<br/>macro+FX+gold 已覆盖<br/>112 commits/4w"]
    end

    subgraph Adjacent["🔵 方法论邻近"]
        A1["FinRobot<br/>7k★ · 已停滞"]
        A2["ContestTrade<br/>637★ · 内部 contest<br/>已停摆"]
        A3["FedSight AI<br/>8★ · FOMC 多 agent<br/>仅利率"]
    end

    subgraph Closed["🏛️ 闭源对手"]
        C1["Bloomberg ASKB<br/>April 2026 beta<br/>~$2.5k/月"]
        C2["AlphaSense $4B"]
        C3["Kensho · 事件→影响<br/>方法论最像"]
    end

    subgraph Us["⭐ 我们的位置"]
        U["MVP: 政治冲击 → 黄金/JPY/CNH<br/>RA-CR + MoE + APDR<br/>央行政策 Agent<br/>开源真空 + 闭源昂贵 之间"]
    end

    D1 -.最大威胁.-> U
    C1 -.叙事抢占.-> U
    T1 -.通用基础设施.-> U
    A3 -.学术背书.-> U

    style U fill:#fff3b0,stroke:#d4a017,stroke-width:3px
    style D1 fill:#ffd6cc,stroke:#c0392b,stroke-width:2px
    style C1 fill:#cce5ff,stroke:#0066cc
```

---

## 3. 关键数字看板

| 指标 | 数字 | 解读 |
|---|---|---|
| 同赛道开源项目数（多 agent + 宏观 + FX/金） | **1**（Vibe-Trading） | 真空赛道 |
| 闭源同赛道公司数（机构级） | **8 家** | Bloomberg / AlphaSense / Kensho 等 |
| TradingAgents +12m stars | +22,626 | 多 agent 金融全行业最热 |
| **Vibe-Trading commits/4w** | **112** | **远超其他对手，上升期凶猛** |
| MVP 单次预测 token 成本 | **$0.42** / 次 | 月 50 事件 ≈ $630 |
| Bloomberg ASKB 月费 | ~$2.5k | 我们的 to-B 锚价 |
| MVP 计划开发周期 | **10 周** | Bloomberg ASKB Q3 GA → 留给我们 4 个月窗口 |
| 必须验收 APDR（黄金 / JPY / CNH） | < 0.20 / 0.25 / 0.30 | 衰减率核心指标 |

---

## 4. 价值点矩阵 TL;DR

| 价值点 | 综合分 | 商业化 | 必要性 |
|---|---|---|---|
| **央行政策 Agent**（PBOC 中间价护城河） | **23/25** | ⭐⭐⭐⭐⭐ | **MUST，最深护城河** |
| **RA-CR 辩论协议** | **20/25** | ⭐⭐⭐⭐ | **MUST，核心方法论** |
| Demo 视频 + 落地页 | 顶级 ROI | ⭐⭐⭐⭐⭐ | **MUST，4 天换 10x distribution** |
| MCP server | 顶级 ROI | ⭐⭐⭐⭐⭐ | **MUST，2-3 天对标 Vibe-Trading** |
| APDR 7 黑天鹅回测 | 17/25 | ⭐⭐⭐ | 学术站桩用 |

---

## 5. 路线甘特图

```mermaid
gantt
    title MVP 10 周路线（关键里程碑）
    dateFormat YYYY-MM-DD
    section P0 必做
    用户访谈（3-5 人）       :crit, 2026-05-14, 3d
    数据管道 + 央行 Agent     :crit, 2026-05-17, 14d
    俄乌 case 端到端          :crit, 2026-05-31, 7d
    Demo 视频 + 落地页        :crit, 2026-06-07, 7d
    section P1 挖护城河
    4 流派 Agent 全齐         :2026-06-14, 7d
    RA-CR + K-S 收敛          :2026-06-14, 7d
    APDR 7 事件回测           :2026-06-21, 7d
    MCP server                :2026-06-28, 3d
    Web Dashboard 3 件        :2026-06-28, 7d
    section 决策 gate
    用户验证 gate (砍/继续)    :milestone, 2026-05-17, 0d
    Demo 视频上线 gate         :milestone, 2026-06-14, 0d
    100 ★ / 1k 视频播放 gate   :milestone, 2026-07-12, 0d
```

---

## 6. 决策矩阵

| 选项 | 商业可行 | 时间窗口 | 技术风险 | 综合 |
|---|---|---|---|---|
| **A. 按 MVP 设计推进（黄金 + JPY + CNH）** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | **18/20 推荐** |
| B. 跟随 Vibe-Trading 做全市场 | ⭐⭐ | ⭐⭐⭐ | ⭐⭐ | 9/20 不推荐 |
| C. 收窄到单一标的（只做黄金或只做 CNH） | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | 16/20 备选 |
| D. 完全放弃做封闭赛道 | ⭐⭐⭐⭐⭐（成本）| - | - | 0/20 不需 |

---

## 7. 一句话决策

> **做选项 A**（按 MVP 设计推进黄金 + JPY + CNH 三标的），但必须前 4 周完成 ① 3-5 个用户访谈 ② 央行政策 Agent 跑通 ③ 俄乌 case demo 视频上线。**任一未达 → 退回选项 C**（收窄到单一标的）。

---

## 8. 下一步推荐（Reverse Loop）

> 本次调研得出的 **landscape signal = vacuum**（精确赛道开源真空），但 vacuum 通常意味着"需求未验证"或"难度高"。

**强烈推荐立即执行**：

### 🟥 紧急（本周）
1. **跑 `/office-hours`**（gstack）
   - 触发依据：vacuum signal + Vibe-Trading 已部分占位 → 必须用 6 forcing questions 验证：**为什么没人做？是真没需求还是太难？我们的 wedge 到底在哪？**
   - 工作目录：`~/TeamBrain` 或任何 gstack vendored 项目
   - 输入：本调研文件夹路径

2. **跑 `/plan-ceo-review`**（gstack，HOLD SCOPE 模式）
   - 触发依据：路线图含 7 个 P0/P1 项，需要 CEO 视角拷打 premise
   - 重点拷打：① 用户验证 gate 是否真的会被严格执行（创业者经常自欺）② 4 周出 demo 是否过于乐观 ③ 商业化路径中 enterprise 单价的可行性

### 🟧 高优（W1-W2 同步）
3. **跑 `/grill-with-docs`**（gstack）
   - 拷打 Token 成本估算（$0.42/次是否真实，缓存策略是否过度乐观）
   - 拷打 Year 1 ARPU $200 假设（VC 视角往往觉得太低）

4. **跑 `/prototype`**（gstack，Logic branch）
   - 触发依据：MVP 设计中含 6 个开放问题（PBOC 三场景规则、相关性脱钩阈值、K-S 阈值等）
   - 用 throwaway 原型先在 terminal 跑通 RA-CR 状态机，验证 K=2-3 轮收敛是否实际可达
   - 跑完用答案更新 03-roadmap.md

### 🟨 中优（W3 后）
5. **跑 `/plan-eng-review`** —— W3 当央行政策 Agent 跑通后，让它审 architecture 是否经得起 100 个机构用户的并发压力
6. **若用户验证通过 → 跑 `/to-prd`** —— 把 03-roadmap.md 转为工程团队能直接拆 issue 的 PRD 格式

### 📋 输出文件清单
本次调研产物（按数字前缀升序）：

| 文件 | 用途 |
|---|---|
| `00-DECISION-SUMMARY.md`（本文件）| **老板视图** |
| `01-input-mvp-design.md` | 输入 MVP 设计 |
| `02-competitor-research-macro-finance.md` | 完整竞品报告 |
| `03-macro-agent-roadmap.md` | P0-P4 路线 + 4 维价值评估 |
