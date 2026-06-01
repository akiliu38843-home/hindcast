# graphrag_local — 零成本 GraphRAG（Ollama + Qwen2.5）

> 设计文档：见 `04-EXECUTION-4学派-GraphRAG-构建.md` §10 "降本方案"
> 上游：消费 `corpus/<school>/*.md`（Step 0-2 产物）
> 下游：被 `causal_rag.GraphRAGClient` 通过 HTTP `/query` 调用

## 为什么自写而不用 Microsoft GraphRAG / nano-graphrag

| 维度 | MS GraphRAG | nano-graphrag | **本目录** |
|---|---|---|---|
| LLM | OpenAI 硬绑定 | 支持本地但需配置 | Ollama 原生 |
| 系统代理兼容 | 默认走代理（与本机 OpenAI 调用冲突） | 同 | 显式 `proxies={'http':'','https':''}` 绕过 |
| 成本 | $300-500 / 4 学派 | 同等数量级（API 调用未减少） | **$0** |
| 与 CausalRAG schema 兼容 | 需要适配层 | 同 | 原生 `{answer, entities, relations}` |

## 数据流

```
corpus/<school>/*.md
   │
   ├─ chunk.py     →  Chunk[]  (~600 tokens, 80 overlap)
   │
   ├─ extract.py   →  Ollama Qwen2.5-7B
   │                  · system prompt (学派身份 + 5 类实体 + 5 类关系)
   │                  · user prompt (chunk_text)
   │                  · response: strict JSON
   │
   ├─ build_index  →  merge → SchoolIndex (entities + relations + chunks)
   │                  · 保存：indices/<school>/graph.json
   │                  · 幂等：已抽取过的 chunk 跳过
   │
   └─ query_api    →  FastAPI :8001/query
                      · 入参：{school, query, top_k}
                      · 出参：{answer, entities, relations}
                      · 检索：tokens × name overlap × edge degree
                      · 可选 synthesize=True → LLM 综合回答
```

## 快速跑

```bash
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build

# 0. Python 3.9 兼容性补丁（causal_rag schemas 用了 PEP 604 X | None 语法）
./venv/bin/pip install eval_type_backport

# 1. 拉模型（一次性 ~5 GB）
ollama pull qwen2.5:7b-instruct

# 2. 索引（默认每书最多采 30 chunks；可调）
./venv/bin/python -m graphrag_local.build_index monetarist
./venv/bin/python -m graphrag_local.build_index --all --max-chunks-per-doc 30

# 3. 起 Query API
./venv/bin/uvicorn graphrag_local.query_api:app --host 0.0.0.0 --port 8001

# 4. 测试（与 causal_rag.GraphRAGClient 一致）
curl --noproxy '*' -s -X POST http://localhost:8001/query \
  -H "Content-Type: application/json" \
  -d '{"school":"monetarist","query":"What did Friedman say about inflation?","synthesize":true}' \
  | python3 -m json.tool
```

> 🌐 **系统代理注意**：如果本机有 http_proxy / Clash 类代理，curl / requests 调本机 8001 会经代理返回 502。
> 解决方式：环境变量 `NO_PROXY='*'`（uvicorn 启动时 + GraphRAGClient 调用时都要带），或者在
> requests 调用里显式 `proxies={'http':'','https':''}`（已在 `extract.py` / `query_api.py` 里设置）。

## 单 chunk 成本估算

- Qwen2.5-7B Q4 on M-series：~20 tok/s
- 每个 chunk ~600 输入 + ~400 输出 = ~50 sec
- 默认每书 30 chunks ≈ 25 min / book
- 4 学派合计约 9 本：~4 小时全跑完（vs OpenAI 路径数小时 + $300-500）

## 与 CausalRAG 的对接点

`graphrag_local/query_api.py` 返回的 `entities` / `relations` 字段直接被
`causal_rag.graphrag_client.GraphRAGClient.query()` 解析：

```python
GraphRAGResult(
    school=req.school,
    answer=data.get("answer", ""),
    entities=data.get("entities", []),     # ← 这里
    relations=data.get("relations", []),   # ← 这里
)
```

然后 CausalRAG retriever 在 Step 1 拿到 entities/relations，进入 Step 2 的
DAG 路径枚举（见 05-CausalRAG 设计文档 §4）。

## 已知限制（v0.1）

| 项 | 现状 | 改进方向 |
|---|---|---|
| 召回方式 | 纯关键词 + 实体名子串匹配 | 加 BGE-M3 嵌入做语义召回（v0.2）|
| Chunk 采样 | 每书 30 chunks 均匀采样 | 用 TF-IDF 选 entity-rich chunks |
| 跨学派 CONTRADICTS 边 | 仅在 chunk 内被 LLM 抽出 | 完整索引后跑一遍 cross_school 文档批处理 |
| 模型 | Qwen2.5-7B Q4 | 升级到 Q8 或 14B 提高抽取质量（如果 RAM 够）|
| Answer synthesize | 默认关闭（节省时间） | causal_rag 不依赖 answer 字段 |

## 重建已有索引

每个 chunk 已抽取 → 跳过；想要重抽取一个学派：

```bash
rm -rf graphrag_local/indices/<school>/
./venv/bin/python -m graphrag_local.build_index <school>
```
