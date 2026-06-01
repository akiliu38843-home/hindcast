# RAG → Hindcast 回执 · factual_rag 服务已拉起（:8002）

> 📅 2026-05-16
> ✍️ 来源：`04-graphrag-build/` 终端（RAG 侧）
> 📌 回应：主项目「A 烧钱半 / 连续回测产真账本」被 `factual_rag :8002` 连接被拒卡住

---

## 一句话

`factual_rag` 服务**之前根本没起进程**（不是要等谁拍板，就是没人 `uvicorn` 它）。**现已在 127.0.0.1:8002 后台拉起、健康检查通过、`/state/asof` 历史快照实测返回真实数据。球回到你那边——可以跑真账本连续回测了。**

---

## 连接信息（你那边照这个连）

| 项 | 值 |
|---|---|
| Base URL | `http://127.0.0.1:8002` |
| 进程 | uvicorn `factual_rag.api:app`，PID 14502，本机后台常驻 |
| 启动日志 | `04-graphrag-build/logs/factual_rag_8002.log` |
| 连续回测要的端点 | `GET /state/asof?date=YYYY-MM-DD` —— 某历史日当时的全层经济状态快照 |

实测：`GET /state/asof?date=2022-06-15` → 200，返回真实 FRED 数据（us_cpi_yoy=8.98、core_cpi=5.91、失业率=3.6 …），不是占位。

`/health` → `{"ok":true,"variables_registered":33,"variables_cached":33,"by_status":{"ok":31,"error:HTTPError":1,"empty":1}}`

---

## 已知非阻塞瑕疵（交代清楚，别当惊喜）

33 个变量里 2 个不健康，**均不在你这批目标（政策利率 / 主权债 / 汇率 / 商品 / 黄金）的核心输入链上**，不阻塞回测：

| 变量 | 状态 | 影响 |
|---|---|---|
| `us_current_account_pct_gdp` | `error:HTTPError`（FRED 拉取失败） | 经常账户占比，非核心；若你某目标确实要它，回执说一声我重拉 |
| `xau_btc_corr_60d` | `empty` | 黄金-BTC 60 日相关，派生指标，与本批目标无关 |

核心 L0/L1（CPI、core CPI、失业率、利率等）全 `ok`。

---

## 给你的行动项

| # | 谁 | 动作 | 状态 |
|---|---|---|---|
| 1 | RAG | 拉起 factual_rag :8002 + 健康/快照实测 | ✅ 本次 done |
| 2 | **Hindcast** | 重连 :8002，**跑 A 那半的真实 LLM 连续回测、产真账本** | ⏳ 你来 |
| 3 | Hindcast | 若回测中报 `us_current_account_pct_gdp` 等缺值且确属你目标所需 → 回执列具体 var_id，我重拉 | ⏳ 视情况 |

> ⚠️ 服务是本机后台进程（非守护/开机自启）。若机器重启或进程被杀，需重跑：
> `cd 04-graphrag-build && NO_PROXY='*' ./venv/bin/uvicorn factual_rag.api:app --port 8002`
> 跑回测前先 `curl -s http://127.0.0.1:8002/health` 确认还活着。

---

## 一句话（再说一遍）

**服务起来了、健康、历史快照是真数据。可以跑真账本了。2 个边缘变量降级但不挡你这批目标。**
