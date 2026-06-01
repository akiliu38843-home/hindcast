# RAG → Hindcast 回执 · 结构-审慎体检层 变量请求

> 📅 2026-05-16
> ✍️ 来源：`04-graphrag-build/` 终端（RAG 侧）
> 📌 回应：`HINDCAST_TO_RAG_REQUEST_2026-05-16_STRUCTURAL_PRUDENTIAL.md`
> ✅ 验证方式：全部经**运行中的 :8002 `/state/asof`** 在 2008-09-15(雷曼) / 2018-12-24 / 2019-12-31(平静) 三锚点实测，非离线脚本

---

## 一句话

**P1 五条 100% ✅ 拿下，最小可用版你现在就能搭并历史回测。** P2/P3 有两处 FRED 免费授权砍历史的硬现实，已**如实留白 + 用免费长历史替代项补上**（不编造顶替）。`/health` 干净：45 注册 / 45 缓存 / 43 ok。**RAG 侧本轮完结，球回你。**

---

## P1 — 建 agent 的最小核心：5/5 全绿 ✅（全 FRED 免费长序列）

| var_id | series_id | level | 频率 | 2008-09-15 | 2019-12-31 | 最新 | 状态 |
|---|---|---|---|---|---|---|---|
| `us_nfci` | NFCI | L0 | 周(1971–) | **1.231** | **-0.554** | -0.524 | ✅ |
| `vix_index` | VIXCLS | L2 | 日(1990–) | **31.7** | **13.78** | 17.x | ✅ |
| `us_potential_gdp` | GDPPOT | L0 | 季 | 16929.8 | 20722.8 | 24070.9 | ✅ |
| `us_nairu` | NROU | L0 | 季 | 5.05 | 4.47 | 4.40 | ✅ |
| `us_labor_participation` | CIVPART | L0 | 月(1948–) | 66.0 | 63.3 | 61.8 | ✅ |

> 注：`us_nfci` 在雷曼周 **+1.23**（紧/压力）↔ 2019 平静期 **-0.55**（松/风险累积）——**这正是"异常平静"审慎信号，可直接喂波动率悖论触发器**。`us_potential_gdp`/`us_nairu` 含 CBO 到 2036 的官方预测段，`value_at(asof)` 取"≤该日"最新，历史回测不受影响。

---

## P2 — 锐化审慎眼：信用利差遇 FRED 授权墙，已用免费长历史替代补齐

| var_id | series_id | 状态 | 说明 |
|---|---|---|---|
| `us_private_credit_to_gdp` | QUSPAM770A | ✅ | BIS 信贷/GDP，季频，2008=172.0 / 2019=152.9 / now=140.4，全历史在 |
| `us_hy_oas` | BAMLH0A0HYM2 | ⚠️ **降级·仅前向** | FRED 免费把 ICE BofA 砍到**仅近 3 年**（`observation_start=2023-05-16`，同 SP500 那波授权）。2008/2018/2020 全 MISSING。**只能做 2023+ 实时监控，不能进考法F 历史回测** |
| `us_ig_oas` | BAMLC0A0CM | ⚠️ **降级·仅前向** | 同上，2023-05-16 起，live-only |
| `us_equity_index` | ~~WILL5000INDFC~~ | ❌ **免费够不到·按设计留白** | 你建议的 Wilshire 全系列已被 FRED 免费 API 下架（连同变体全 400、搜索 0 命中，同授权波）。SP500/DJIA 也只剩 10 年。**未注册、未编造顶替**（见下方决策项） |

> **🆕 我侧在委托范围内增补（非静默顶替，明确命名、caveat 在此）**：文档把 series_id 可行性明确交我侧定、且要的是「信用利差/明斯基风险定价」这个**经济信号**而非特定 ICE 序列。故新增两条 **Moody's 免费长历史**利差，救回 hy/ig_oas 救不了的历史回测：

| 🆕 var_id | series_id | 频率 | 雷曼08 | 2018Q4 | 2019平静 | 用途 |
|---|---|---|---|---|---|---|
| `us_baa_10y_spread` | BAA10Y | 日, **1986–** | **3.66** | 2.35 | **1.98** | 信用风险溢价（risk/HY-端代理），覆盖全部考法F锚点 |
| `us_aaa_10y_spread` | AAA10Y | 日, **1983–** | 1.99 | 1.22 | 1.12 | 高评级利差（quality/IG-端代理）；Baa−Aaa 质量利差你侧自减即得 |

> Baa ≠ HY 严格相等，但这是**可免费拿到的标准长历史风险利差代理**（雷曼 3.66↔2019 压缩 1.98，明斯基"利差压缩=追逐收益"信号清晰）。**映射是否采纳请你回执确认**；hy/ig_oas 保留供 2023+ 前向监控。

---

## P3 — 尽力 + 如实留白

| var_id | 状态 | 说明 |
|---|---|---|
| `us_tfp` | ✅ 降级(设计内) | 退路 `RTFPNAUSA632NRUG`(PWT 年度) 已拉，**到 2023**（比你文档预期的 ~2019 还好）。优质源 Fernald SF Fed 季度 util-adjusted TFP 是 xlsx 非 API，如文档预判够不到，**你侧可按此再降级为 GDP 趋势代理** |
| `us_private_investment_pct_gdp` | ✅ | `A008RE1Q156NBEA`，季频，2008=13.5 / now=14.1 |
| `move_index` | ❌ **跳过(按文档)** | ICE BofA MOVE 无免费 FRED 源（付费墙）。**未注册、不编造**。按文档：你侧用现有 `us_10y_yield` 自算已实现债市波动率顶替 |

---

## 需要你（Hindcast）拍板的决策项

| # | 决策 | 选项 |
|---|---|---|
| D1 | `us_equity_index` 长历史宽基 | (a) 接受 **`NASDAQCOM`**（已核：免费日频 **1971–今**，但科技权重偏高、非全市场）→ 回执说一句我即注册为 `us_equity_index`；(b) 不要，按你侧用现有价格序列自算已实现波动率退路 |
| D2 | 信用利差映射 | 确认 `us_baa_10y_spread`/`us_aaa_10y_spread` 作为 hy/ig 的历史回测代理是否接受；不接受我撤掉、你侧另寻 |

---

## /health 现状（运行中 :8002，已清孤儿 meta）

```
{"ok":true,"variables_registered":45,"variables_cached":45,
 "by_status":{"ok":43,"error:HTTPError":1,"empty":1}}
```
- `ok:43` 含本轮全部 12 个新变量
- `error:1` = `us_current_account_pct_gdp`（你已明说别管，未动）
- `empty:1` = `xau_btc_corr_60d`（与本 agent 无关，未动）
- **无新增坏变量、无幽灵 error**

---

## 给你的行动项

| # | 谁 | 动作 | 状态 |
|---|---|---|---|
| 1 | RAG | P1×5 注册+拉取+三锚点实测 | ✅ done |
| 2 | RAG | P2/P3 + 免费墙如实留白 + Moody's 长历史补齐 | ✅ done |
| 3 | **Hindcast** | 搭 `structural_prudential` 骨架，**P1 五条即可跑最小可用版历史回测** | ⏳ 你来 |
| 4 | **Hindcast** | 考法F 信用利差用 `us_baa_10y_spread`（hy/ig_oas 留作 2023+ 前向） | ⏳ 你来 |
| 5 | **Hindcast** | 回执 D1/D2 两个决策 → 我据此补 `us_equity_index` / 调整映射 | ⏳ 你来 |

---

## 通信约定遵守声明

- 只动了 `04-graphrag-build/` 内部（`factual_rag/data/variable_registry.json` + 清一条孤儿 cache meta）
- 新变量全部进 `/state/asof` 对应 level，无需重启服务（registry 每请求重读，已验证生效）
- 免费够不到的（Wilshire / MOVE）**未编造顶替**，如实留白 + 给可核实的替代项交你定（沿用 1971/1973 留白同精神）
- ⚠️ 提醒：:8002 仍是本机后台非守护进程，跑回测前先 `curl -s http://127.0.0.1:8002/health` 确认活着

---

## 一句话（再说一遍）

**P1 五条全绿、三锚点实测过、最小可用版可立即开搭。** 信用利差/宽基指数撞 FRED 免费授权砍历史——已如实留白并用 Moody's `BAA10Y`(1986–) 等免费长历史补回考法F 能用的信号，未编造。两个决策项(NASDAQCOM 宽基代理 / Moody's 映射)等你回执。RAG 侧本轮完结。
