# prototype-w3-hard-gate · THROWAWAY

> ⚠️ **这是一个 throwaway 原型，跑完即删 / 答案沉淀回 ADR**。
>
> 通过 gstack `/prototype` LOGIC 分支生成（2026-05-13）。

---

## 问题

> **4 学派 Agent（奥地利 / 货币主义 / 凯恩斯 / 理性预期）读结构状态，
> 能否在 1971 / 1973 / 2008 / 2022 历史时点的金价方向命中 ≥ 60%？**

这是 `01-PRODUCT-DESIGN-v0.4.md` §11 W3 末的 hard gate——项目存续的唯一
科学性 anchor。**未达 = 砍项目**。

---

## 这个原型在测什么 / 不测什么

✅ **在测**：
- 4 学派 prompt 是否真的能产生学派身份分化的判断（不是 LLM 一致敷衍）
- 简单多数投票（无 RA-CR 辩论 / 无 MoE）是否能达到 60% 方向命中
- 结构状态 14 变量喂给 LLM 后，LLM 能否做出经济学上自洽的推理

❌ **不测**：
- RA-CR 多轮辩论的收敛性（v0.4 §4 任务，W5）
- MoE 动态加权（v0.4 §3.7 任务）
- GraphRAG / CausalRAG 知识层（v0.4 §4 + 04/05 文档任务，W2-W3）
- 事件修正层 / 反事实沙盒（v0.4 §3.3 §3.4 任务，W4-W7）

**这个原型是个"裸 LLM 基线"**：若裸 prompt 已经 ≥ 60%，那么 GraphRAG /
CausalRAG / RA-CR 这些加固层的 ROI 就是"从 60% 推到 70-75%"。
若裸 prompt < 50%，可能需要回头审视整套方法论。

---

## 一条命令运行

```bash
cd ~/Desktop/Hindcast-鉴往/prototype-w3-hard-gate
export ANTHROPIC_API_KEY="sk-ant-..."   # 你的 Claude API key
pip install anthropic                    # 若未装
python run.py
```

**成本**：4 时点 × 4 学派 × Sonnet 4.6 ≈ **$0.08**（< ¥1）。
**时长**：约 1-2 分钟（4 个时点串行 + 每个时点 4 学派并行）。

---

## 文件清单

| 文件 | 角色 |
|---|---|
| `structural_states.py` | 4 个历史时点 × 14 结构变量快照（手工 + LLM 辅助估算）|
| `schools.py` | 4 学派 system prompt（含关注雷达 + 输出 schema 约束）|
| `ground_truth.py` | 4 时点真实金价 T+5 / T+20 路径（WGC 历史数据）|
| `run.py` | main entry：并行调 4 学派 → 多数投票 → 对比 ground truth → 打印命中率 |
| `results.json` | 跑完后生成：所有 16 个 verdict 的原始 JSON（便于复盘）|

---

## 答案（2026-05-13 跑完）

**模型实际用：`gpt-5.4-mini` via uyilink proxy**（codex group，代理上无 Claude channel；选 mini 而非 5.4 因为 5.4 大量 504 timeout）

**调用稳定性**：16/16 全成功，无 retry 触发。

### T+5 命中率

| 时点 | 4 学派各自方向 | 投票整合 | 实际 | hit |
|---|---|---|---|---|
| 1971 Nixon | up / up / up / up | **up** | up | ✅ |
| 1973 Oil | up / up / up / up | **up** | up | ✅ |
| 2008 Lehman | up / down / up / down | **down**（2:2 平局按 majority）| up | ❌ |
| 2022 Russia | up / up / up / up | **up** | up | ✅ |

**T+5 命中率**：**3/4 = 75%**

### T+20 命中率

| 时点 | 4 学派各自方向 | 投票整合 | 实际 | hit |
|---|---|---|---|---|
| 1971 Nixon | up / up / up / up | **up** | up | ✅ |
| 1973 Oil | up / up / up / up | **up** | up | ✅ |
| 2008 Lehman | up / up / up / up | **up** | flat | ❌（方向错误，但实际是 ~-0.5% 接近 flat）|
| 2022 Russia | up / up / up / up | **up** | up | ✅ |

**T+20 命中率**：**3/4 = 75%**

### 合计命中率（8 个判断）

**6/8 = 75%**

**对照 60% hard gate**：**✅ PASS**

---

### 学派分化观察

- **1971 / 1973 / 2022**：4 学派**完全一致**说 up——结构状态信号过于强烈，学派分歧未涌现（也可能是模型对历史结果"早知道答案"）
- **2008 Lehman T+5 唯一分歧**：奥地利 + 理性预期看 up（避险溢价 + priced-in 失败），凯恩斯 + 货币主义看 down（流动性紧缩 → 通缩 → 黄金跌）。**这是真分歧**——是 v0.4 §3.7 RA-CR 辩论协议的核心价值场景

### 关键 caveat（不能因此过度乐观）

1. **模型是 gpt-5.4-mini 不是 Claude Sonnet 4.6**（v0.4 §4.3 选型）——能否泛化到 Claude 未知
2. **N=4 样本，统计意义弱**——W2 正式回测要扩到 5+ 时点（加 2018-19 贸易战，1980 Volcker）
3. **训练数据污染严重**：1971/1973/2008/2022 是 LLM 一定"知道"的事件——这个原型本质是测"它能否用结构状态合理化已知结果"
4. **2008 T+20 全 up 但实际 flat**：模型把方向给对了但**幅度过头**——T+20 范围预测 [1.5, 12.0]% 但实际 -0.5%。**幅度命中率（v0.4 §9.1 ±15% 内 ≥45%）这一原型没测**

---

## 追加实验：RA-CR 1 轮辩论（2026-05-13）

跑 `python run.py --debate --only 2008` 测试简化版 RA-CR 能否化解 2008 Lehman 学派分歧。

**结果：辩论让答案从对变错 ❌**

```
R1 (vote):    austrian↑ / rational_exp↑ / monetarist↓ / keynesian↑ → vote=up ✅
R2 (debate):  austrian flat / monetarist↑ / rational_exp↓ / keynesian↓ → vote=down ❌
              (R1=up → R2=down，方向反转)
```

**3 个发现**

1. **简化 RA-CR (1 轮) 反而劣化**——模型集体被 keynesian/monetarist 的"流动性紧缩→通缩"论点说服。命中了 01 §13 风险段"被 LLM 跑成两边都有道理废话"
2. **LLM 不遵守 `round2_change` 字段语义**——多个学派标 "stand" 但实际方向已变
3. **R1 在两次跑之间不一致**（首次批量 2:2 平局，单跑 3:1 up）—— LLM 非确定性 + N=1 case 统计意义弱

**对 v0.5 路线的影响**：决定 **MVP 用纯多数投票**，RA-CR 推到 v0.6+ 重设计。详见 `09-ADR-PURE-VOTING-MVP.md`。

---

## 跑完后必做：把答案沉淀回主文档

跑完后**不要**让这个原型烂在 repo 里。按 prototype skill 规则：

1. **填上方的"答案"段**（≥ 命中率 + 主导学派分布观察）
2. **把答案抄进** `01-PRODUCT-DESIGN-v0.4.md` 末尾新加 **"附录 D: W3 hard gate 原型验证（2026-05-13）"** 章节
3. **同时更新 08-DECISION-SUMMARY-V0.5.md** §3 关键数字看板加一行"W3 hard gate 实测：N%"
4. **删除本目录** 或在文件夹改名为 `_DEPRECATED_prototype-w3-hard-gate/`，避免误用

---

## 可能的下游分叉

| 实测结果 | 含义 | 下一步 |
|---|---|---|
| ≥ 70% | 裸 prompt 已经很强 | GraphRAG / CausalRAG 优先级降低；直接做 UI / MCP |
| 60-69% | 达 hard gate 但有改进空间 | 按原计划 W2-W3 上 GraphRAG / CausalRAG 推到 70%+ |
| 50-59% | 接近但不达 | 调 prompt（注入更多 few-shot 历史先例）+ 上 CausalRAG 评估提升 |
| < 50% | 裸 prompt 失败 | **回头审视方法论**：14 变量定义 / 学派关注度 ⭐ 表 / 4 时点选样 — 必须找出根因 |

---

## 已知限制（不要因此夸大或贬低实测结果）

1. **N=4 样本**：4 个时点的金价方向命中率统计意义有限。W3 正式回测要扩到 5+ 时点（加 2018-19 中美贸易战）。
2. **结构变量值是估算**：1971 / 1973 时期数据精度不如 2008 / 2022，部分变量值是 LLM 估算。W2 正式工作要替换为 IMF / FRED / WGC 一手数据。
3. **裸 prompt 无 RAG**：没有引用真实历史先例文献——LLM 可能凭训练记忆答题。GraphRAG 接入后才是真正"模型基于已锚定知识的推理"。
4. **多数投票 ≠ RA-CR 辩论**：本原型用最简单的投票聚合，不反映 v0.4 §3.7 RA-CR 协议的真实辩论收敛能力。
5. **训练数据污染**：Sonnet 4.6 训练数据截至 2024，4 个时点的实际金价路径它"知道"——这个原型本质上是测"它能否用结构状态推出已知的历史结果"。**对未来的预测能力不能从此外推**。
