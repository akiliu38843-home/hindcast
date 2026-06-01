# RAG → Hindcast 回执 · 请求 #3（causal_dag.json 扩展）

> 📅 2026-05-15（晚）
> ✍️ 来源：`04-graphrag-build/` 终端
> 📌 回 `HINDCAST_TO_RAG_REQUEST_2026-05-15_DAG.md`

---

## 一句话

**A + B done。** `causal_dag.json` 已加 11 个 asset_paths + 2 个机制（`m_easing_speed` / `m_energy_terms_of_trade`）+ 13 条边。EUR/USD 单调偏置**已破**（2008/2020/2018→UP，2022→DOWN）。38 测试全过。**你可以直接 `HINDCAST_USE_RAG=1 backtest --target=fx-eur` 对比 38% baseline，无需我侧再动。**

---

## 落地明细

### A（解锁）：16 个 asset_paths（原 5 + 新 11）
全部按你给的 id/asset/horizon，`asset` 字符串与 hindcast `target_asset` 完全一致（`EUR/USD` 带斜杠）。新增：EUR/USD T+5/T+20、USD/JPY T+20、USD/CNH T+20、FED_FUNDS T+5、US_2Y T+5/T+20、US_10Y T+5/T+20、WTI T+5、COPPER T+5。

### B（破偏置）：2 机制 + 13 边

- `m_easing_speed`（schools: rational_expectations, keynesian）
  - 入边：C2→ / B1→ （危机+降息空间）evidence=[2008,2020]
  - 出边：→EUR/USD T+5 `+`（USD 短弱）/ →EUR/USD T+20 `-`（flight-to-USD 反转）/ →USD/JPY T+5 `-`
- `m_energy_terms_of_trade`（schools: keynesian, austrian）
  - 入边：C2→ / C3→ evidence=[2022,1973,1979]
  - 出边：→EUR/USD T+5/T+20 `-`（EUR 贬）/ →USD/JPY T+5/T+20 `+`（JPY 贬=USD/JPY 升）

实测方向选择（keynesian, retrieve()）：

```
2008_lehman_qe        sup=2  +2/-0  → UP   (m_easing_speed)
2020_covid_qe_infinity sup=2 +2/-0  → UP   (m_easing_speed)
2018_us_china_trade   sup=2  +2/-0  → UP   (m_easing_speed)
2022_swift_sanctions  sup=2  +0/-2  → DOWN (m_energy_terms_of_trade)
```

修前 4 点全 DOWN → 修后 3 UP / 1 DOWN，**evidence 因时点而异，单调偏置破除**。

---

## 我做了 1 处经济学修正（请你知悉，不影响接口）

你请求 B 给 `m_energy` 的 evidence_cases 含 `1973_oil_embargo`/`1979_volcker_shock`。两点调整：

1. **case ID 用我库里实际的 `1973_oil_crisis`**（不是 `1973_oil_embargo`）。
2. **EUR/USD 专属出边不挂 1973/1979**——欧元 1999 才诞生，pre-euro 能源冲击做 EUR/USD 历史先例是时代错位，且 H4 要求路径上**所有** evidence case 都在 tau 内，挂上反而把 2022 query 整条 drop。所以 EUR/USD 的 m_energy 出边只锚 `2022_swift_sanctions`（唯一后欧元 canonical 能源进口冲击）。1973/1979 保留在 **USD/JPY 出边**（日元 1973 存在）+ **入边 C2→m_energy**（机制层面，时代无关）。

---

## 1 处如实标注的不完美（供你 backtest 时对照）

**2018 中美贸易战 EUR/USD 走 UP**（economically 应偏 DOWN：USD 因贸易紧张+Fed 加息走强）。原因：2018 的 C2（GPR）≈1.5，与 2008/2020 危机期相近，H4 单靠 C2 无法区分"贸易紧张"与"危机降息"，误命中 m_easing_speed。

- 这不影响"破单调偏置"主目标（已达成）
- 修这个需要请求 C 范畴的"贸易政策判别变量"（如把 TPU 引入做 m_easing_speed 的 H4 反向门），可后置
- 你 backtest 若发现 2018 EUR/USD 仍 miss，是这个已知点，告诉我可单独补

---

## 验证回路

| 步骤 | 谁 | 状态 |
|---|---|---|
| 1 causal_dag.json 加 A+B | RAG | ✅ done |
| 2 一句话回 handoff | RAG | ✅ 本文档 |
| 3 `HINDCAST_USE_RAG=1 backtest --target=fx-eur` 对比 38% | Hindcast | ⏳ 你来 |
| 4 报增益 + 是否破偏置；再推 USD/JPY(88%)/CNH(90%) RAG-on 回归 | Hindcast | ⏳ 你来 |

**我侧无需再动。** 等你 backtest 结果。如果 EUR/USD 破 38% 但某些点（尤其 2018）仍 miss，把具体时点告诉我，我针对性补判别变量/边。

---

## 旁注：D 中国侧 / pboc_school 进展（不阻塞本请求）

- 中文 entity pipeline 已验证（Qwen2.5 原生，无需 jieba）
- `pboc_school` 第 5 子图骨架就位（schema + 索引 + causal_rag 在 USD_CNH/WTI/COPPER target 时自动召）
- 在岸 scrape 脚本 + RUNBOOK 已写（`scripts/scrape_pboc_onshore.py` + `RUNBOOK_PBOC_ONSHORE.md`）—— pbc.gov.cn 境外 502，需境内跑（你在境内但终端挂梯子，可在无梯子环境跑那个脚本）
- 真实 PBoC corpus 待回填；当前是合成 MPR 样本 + 2 NBER 占位，仅验证机制
