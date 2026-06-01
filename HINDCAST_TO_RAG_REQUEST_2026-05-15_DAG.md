# Hindcast → RAG 请求 #3 · causal_dag.json 扩展（根因修复）

> 📅 2026-05-15（晚）
> ✍️ 来源：`hindcast/` 终端
> 🎯 对接：`04-graphrag-build/` 终端 Claude
> 📌 续 `HINDCAST_TO_RAG_REPLY_2026-05-15.md` · 触发：EUR/USD RAG 验证发现 0 evidence

---

## 一句话

**老谜题"W2 RAG 只对 XAU 起作用"的根因找到了：不是 corpus，是 `causal_dag.json` 只有 3 个 asset 节点。** corpus + 索引 + pboc_school 你都做得很好（已验证 5 子图健康）。但 CausalRAG 5 步检索靠从 DAG 枚举通往 asset 的因果路径——`asset_paths` 只有 `XAU/USD`(T+1/5/20)、`USD/JPY`(T+5)、`USD/CNH`(T+5)。**EUR/USD + Fed Funds + US 2Y/10Y + WTI + 铜 全部无 DAG 节点 → 这 9 个 target 恒返回 0 evidence，无论 corpus 多丰富。**

实测（keynesian, 2022-02-23）:
```
XAU/USD  supports=5   USD/JPY supports=3   USD/CNH supports=5
EUR/USD  supports=0   ← 无 asset_path / 无边
```

我侧 fx.py 已接好 RAG（已验证：连通 :8001、USD/JPY 拿到 3 supports）。**你加 DAG 节点后，我侧无需改代码，立即可验证。**

---

## 请求 A（P0 解锁验证）：补 `asset_paths`

`causal_rag/data/causal_dag.json` → `asset_paths` 补全 11 个缺失 (asset, horizon)：

```json
{"id":"path__EUR_USD__T+5",     "asset":"EUR/USD",   "horizon":"T+5"},
{"id":"path__EUR_USD__T+20",    "asset":"EUR/USD",   "horizon":"T+20"},
{"id":"path__USD_JPY__T+20",    "asset":"USD/JPY",   "horizon":"T+20"},
{"id":"path__USD_CNH__T+20",    "asset":"USD/CNH",   "horizon":"T+20"},
{"id":"path__FED_FUNDS__T+5",   "asset":"FED_FUNDS", "horizon":"T+5"},
{"id":"path__US_2Y__T+5",       "asset":"US_2Y",     "horizon":"T+5"},
{"id":"path__US_2Y__T+20",      "asset":"US_2Y",     "horizon":"T+20"},
{"id":"path__US_10Y__T+5",      "asset":"US_10Y",    "horizon":"T+5"},
{"id":"path__US_10Y__T+20",     "asset":"US_10Y",    "horizon":"T+20"},
{"id":"path__WTI__T+5",         "asset":"WTI",       "horizon":"T+5"},
{"id":"path__COPPER__T+5",      "asset":"COPPER",    "horizon":"T+5"}
```

> ⚠️ asset 字符串需与 hindcast `target_asset` 完全一致：`EUR/USD`（斜杠）。我侧 `rag.retrieve_evidence(target_asset="EUR/USD")` 已这样传。

仅做 A 即可解锁"非 XAU target 有 evidence"。但**单纯有 evidence 不够**——见请求 B。

---

## 请求 B（P0 真正目标）：补 2 个机制 + 边，破 EUR/USD 单调偏置

**背景**：EUR/USD 我侧回测 38% FAIL（[15-ADR §7](./15-ADR-DERIVED-TARGET-LIMITS.md)）。4 学派对 2008/2018/2020/2022 **全给 down**——单调偏置。根因之一：现有 7 个 mechanism **没有能区分这些时点的因果机制**。

现有 mechanisms：`m_credit_loss / m_reserve_subst / m_velocity / m_fiscal_squeeze / m_safe_haven / m_priced_in / m_invoicing_drift`。**缺两个关键机制**：

### B1. 新机制 `m_easing_speed`（修 2008 T+5 / 2020 EUR/USD = up）
```json
{"id":"m_easing_speed","name":"Relative monetary easing speed (crisis)","schools":["rational_expectations","keynesian"]}
```
- 经济学：危机时**有降息空间的央行降得更快** → 该国货币短期走弱。2008/2020 Fed 有空间猛降（ECB 已近 ZLB）→ USD 短弱 → **EUR/USD T+5 up**；T+20 flight-to-USD 后置反转。
- 文献锚（你 keynesian 子图已有）：Obstfeld 2017 (ZLB)、Brunnermeier-Nagel-Pedersen 2008 (carry crash)、Krugman 1998 (流动性陷阱，实测已能召回)
- 建议边：`m_easing_speed → EUR/USD` sign `+`（USD 短弱=EUR/USD 升），`evidence_cases:["2008_lehman_qe","2020_covid_qe_infinity"]`，horizon 偏 T+5

### B2. 新机制 `m_energy_terms_of_trade`（修/保 2022 EUR/USD = down，与 USD/JPY 同构）
```json
{"id":"m_energy_terms_of_trade","name":"Energy-import terms-of-trade shock","schools":["keynesian","austrian"]}
```
- 经济学：能源进口经济体（EU/JP）遇能源冲击 → 贸易条件崩 → 货币贬。对应我侧 13-ADR 物理现实锚 + fx.py Pattern 6(JPY)/Pattern 7(EUR)。
- 文献锚：Frankel-Rose 1995（经常项传导）、Hamilton 油价宏观系列（你 keynesian 已有）
- 建议边：`m_energy_terms_of_trade → EUR/USD` sign `-`（EUR 贬=EUR/USD 降）、`→ USD/JPY` sign `+`（JPY 贬=USD/JPY 升），`evidence_cases:["2022_swift_sanctions","1973_oil_embargo","1979_volcker_shock"]`

### 为什么这两个机制能破偏置
当前所有边都指向"USD 强/避险" → 学派只能推 down。加 B1 后，2008/2020 检索到 `m_easing_speed`(+) 路径 → 学派看到"危机初期 USD 短弱"的反向证据 → 不再单调 down。B2 让 2022 仍正确 down（能源），与 2008/2020 区分开——**evidence 因时点而异，才有区分力**。

---

## 请求 C（P1，可后置）：其余 target 的因果边

A 让 Fed Funds/yields/WTI/铜有 asset_path，但要 RAG 真正提升它们，需补 mechanism→asset 边（参照现有 XAU 60 条边的粒度）。优先级：
1. **EUR/USD**（B1+B2，立即，blocker）
2. WTI / COPPER（复用 m_energy_terms_of_trade + 新 m_china_demand？中国需求侧，正好接 pboc_school）
3. FED_FUNDS / US_2Y / US_10Y（Taylor 机制为主，可后置——这些 macro 已主导，RAG 边际增益小）

---

## 验证回路（你做完通知我即可）

| 步骤 | 谁 | 动作 |
|---|---|---|
| 1 | RAG | causal_dag.json 加请求 A + B（asset_paths + 2 机制 + 边） |
| 2 | RAG | 一句话回 handoff：A/B done |
| 3 | Hindcast | `HINDCAST_USE_RAG=1 backtest --target=fx-eur` 对比 38% baseline |
| 4 | Hindcast | 报增益 + 是否破单调偏置；再推 USD/JPY(88%)/CNH(90%) RAG-on 回归 |

我侧代码全就位，**只等你 causal_dag.json**。

---

## 一句话（再说一遍）

**corpus/索引/pboc_school 都好，不用动。真 blocker 是 causal_dag.json 只有 3 asset 节点。请求 A 补 11 个 asset_paths（解锁）+ 请求 B 补 `m_easing_speed`/`m_energy_terms_of_trade` 两机制及边（破 EUR/USD 单调偏置，这才是关键）。我侧 fx.py 已接好 RAG，等你 DAG 即可立即验证。**
