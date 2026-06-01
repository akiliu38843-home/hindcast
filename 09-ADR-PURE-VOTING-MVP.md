# ADR · MVP 用纯多数投票，RA-CR 推迟到 v0.6+

> 📅 决策日期：2026-05-13
> 🔖 状态：✅ Accepted
> 🧪 触发：`prototype-w3-hard-gate/` 的 RA-CR 1 轮辩论实测结果
> 📌 ADR 编号：ADR-001（项目第一个架构决策记录）

---

## 1. 背景

v0.4 §3.7 和 §11 W5 把 **RA-CR 多轮辩论协议**列为常态预测主链的核心组件——4 学派 Agent 并行输出 Round 1 → 多轮交叉质询 → MoE 加权 → 整合 verdict。

`07-VALUE-EVAL-V0.5-POINTS.md` 把 RA-CR 相关项（如 CONTRADICTS 强制注入 C5）评为多 agent 维度 ⭐⭐⭐⭐⭐——"真辩论 vs 四独白的分界线"。

但 `prototype-w3-hard-gate/` 的实测发现，**简化版 RA-CR 反而让结果劣化**。

---

## 2. 实证数据

测试场景：2008 Lehman 时点，4 学派在 R1 出现分歧（最显著的真分歧 case）。

| 轮次 | austrian | monetarist | keynesian | rational_exp | Vote (T+5) | vs Ground Truth (up) |
|---|---|---|---|---|---|---|
| R1 (纯投票) | ↑ | ↓ | ↑ | ↑ | **up** | ✅ 正确 |
| R2 (RA-CR 1 轮辩论) | flat | ↑ | ↓ | ↓ | **down** | ❌ 错误 |

R2 比 R1 命中率从 100% 跌到 0%。

**模型行为问题**：
- LLM 不遵守 `round2_change` 字段语义（monetarist 标"stand"但实际方向从 ↓ 变 ↑；keynesian 标"stand"但从 ↑ 变 ↓）
- 学派身份在辩论压力下崩塌——奥地利 Agent 居然被凯恩斯的"流动性紧缩→通缩"论点说服转 flat
- 整体收敛方向不是"正确方向"，而是"最有说服力的论述方向"——LLM 把"听起来合理"误为"经济事实"

完整原始数据：`prototype-w3-hard-gate/results.json` + `prototype-w3-hard-gate/README.md` 末段。

---

## 3. 决策

**MVP 范围内**：
- ✅ 4 学派并行常态预测（保留，是科学性 anchor）
- ✅ 简单多数投票聚合（已实测 75% 命中率，过 W3 hard gate）
- ❌ **RA-CR 辩论协议——暂不上 MVP**
- ❌ MoE 加权——暂不上 MVP（依赖 RA-CR 输出）
- ❌ CONTRADICTS 强制注入（07 §C5）——暂不上 MVP（依赖 RA-CR 框架）

**v0.6+ 范围内**（推迟）：
- RA-CR 重设计（不是简单 1 轮，要解决"身份崩塌"问题）
- 候选方向：见 §5

---

## 4. 含义

### 4.1 对 v0.5 文档的影响

| 文档 | 原本写法 | v0.5 应改成 |
|---|---|---|
| `01-PRODUCT-DESIGN-v0.4.md` §3.7 RA-CR | 主链核心组件 | 标注"v0.6+ 待重设计；MVP 用纯投票" |
| §4 Agent 设计 | RA-CR 2 轮辩论 | 简化为"4 学派并行 → 多数投票" |
| §11 W5 里程碑 | 实施 RA-CR | 改为"扩样本回测 + 幅度命中率评估" |
| §13 风险段"两边都有道理废话" | 风险点 | **已被实证**——v0.5 不能假装它不存在 |
| `06-V0.5-EVOLUTION-POINTS.md` C5 CONTRADICTS 强制注入 | ⭐⭐⭐⭐⭐ | 降级到 C 类第三梯队（依赖 RA-CR） |
| `07-VALUE-EVAL-V0.5-POINTS.md` Top 5 | C5 在第一梯队 | C5 移出，由 GraphRAG/CausalRAG (B2) 替代承担多 agent 价值 |
| `08-DECISION-SUMMARY-V0.5.md` 一句话决策 | 走选项 B 含 C5 | 走选项 B 但 C5 推迟 |

### 4.2 对论文级价值的影响

07 §3 把 B2 + C3 + C5 三项作为"NeurIPS 级方法论"。**C5 移出后，论文价值降低**——但 B2（GraphRAG/CausalRAG）+ C3（DAG 三层正式化）依然成立，可发：
- "Causal DAG-Constrained Multi-School Macro Forecasting" 而非 "Multi-School Debate-Convergent Forecasting"

### 4.3 对 MVP 时间线的影响

正向：MVP 可以**更快上线**——少 1 个核心组件实施。预计 W4 demo 可前提到 W3-4。
负向：v0.4 §13 列的"4 学派可能跑成四独白"风险**不能用 RA-CR 解决**——必须用其他机制（如 prompt 注入"必须反驳对手"、UI 显式呈现学派分歧而非追求收敛）来保住"辩论"的卖点。

---

## 5. 候选 RA-CR 重设计方向（v0.6+ 探索）

按可行性排序，**v0.5 不实施**，v0.6+ 时小步重新试：

### 5.1 多轮 + K-S 收敛检测（v0.4 原设计的完整版）
- 1 轮不够；2-3 轮 + K-S statistic 在每轮间测试 verdict 分布稳定性
- 风险：本原型已经在 1 轮看到方向反转，多轮可能进一步崩塌

### 5.2 学派身份"硬约束"提示工程
- 在 R2 prompt 加 "你**绝对不能**放弃你的学派身份；只能微调幅度，不能改变方向"
- 风险：太硬会让辩论变成各说各话；不解决根问题

### 5.3 不是辩论，是"反驳并列"
- 不让学派改判断，让每个学派**显式标注**对手的弱点
- 整合方式：UI 直接展示"4 学派各自判断 + 各自对其他派的反驳"，不强制收敛
- **这可能是 MVP 已经能做的**——把"分歧"作为产品的展示卖点而非 bug

### 5.4 MoE 不平等加权（按事件类型加权学派）
- 不同事件类型激活不同学派权重（如"武器化金融"事件偏向奥地利 + 国际关系）
- 与历史 ground truth 学派权重表挂钩
- 风险：权重表本身需要大量历史数据校准

---

## 6. 实施变更清单（v0.5 MVP 直接落地）

### 6.1 立即（已完成）
- ✅ Prototype README 加 RA-CR 测试结果段
- ✅ 09-ADR-PURE-VOTING-MVP.md（本文档）建立

### 6.2 短期（与本周 MVP 包搭建同步）
- ⏳ `hindcast/predict.py` 实现纯投票聚合，**不内置 RA-CR**
- ⏳ `hindcast/debate.py` 保留为可选 future module 但 MVP CLI 不调用
- ⏳ 01-PRODUCT-DESIGN-v0.4.md 在做 v0.5 修订时（B1+B2+B3）顺带改 §3.7

### 6.3 中期（v0.5 主文档落地时）
- ⏳ 06 / 07 / 08 三份 v0.5 文档按本 ADR §4.1 同步调整

---

## 7. 反向回路：什么时候推翻本 ADR？

本 ADR 不是终决，可被以下证据推翻：

| 触发条件 | 重启 RA-CR 探索 |
|---|---|
| 扩样本到 N=8 后，纯投票命中率跌破 65% | 必须找新机制（RA-CR 重设计 / MoE 加权）补回 |
| 用 Claude Sonnet 4.6 重跑同一 RA-CR 测试，结果显著优于 GPT-5.4-mini | 说明问题在模型而非协议，RA-CR 可恢复 |
| 用户内测反馈"四独白没辩论看着假" | 必须用 5.3 "反驳并列"或类似补 |
| 学术合作方对"辩论收敛"有论文级兴趣 | 投入研究 5.1/5.2/5.4 |

---

## 8. 一句话结论

> **MVP 用纯多数投票（4 学派并行 → vote → verdict），RA-CR 推迟到 v0.6+**——基于 2026-05-13 实证：简化 1 轮 RA-CR 让 2008 Lehman 时点的方向命中率从 100% 跌到 0%，模型集体被对手论点说服，学派身份在辩论压力下崩塌。诚实的负向 finding > 假装它不存在。
