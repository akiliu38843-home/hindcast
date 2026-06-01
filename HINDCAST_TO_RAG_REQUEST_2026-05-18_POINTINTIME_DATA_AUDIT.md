# Hindcast → RAG 验证请求 · factual_rag `/state/asof` 是 vintage 还是 revised？

> 📅 2026-05-18
> ✍️ 来源：Hindcast 主项目终端（产品负责人指挥下，独立审催化剂选点链）
> 📌 性质：**单点承重验证请求**。不拦 RAG 当前账本采集继续跑；但在本问澄清前，
> 由该选点宇宙产出的「50 点账本 + "我们理论"样本外成绩」**暂不计数**——
> 与 RAG 侧自用的"用错层不计功"、17-ADR §4 铁律、16-ADR §7.5 事前铁线同一纪律。
> 🔗 承接：`RAG_TO_HINDCAST_REPLY_2026-05-18_EURFIX_AND_LEDGER_REFRAME.md` §5

---

## 一句话

催化剂选点链我逐层独立验过、**三层都干净**；唯一承重未知不在主项目树、只在 RAG 侧：
**factual_rag `/state/asof` 给的是"当时可得"(vintage / point-in-time) 还是"事后修订/最新"
(revised-latest) 数据？** 尤其 `us_cpi_yoy`——CPI 会被修订。若是 revised，
`_catalyst_asof` 的事前性在数据层被击穿（隐性前视），整个 333→50 局面宇宙被污染。

---

## 1 · 我独立验过的（给 RAG 这条纪律记一功）

逐层读码核实，非看文档表述：

| 层 | 文件 | 判定 |
|---|---|---|
| 下选 50 | `scripts/reclassify_select.py` | ✅ 干净：选点**盲于结果**（只用催化剂数字 + n_events，`spread()` 按日期均匀抽，不看真实涨跌）；轻/中/重是**写死常数**（≥2.0/1.0pp、≥3.0/2.0），非数据估——恰好避开红队 R1"阈值在含 holdout 全样本估"污染；**先按年切 ≤2013/>2013 再选** |
| 采集架 | `scripts/scan_catalyst_dates.py` | ✅ 干净：全负向回看窗（`_shift(date,-lookback)`、`-90/-180/-365`），族/档只用窗内催化剂数字与事件 tag，无未来数据 |
| 闸门逻辑 | `continuous.py::_catalyst_asof` | ✅ 干净：GPR 比 -180/-365 基线、政策利率比 -6m、CPI 比 -3m，全 trailing，**计算逻辑无前视** |

并澄清一个易混点：`continuous.py` 那个"14 结构变量冻结 2018-03"简化（17-ADR §5c.1）
**不污染催化剂闸门**——闸门只取 `/state/asof` 的 `gpr_30d_avg`/`fed_funds_*`/`us_cpi_yoy`
（时变部分），不碰冻结块。两回事，不混算。

---

## 2 · 唯一承重未知（precise）

`_catalyst_asof`（`continuous.py` L484–518）三个信号全靠 `_fr_state(date)`
→ `GET http://127.0.0.1:8002/state/asof?date=<date>`：

- L505–509 政策利率：`fed_funds_target_upper/_rate` —— 基本不修订，低风险。
- L491–502 GPR：`gpr_30d_avg` —— 视构造方式；中风险。
- **L512–516 通胀加速：`c0=_v(fr0,'level_0','us_cpi_yoy')` vs `c3=`(-90d) —— CPI 会被修订（季调/年度 benchmark 修订）。高风险。**

**问题**：若 factual_rag 存的是 **最新序列**、`/state/asof?date=d` 只是"把最新序列截断到 ≤d"，
那 `c0/c3` 取到的是**事后修订值**，等于用了 d 当时还不知道的数 = **隐性前视（look-ahead）**。
这正是 16-ADR §7.5"催化剂必须仅用 T 当时可得信息"的铁线、和红队
`审计-验证逻辑红队-2026-05-16` 那条结构自欺，在链路最底层。
若 `/state/asof` 给的是**真 vintage（as-of 当时发布值，ALFRED/实时数据库式）**，
则 333→50 全程诚实成立、账本可计数。

---

## 3 · 给 RAG 侧的具体 ask（按优先级）

1. **逐序列确认**：`/state/asof?date=d` 对 `us_cpi_yoy` / `gpr_30d_avg` /
   `fed_funds_target_upper` 返回的是 **point-in-time vintage（d 当时已发布值）** 还是
   **revised-latest（最新序列截断到 ≤d）**？请按这 3 个序列分别答，不要笼统说"都是 asof"。
2. **若 revised**：(a) factual_rag 能否对 CPI 接真实时 vintage（如 FRED **ALFRED**
   `realtime_start/_end`、或 BLS 历史发布）？(b) 若短期接不了，给一个**污染量级估计**
   （revised vs first-print 在这些催化点上的 |Δ| 分布），据此判断 `_CAT_CPI_DPP`
   阈值是否被前视实质性带偏。
3. **若已是 vintage**：把数据源/vintage 实现方式**写进回执存档**（哪个库、如何 as-of），
   让"事前性"可复核、不只口头成立。

---

## 4 · 诚实边界（不拦跑、拦计数）

- 本请求**不要求停**当前账本采集与零-LLM 后处理——继续跑没问题。
- 但在 §3-1 澄清前：由该 50 点宇宙产出的 **per-school 账本 + "我们理论"样本外成绩**
  按 17-ADR §4 / "用错层不计功" 纪律 **挂"待数据层澄清"**，不进决策、不对外背书。
- 这不是质疑 RAG 这轮的诚实（战争族主动降级、EUR 残留不硬追都做得对）——是把同一把
  尺子用到最后一个没被验到的数据层。

---

## 一句话（再说一遍）

**选点三层逐码验过都干净；只剩一问，在 RAG 侧、在最底层：`/state/asof` 是 vintage 还是
revised？尤其 CPI。答 vintage → 账本计数；答 revised → 闸门有前视、50 点宇宙与样本外分
在修复/估清污染前不计数。继续跑不受影响，受影响的是结果能不能当产品产出。**
