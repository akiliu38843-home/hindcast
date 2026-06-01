# RUNBOOK：在岸抓取 PBoC corpus（中国境内执行）

> 📅 2026-05-15
> 🎯 目的：补齐 `pboc_school` 第 5 子图的真实 PBoC 政策文献 corpus
> ⚠️ 背景：pbc.gov.cn 在中国境外返回 502（不可达），所以这一步必须在**中国境内**机器跑
> 📌 本文档自洽，不依赖任何对话上下文

---

## 为什么需要这一步

`pboc_school` 子图的骨架（schema / 索引 / causal_rag 召回接线 / 中文 entity pipeline）
都已就绪并验证通过。**唯一缺的是真实 PBoC 政策文献内容** —— 因为境外拉不到 pbc.gov.cn。

当前 `corpus/pboc_school/` 里只有：
- 1 份**代表性中文 MPR 样本**（按真实结构 + 术语手写，验证机制用）
- 2 篇可达的中国货币政策 NBER 学术论文（占位）

这一步把真实的 PBoC 货币政策执行报告 / 公开市场公告 / 国务院政策抓回来替换。

---

## 前置条件

1. 一台**中国境内**能正常访问 `www.pbc.gov.cn` 的机器（浏览器能打开即可）
2. 该机器上有这个项目目录的副本（至少 `04-graphrag-build/scripts/` + `corpus/`）
3. Python 3.9+ 和 `requests` 库
   ```bash
   pip install requests
   # 或直接用项目 venv：04-graphrag-build/venv/bin/python
   ```

> 不需要 Ollama / GraphRAG / 索引环境 —— 这一步**只下载文件**。索引在境外机器做。

---

## 执行步骤

### Step 1：连通性自检

```bash
cd 04-graphrag-build
python scripts/scrape_pboc_onshore.py --dry-run
```

- 若打印 `✓ pbc.gov.cn 可达，开始抓取` → 继续 Step 2
- 若打印 `✗✗✗ pbc.gov.cn 不可达` → 你不在境内，或网络异常，换机器

dry-run 只列出将抓什么，不下载。

### Step 2：正式抓取

```bash
# 默认：近 8 期货币政策执行报告 + 20 条公开市场公告 + 20 条国务院政策
python scripts/scrape_pboc_onshore.py

# 只要货币政策执行报告（最稳、最核心）：
python scripts/scrape_pboc_onshore.py --mpr-only --max-mpr 12
```

抓取产物落到 `04-graphrag-build/corpus/pboc_school/`：
- `<doc_id>.pdf` 或 `<doc_id>.md`
- `<doc_id>.metadata.json`（sidecar，自动被后续 pipeline 识别）

### Step 3：把 corpus 同步回境外索引机器

把 `04-graphrag-build/corpus/pboc_school/` 整个目录传回境外那台跑 GraphRAG 的机器，
覆盖/合并同名目录即可。传输方式自选（git / scp / 网盘 / U 盘）。

> 注意：只需要同步 `corpus/pboc_school/`，其它目录不用动。

### Step 4（境外机器）：索引进第 5 子图

回到境外机器，在 `04-graphrag-build/`：

```bash
./venv/bin/python scripts/pdf_to_md.py            # PDF → markdown（幂等）
./venv/bin/python scripts/add_frontmatter.py      # 读 sidecar 注入 frontmatter
./venv/bin/python -m graphrag_local.target_tagger --school pboc_school
./venv/bin/python -m graphrag_local.build_index pboc_school --max-chunks-per-doc 30
```

build_index 是幂等的——之前已索引的 chunk 跳过，只索引新抓回来的。

### Step 5（境外机器）：让 pboc_school 生效

```bash
pkill -f 'uvicorn graphrag_local'
NO_PROXY='*' ./venv/bin/uvicorn graphrag_local.query_api:app --port 8001 &
```

验证：
```bash
curl --noproxy '*' -X POST http://127.0.0.1:8001/query \
  -H "Content-Type: application/json" \
  -d '{"school":"pboc_school","query":"人民币 中间价 货币政策","top_k":5}' \
  | python3 -m json.tool
```
应返回 PBoC 政策实体（中间价机制 / MLF / LPR / 逆回购 等）。

---

## 抓取失败排查

| 症状 | 原因 | 处理 |
|---|---|---|
| `✗✗✗ pbc.gov.cn 不可达` | 不在境内 / 网络问题 | 换境内机器，或确认能用浏览器打开 pbc.gov.cn |
| `未从列表页解析出详情链接` | PBoC 站点结构改版 | 脚本会自动存 `corpus/pboc_school/_debug_mpr_index.html`，把它发回境外人工看新结构，更新 `scrape_pboc_onshore.py` 的正则 |
| PDF 下载到 0 字节 / 非 PDF | 反爬 / 链接跳转 | 脚本已校验 `%PDF-` 头，跳过坏文件；可加大 `--max-mpr` 容错 |
| gov.cn 拉不到 | gov.cn 偶尔限流 | 加 `--mpr-only` 先只抓 PBoC，gov.cn 单独重试 |

---

## 抓取范围说明（对应 hindcast `pboc_school` spec）

| spec 要求 | 本脚本覆盖 | 备注 |
|---|---|---|
| PBoC 货币政策执行报告（季度 PDF）| ✅ `scrape_mpr` | 核心，最高优先级 |
| 公开市场业务交易公告 | ✅ `scrape_omo` | policy 信号（逆回购/MLF 操作）|
| 国务院常务会议公报 | ✅ `scrape_gov`（gov.cn 政策最新）| 年度/不定期政策定调 |
| 新华社经济版 + 财联社 RSS | ❌ 未含 | 这是**事件流**，应进 `factual_rag/events/` 中文源，单独做（v0.3）|
| 中国 CPI/Core CPI/PMI/社融 时序 | ❌ 未含 | 这是**数值变量**，应进 `factual_rag` 数值层（FRED 已有部分中国数据）|

> 本脚本只负责 corpus **文献**部分。事件流 + 数值时序是 factual_rag 的活，需要另外的在岸抓取（新华社/财联社 RSS + 国家统计局），等这批 corpus 跑通后再做。

---

## 一句话

**在境内机器跑 `python scripts/scrape_pboc_onshore.py`，把 `corpus/pboc_school/` 传回境外，跑 4 行索引命令，第 5 子图就有真实 PBoC 政策文献了。** 脚本自带连通性自检和站点改版的 debug dump，失败可排查。
