# 4 学派 GraphRAG 构建 — 执行手册

> 🎯 **目标**：为 Hindcast / 鉴往 项目的 4 个 AI 经济学家 Agent（奥地利 / 货币主义 / 凯恩斯 / 理性预期）构建专属知识图谱 RAG。每个 Agent 调用自己的子图，能引用真实文献 + 历史案例 + 数据信号偏好。
>
> 📅 预计工期：**2-3 全天**（含语料收集 + 索引构建 + 集成验收）
> 💻 执行：在**另一个终端**独立运行；本文档自洽，不依赖 Claude session 上下文
> 📁 产物落盘：`~/Desktop/Hindcast-鉴往/04-graphrag-build/`

---

## 0. 为什么用 GraphRAG（不是 vanilla RAG）

| 维度 | Vector RAG | **GraphRAG** |
|---|---|---|
| 命题间因果链 | ❌（每个 chunk 孤立）| ✅ "M2 ↑ → 通胀 ↑ → 金价 ↑" 整条链可查 |
| 跨学派辩论 | ❌ | ✅ CONTRADICTS 边连接对立命题 |
| 历史案例-命题映射 | 弱（靠相似度）| ✅ EXPLAINS 边直接连 |
| 概念-人物-文献网状关系 | 扁平 | ✅ 图原生表达 |

**核心动机**：4 学派 Agent 辩论时，**奥地利 Agent 要能直接引用米塞斯对 1971 的预言**，**货币主义 Agent 要能反驳奥地利对 M2 流通速度的忽视**。这种交叉引用是 vector RAG 做不到的。

---

## 1. 整体架构

```
┌──────────────────────────────────────────────────┐
│ GraphRAG 系统（4 个子图 + 跨学派关系层）          │
│                                                  │
│  奥地利学派子图    货币主义子图                   │
│  ├─ Concepts      ├─ Concepts                    │
│  ├─ Persons       ├─ Persons                     │
│  ├─ Documents     ├─ Documents                   │
│  ├─ HistoryCases  ├─ HistoryCases                │
│  └─ DataSignals   └─ DataSignals                 │
│       ↕ CONTRADICTS 边                            │
│  凯恩斯主义子图    理性预期子图                   │
│  ├─ ...           ├─ ...                         │
│                                                  │
└──────────────────────────────────────────────────┘
                       ↓
          ┌────────────────────────┐
          │ Query API (REST / SDK) │
          │  /query?school=austrian │
          │   &topic=gold_dynamics  │
          └────────────────────────┘
                       ↓
            被 Hindcast Agent 调用
```

**节点类型**（共 5 类，每学派一份）：

| 节点 | 例（奥地利学派）|
|---|---|
| `Concept` | "Austrian Business Cycle Theory", "Sound Money", "Time Preference" |
| `Person` | "Carl Menger", "Ludwig von Mises", "F.A. Hayek", "Murray Rothbard" |
| `Document` | "Denationalisation of Money (Hayek 1976)", "Human Action (Mises 1949)" |
| `HistoryCase` | "1971 Nixon Shock", "2008 QE Predictions", "2022 SWIFT Weaponization" |
| `DataSignal` | "CBI ↓", "M2 ↑", "央行黄金购买 ↑", "美元储备占比 ↓" |

**边类型**（关键 6 种）：

| 边 | 起点 | 终点 | 例 |
|---|---|---|---|
| `PROPOSES` | Person | Concept | Mises → ABCT |
| `CITED_BY` | Document | Concept | Human Action → ABCT |
| `PREDICTS` | Concept | DataSignal direction | ABCT → "CBI↓ ⇒ 黄金 ↑" |
| `EXPLAINS` | Concept | HistoryCase | ABCT → 2008 QE |
| `CONTRADICTS` | Concept (A 派) | Concept (B 派) | ABCT ⊥ Keynesian Multiplier |
| `INFORMS_PROMPT` | Concept | (Agent prompt 字段) | "Sound Money → bias=long_gold" |

---

## 2. 环境准备（Step 0）

### 2.1 系统要求
- macOS / Linux
- Python 3.11+
- ≥ 16 GB RAM（索引构建时 LLM 调用并发会占内存）
- ≥ 20 GB 磁盘（语料 PDF + 向量索引）

### 2.2 创建项目结构

```bash
cd ~/Desktop/Hindcast-鉴往
mkdir -p 04-graphrag-build/{corpus,index,query_api,logs}
mkdir -p 04-graphrag-build/corpus/{austrian,monetarist,keynesian,rational_expectations,cross_school}
cd 04-graphrag-build

# Python 虚拟环境
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
```

### 2.3 安装 GraphRAG（用 Microsoft 官方版）

```bash
pip install graphrag==0.5.0
# 顺带装常用工具
pip install pypdf2 markdown beautifulsoup4 requests lxml
pip install anthropic openai tiktoken
```

> 替代方案：如果硬盘 / API 预算紧，可改用 [nano-graphrag](https://github.com/gusye1234/nano-graphrag)（轻量版，pip install nano-graphrag）。本文档以 Microsoft GraphRAG 为主线。

### 2.4 API Key 配置

```bash
# ~/.zshrc 或 .env
export ANTHROPIC_API_KEY="sk-ant-..."          # 抽取 + 嵌入
export OPENAI_API_KEY="sk-..."                  # 仅作 embedding fallback
```

GraphRAG 默认用 OpenAI；如果要走 Anthropic，需要包 [LiteLLM proxy](https://github.com/BerriAI/litellm) 或改 config。**推荐**用 OpenAI 跑 GraphRAG（成本可控），与 Hindcast Agent 调用层 Claude 分离。

---

## 3. 语料收集（Step 1，约 0.5 天）

> 每学派目标：**4-6 本核心文献 + 30-50 个历史案例片段 + 关键论文摘录**。语料越精炼越好，**质量远比数量重要**。

### 3.1 奥地利学派语料清单

| 文献 | 来源 | License | 下载方式 |
|---|---|---|---|
| Menger《Principles of Economics》(1871, 译本) | [mises.org/library](https://mises.org/library/principles-economics) | 公开 | PDF 直下 |
| Mises《Human Action》(1949) | [mises.org/library/human-action](https://mises.org/library/human-action) | 公开 | PDF |
| Mises《The Theory of Money and Credit》(1912) | mises.org | 公开 | PDF |
| Hayek《Denationalisation of Money》(1976) | [IEA 官网](https://iea.org.uk/) | 公开 | PDF |
| Rothbard《Man, Economy, and State》(1962) | mises.org | 公开 | PDF |
| Hülsmann《The Ethics of Money Production》(2008) | mises.org | 公开 | PDF |
| **历史案例文集**：1971 奥地利学派评论 / 2008 米塞斯研究所警告 / 2022 制裁分析 | mises.org/blog 抓取 | 公开 | 用 `wget` 批量 |

**下载命令示例**：
```bash
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build/corpus/austrian

wget https://cdn.mises.org/Human%20Action_3.pdf -O human_action_mises.pdf
wget https://cdn.mises.org/Principles%20of%20Economics_5.pdf -O principles_menger.pdf
wget https://cdn.mises.org/Theory%20of%20Money%20and%20Credit.pdf -O theory_of_money_mises.pdf
wget https://cdn.mises.org/Man%2C%20Economy%2C%20and%20State%20with%20Power%20and%20Market.pdf -O man_economy_state_rothbard.pdf

# 米塞斯研究所博客（1971 / 2008 / 2022 主题）
mkdir -p mises_blog && cd mises_blog
for url in \
  "https://mises.org/wire/nixon-shock-50-years-later" \
  "https://mises.org/wire/2008-bailouts-still-haunting-us-today" \
  "https://mises.org/wire/weaponization-dollar"; do
  filename=$(basename "$url")
  curl -sL "$url" -o "${filename}.html"
done
```

### 3.2 货币主义语料清单

| 文献 | 来源 | License |
|---|---|---|
| Friedman & Schwartz《A Monetary History of the United States 1867-1960》(1963) | 学术机构购买 / 二手 PDF | 谨慎使用 |
| Friedman《The Optimum Quantity of Money》(1969) | 论文集，部分可在 NBER 找 | 部分公开 |
| Friedman《Capitalism and Freedom》(1962) | Internet Archive | 公开 |
| Friedman《Monetary Policy in a Fiat World》Nobel 演讲 (1976) | NobelPrize.org | 公开 |
| Lucas《Studies in Business-Cycle Theory》(1981) | 学术 | 摘录式 |
| **历史案例**：1980 Volcker 紧缩、1971 后滞胀解读、QE 量化 | NBER working papers / SSRN | 公开 |

```bash
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build/corpus/monetarist

# Friedman Nobel 演讲（很短但是核心）
wget https://www.nobelprize.org/uploads/2018/06/friedman-lecture.pdf -O friedman_nobel_1976.pdf

# Capitalism and Freedom
curl -L "https://archive.org/download/CapitalismAndFreedom/Capitalism%20and%20Freedom.pdf" -o capitalism_freedom_friedman.pdf

# 摘录：M2 / 货币流通速度学派经典段落（手工整理为 .md）
echo "# 货币主义核心命题摘录" > monetarist_core_propositions.md
# ... (用户自行整理 200-500 字关键段落)
```

### 3.3 凯恩斯主义语料清单

| 文献 | 来源 | License |
|---|---|---|
| Keynes《The General Theory of Employment, Interest, and Money》(1936) | [marxists.org 镜像](https://marxists.org/reference/subject/economics/keynes/general-theory/) | 公开 |
| Minsky《Stabilizing an Unstable Economy》(1986) | Levy Institute / Internet Archive | 部分公开 |
| Krugman《End This Depression Now》(2012) | 二手 PDF | 谨慎 |
| Kelton《The Deficit Myth》(2020) MMT 视角 | 二手 | 谨慎 |
| Wray《Modern Money Theory》(2012) | levyinstitute.org | 公开 |
| **历史案例**：1973 滞胀凯恩斯派失败 / 2008 财政刺激 / 2020 疫情财政 | Krugman 博客 + NYTimes | 公开 |

```bash
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build/corpus/keynesian

# General Theory
wget https://www.marxists.org/reference/subject/economics/keynes/general-theory/keynes-general-theory.pdf -O general_theory_keynes_1936.pdf

# Levy Institute MMT papers
wget https://www.levyinstitute.org/pubs/wp_778.pdf -O mmt_primer_wray.pdf
```

### 3.4 理性预期 / 有效市场语料清单

| 文献 | 来源 | License |
|---|---|---|
| Fama《Efficient Capital Markets: A Review》(1970) | JStor / 学术 | 摘录 |
| Lucas《Expectations and the Neutrality of Money》(1972) | NBER | 公开 |
| Lucas《Econometric Policy Evaluation: A Critique》(1976) | 公开论文 | 公开 |
| Sargent《Rational Expectations and Inflation》(1986) | 二手 | 摘录 |
| Shiller《Irrational Exuberance》(2000)（反例视角，必须包含）| Princeton 出版 | 摘录 |
| **历史案例**：1971 弃锚的市场反应速度 / 2008 priced-in / 2022 制裁后黄金的非教科书反应 | 论文 + Shiller 数据 | 公开 |

```bash
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build/corpus/rational_expectations

# Lucas 1976 critique
wget https://www.nber.org/system/files/chapters/c11452/c11452.pdf -O lucas_critique_1976.pdf

# Fama 1970（建议手工下载 JStor 或者用学校账号）
# 略
```

### 3.5 跨学派语料（CONTRADICTS 边构建用）

```bash
mkdir -p ~/Desktop/Hindcast-鉴往/04-graphrag-build/corpus/cross_school
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build/corpus/cross_school

# 经济学派对照表（手工整理）
cat > schools_contradictions.md <<'EOF'
# 跨学派核心矛盾点

## 1971 弃锚的解读分歧
- 奥地利：信用崩塌起点，黄金应该大涨
- 货币主义：M2 控制问题，金价由货币增速决定
- 凯恩斯：浮动汇率是好事，财政更有空间
- 理性预期：市场会快速 priced-in，无超额收益

## QE 的合理性
- 奥地利：必将引发恶性通胀（实际未发生 → 学派受到质疑）
- 货币主义：M2 与通胀的关系断裂了（"流通速度"被忽视）
- 凯恩斯：拯救了世界（流动性陷阱理论被验证）
- MMT：完全合理，主权货币国无约束

## 2022 武器化金融
- 奥地利：法币体系终结的开始
- 货币主义：分析 M2 受损但无定论
- 凯恩斯：地缘事件而非货币事件
- 理性预期：黄金涨幅超出利率平价预测 → 模型失效

## CONTRADICTS 显式表
| 概念 A (派别) | 概念 B (派别) | 矛盾点 |
|---|---|---|
| ABCT (奥地利) | Keynesian Multiplier (凯恩斯) | 信用扩张是 boom 还是必要刺激 |
| Sound Money (奥地利) | MMT (后凯恩斯) | 主权货币国是否有真实约束 |
| 货币中性 (货币主义) | 财政乘数 (凯恩斯) | 货币 vs 财政哪个决定产出 |
| EMH (理性预期) | Animal Spirits (凯恩斯) | 市场是否理性 |
| 卢卡斯批判 (理性预期) | Phillips Curve (旧凯恩斯) | 政策能否系统性影响 |
EOF
```

---

## 4. 语料预处理（Step 2，约 0.3 天）

### 4.1 PDF → Markdown / Text

```bash
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build
pip install pymupdf4llm

# 批量转换
python3 <<'EOF'
import pymupdf4llm
from pathlib import Path

corpus = Path("corpus")
for school_dir in corpus.iterdir():
    if not school_dir.is_dir():
        continue
    for pdf in school_dir.glob("*.pdf"):
        md_path = pdf.with_suffix(".md")
        if md_path.exists():
            print(f"skip {pdf.name}")
            continue
        try:
            md = pymupdf4llm.to_markdown(str(pdf))
            md_path.write_text(md)
            print(f"converted {pdf.name} → {md_path.name}")
        except Exception as e:
            print(f"FAIL {pdf.name}: {e}")
EOF
```

### 4.2 添加元数据 frontmatter

每个 markdown 文件前面要加上元数据，让 GraphRAG 知道它属于哪派、是哪本书：

```python
# add_frontmatter.py
import yaml
from pathlib import Path

metadata_map = {
    "austrian/human_action_mises.md": {
        "school": "austrian",
        "author": "Ludwig von Mises",
        "title": "Human Action",
        "year": 1949,
        "doc_id": "mises_human_action_1949",
    },
    "austrian/principles_menger.md": {
        "school": "austrian",
        "author": "Carl Menger",
        "title": "Principles of Economics",
        "year": 1871,
        "doc_id": "menger_principles_1871",
    },
    # ... 填完所有
}

for rel_path, meta in metadata_map.items():
    f = Path("corpus") / rel_path
    if not f.exists():
        print(f"missing: {f}")
        continue
    content = f.read_text()
    if content.startswith("---\n"):
        continue  # 已有 frontmatter
    fm = "---\n" + yaml.dump(meta) + "---\n\n"
    f.write_text(fm + content)
    print(f"added frontmatter: {rel_path}")
```

### 4.3 Chunking 策略

- Chunk size: **600 tokens**（大于默认 300，因为经济学命题往往需要更长上下文）
- Overlap: **80 tokens**
- 边界：尊重段落边界 + 章节标题

GraphRAG 配置文件会指定，无需手动 chunk。

---

## 5. GraphRAG 索引构建（Step 3，约 1 天，最耗钱）

> ⚠️ **成本警告**：每学派 4-6 本书 × 600 tokens / chunk，全索引 LLM 调用约 $50-150 / 学派。**4 学派合计预算 ~$300-500**。如果预算紧，先只跑 2 个学派（奥地利 + 凯恩斯）验证流程，跑通后再扩。

### 5.1 初始化 GraphRAG 工作区（按学派分开）

```bash
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build

for school in austrian monetarist keynesian rational_expectations; do
  mkdir -p index/$school
  python3 -m graphrag init --root index/$school
done
```

每个 `index/$school/` 下会生成 `settings.yaml` 和 `prompts/` 子目录。

### 5.2 配置 settings.yaml（每学派同样修改）

编辑 `index/austrian/settings.yaml`（其他学派同理）：

```yaml
encoding_model: cl100k_base
skip_workflows: []

llm:
  api_key: ${OPENAI_API_KEY}
  type: openai_chat
  model: gpt-4o-mini             # 抽取用便宜模型
  max_tokens: 4000
  request_timeout: 180
  api_base: https://api.openai.com/v1
  concurrent_requests: 5

embeddings:
  llm:
    api_key: ${OPENAI_API_KEY}
    type: openai_embedding
    model: text-embedding-3-large
    batch_size: 16

chunks:
  size: 600
  overlap: 80
  group_by_columns: [id]

input:
  type: file
  file_type: text
  base_dir: ../../corpus/austrian        # 指向该学派语料
  file_encoding: utf-8
  file_pattern: ".*\\.md$"

storage:
  type: file
  base_dir: output/${timestamp}/artifacts

cache:
  type: file
  base_dir: cache

reporting:
  type: file
  base_dir: output/${timestamp}/reports

# 关键：实体类型自定义
entity_extraction:
  entity_types:
    - concept       # 经济学命题
    - person        # 学者
    - document      # 文献
    - history_case  # 历史案例
    - data_signal   # 数据信号
```

### 5.3 自定义抽取 prompt（关键自研工作）

编辑 `index/austrian/prompts/entity_extraction.txt`，加上 system 引导：

```
你正在从奥地利经济学派的文献中抽取实体和关系。

实体类型：
- concept: 奥地利学派的核心命题（如 ABCT, Sound Money, Time Preference）
- person: 奥地利学派的代表学者（Menger / Mises / Hayek / Rothbard / Hülsmann）
- document: 引用的文献（书 / 论文）
- history_case: 文中提到的历史事件（1971 / 1973 / 2008 / 2022 等）
- data_signal: 文中提到的可量化经济数据（M2, CBI, 财政赤字, 黄金购买量等）

关系类型（必须显式标注）：
- PROPOSES: person → concept
- CITED_BY: document → concept
- PREDICTS: concept → "data_signal direction"（如 "ABCT → CBI下降会推升黄金"）
- EXPLAINS: concept → history_case
- CONTRADICTS: concept_a → concept_b（特别要捕捉对凯恩斯主义/货币主义/MMT 的反驳）

注意：奥地利学派的命题往往是"反驳式"——对中央银行干预 / 凯恩斯财政 / MMT 主权货币论的反对。请显式标注 CONTRADICTS 关系，这是核心要素。

输出 JSON 格式：
{
  "entities": [
    {"name": "ABCT", "type": "concept", "description": "..."},
    ...
  ],
  "relations": [
    {"source": "Mises", "target": "ABCT", "type": "PROPOSES", "context": "..."},
    ...
  ]
}
```

### 5.4 启动索引构建

```bash
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build

# 按学派单独跑（每个 30-60 分钟，预算可控）
for school in austrian monetarist keynesian rational_expectations; do
  echo "===== Building index for $school ====="
  python3 -m graphrag index --root index/$school 2>&1 | tee logs/build_$school.log
done
```

> 💡 **可以中途中断**：每个学派独立，断了重跑下一个即可。

### 5.5 验收 Step 3

每学派构建完成后跑：
```bash
python3 -m graphrag query \
  --root index/austrian \
  --method local \
  --query "What does Austrian school say about 2008 QE?"
```

应该返回引用 Mises Institute 2008 评论 + ABCT 命题 + 关键预测的混合回答。

**Gate**：每学派至少能正确回答 5 个测试问题（见 Step 7）。

---

## 6. 跨学派关系图（Step 4，约 0.3 天）

### 6.1 构建 CONTRADICTS 边

```python
# build_cross_school_edges.py
"""
读 cross_school/schools_contradictions.md 里的 CONTRADICTS 显式表
+ 用 Claude Sonnet 在每对学派概念间补充隐含矛盾点
"""

import json
from anthropic import Anthropic
from pathlib import Path

client = Anthropic()

# 先从 schools_contradictions.md 加载显式矛盾
explicit_edges = [...]

# 用 LLM 补充隐含矛盾
def find_implicit_contradictions(concept_a_school, concept_b_school):
    msg = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        messages=[{
            "role": "user",
            "content": f"""列出 {concept_a_school} 学派核心命题与 {concept_b_school} 学派核心命题的所有矛盾对。
            JSON 格式：[{{"a": "...", "b": "...", "issue": "..."}}, ...]"""
        }]
    )
    return json.loads(msg.content[0].text)

# 6 对学派组合
schools = ["austrian", "monetarist", "keynesian", "rational_expectations"]
all_edges = []
for i, a in enumerate(schools):
    for b in schools[i+1:]:
        edges = find_implicit_contradictions(a, b)
        all_edges.extend(edges)

Path("index/cross_school_edges.json").write_text(json.dumps(all_edges, ensure_ascii=False, indent=2))
print(f"saved {len(all_edges)} cross-school contradictions")
```

### 6.2 把 CONTRADICTS 注入每学派的图

写一段脚本，把 `cross_school_edges.json` 里的边追加到每个学派 GraphRAG 的图存储（具体看 GraphRAG 用的是 LanceDB / Parquet / 别的格式）：

```bash
# 简化方案：维护一个独立的 cross_school_kg.json，query 时合并查询
# 详细实现根据 GraphRAG 版本而定
```

---

## 7. 测试查询集（Step 5 验收用，约 0.2 天）

为每学派准备 10 个测试问题，目标是 ≥ 80% 答案合理：

### 7.1 奥地利学派测试题

1. "What's the Austrian view on 2008 QE? Cite specific Mises Institute commentary."
2. "How would Mises explain 1971 Nixon Shock?"
3. "What does Hayek say about central bank independence?"
4. "Austrian critique of MMT?"
5. "Which data signal does Austrian school view as gold-bullish? Cite reasoning."
6. "Rothbard's view on 100% reserve banking?"
7. "Austrian time preference theory and gold prices?"
8. "Hülsmann's argument about the ethics of fiat money?"
9. "Austrian vs Keynesian on 1929 Great Depression?"
10. "Austrian prediction on 2022 SWIFT weaponization?"

### 7.2 货币主义测试题

1. "Friedman's quantity theory in M=PQ form, applied to 2020 QE?"
2. "Volcker disinflation through Friedman's lens?"
3. "Why did Friedman think 1971 Nixon Shock was inevitable?"
4. "Monetarist critique of Keynesian fiscal multipliers?"
5. "M2 velocity collapse since 2008 — monetarist explanation?"
6. (剩下 5 个略，按相同思路出)

### 7.3 凯恩斯主义测试题

1. "Keynes on liquidity trap?"
2. "Minsky moment example from 2008?"
3. "MMT view on US public debt at 124% GDP?"
4. (剩下略)

### 7.4 理性预期测试题

1. "Lucas critique applied to QE forward guidance?"
2. "EMH explanation of gold price reaction to 2022 sanctions?"
3. "Why does Shiller disagree with strong EMH? Cite Irrational Exuberance."
4. (剩下略)

### 7.5 跨学派辩论测试

```bash
# 模拟 4 学派同时回答同一个问题
python3 query_all_schools.py "What happens to gold if Fed CBI drops to 5/10?"
```

**Gate**：4 个回答应该**显著不同**——奥地利大幅看多、货币主义中性、凯恩斯关注财政侧、理性预期看 priced-in 比例。如果 4 个回答都一样 → prompt 没做好 → 回 Step 5.3 重调。

---

## 8. Query API 集成接口（Step 6，约 0.2 天）

为 Hindcast 主项目 Agent 调用提供统一接口：

### 8.1 FastAPI Wrapper

```python
# query_api/server.py
from fastapi import FastAPI
from pydantic import BaseModel
import subprocess
import json

app = FastAPI()

class QueryRequest(BaseModel):
    school: str  # austrian / monetarist / keynesian / rational_expectations
    query: str
    method: str = "local"  # local / global

@app.post("/query")
def query_school(req: QueryRequest):
    cmd = [
        "python3", "-m", "graphrag", "query",
        "--root", f"index/{req.school}",
        "--method", req.method,
        "--query", req.query,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return {"answer": result.stdout, "school": req.school}

@app.post("/query_all")
def query_all_schools(query: str):
    """4 学派同时查，并行返回"""
    schools = ["austrian", "monetarist", "keynesian", "rational_expectations"]
    results = {}
    for s in schools:
        cmd = [
            "python3", "-m", "graphrag", "query",
            "--root", f"index/{s}",
            "--method", "local",
            "--query", query,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        results[s] = result.stdout
    return results
```

启动：
```bash
cd ~/Desktop/Hindcast-鉴往/04-graphrag-build/query_api
uvicorn server:app --host 0.0.0.0 --port 8001
```

测试：
```bash
curl -X POST http://localhost:8001/query \
  -H "Content-Type: application/json" \
  -d '{"school": "austrian", "query": "What did Mises say about 1971?"}'
```

### 8.2 给 Hindcast Agent 的 Python SDK 调用示例

```python
# 在 Hindcast 项目里
import requests

def get_school_view(school: str, query: str) -> str:
    r = requests.post(
        "http://localhost:8001/query",
        json={"school": school, "query": query}
    )
    return r.json()["answer"]

# Hindcast Agent 里用
austrian_view = get_school_view(
    school="austrian",
    query=f"Given current Fed CBI=6.5, USD reserve share=58%, what's your view on gold T+5?"
)
# austrian_view 包含命题引用 + 文献 cite + 历史先例
```

---

## 9. 整体执行清单（Checklist）

复制到你的执行追踪表：

```
[ ] Step 0: Python 3.11+ venv 建好，graphrag 0.5.0 已装
[ ] Step 0: Anthropic + OpenAI API key 配好

[ ] Step 1.1: 奥地利学派 4-6 本核心文献 PDF 下载完
[ ] Step 1.2: 货币主义 4-5 本下载完
[ ] Step 1.3: 凯恩斯主义 4-5 本下载完（含 General Theory + MMT）
[ ] Step 1.4: 理性预期 4-5 本下载完（含 Shiller 反例）
[ ] Step 1.5: 跨学派矛盾表 schools_contradictions.md 写完

[ ] Step 2.1: 所有 PDF → markdown
[ ] Step 2.2: 全部加 frontmatter 元数据

[ ] Step 3.1: 4 学派 graphrag init 完
[ ] Step 3.2: 每学派 settings.yaml 配好（含实体类型自定义）
[ ] Step 3.3: 每学派 entity_extraction.txt prompt 注入学派引导
[ ] Step 3.4: 奥地利学派索引构建完
[ ] Step 3.5: 货币主义索引构建完
[ ] Step 3.6: 凯恩斯主义索引构建完
[ ] Step 3.7: 理性预期索引构建完

[ ] Step 4: 跨学派 CONTRADICTS 边构建完，cross_school_edges.json 落地

[ ] Step 5.1: 每学派至少 10 个测试题答对 ≥ 8 个
[ ] Step 5.2: 跨学派辩论测试通过（4 答案显著不同）

[ ] Step 6.1: FastAPI server 起来
[ ] Step 6.2: curl 测试通过
[ ] Step 6.3: SDK 调用示例文档化

[ ] 最终：把 query API 的调用方式回填到 01-PRODUCT-DESIGN-v0.4.md 的"4 Agent 设计"章节
```

---

## 10. 预算与时间估算

| 项 | 时间 | 成本 |
|---|---|---|
| 语料收集 + 预处理 | 0.5 天 | $0（仅手工）|
| GraphRAG 索引构建（4 学派）| 1 天 | $300-500（OpenAI API）|
| 跨学派关系图 + 测试 | 0.5 天 | $30（Sonnet API）|
| Query API + 集成 | 0.5 天 | $0 |
| **合计** | **2.5 天** | **~$350-550** |

**降本方案（如果预算紧）**：
- 用 nano-graphrag 替代 Microsoft GraphRAG：成本降 70%（chunking 更激进，关系抽取更轻）
- 4 学派分两批做，先做奥地利 + 凯恩斯（最对立），跑通后再补另外两个
- Embedding 用 BGE-M3 本地跑（免费），仅 LLM 抽取走 API

---

## 11. 常见问题 / 踩坑

| 问题 | 解决 |
|---|---|
| **奥地利学派 PDF 都是 OCR 质量差的** | 用 `nougat` (Meta) 或 mathpix 提高 PDF→MD 质量，再喂 GraphRAG |
| **Entity extraction 过分一般化（抽出来都是 "money", "inflation"）** | 加强 prompt 引导（Step 5.3），明确"只抽具体的学派命题"，并提供 few-shot examples |
| **CONTRADICTS 边数量过少** | 手工把跨学派矛盾点写到 cross_school 语料里再次跑抽取 |
| **Query 响应慢（每次 30+ 秒）** | 缓存 query 结果到 SQLite；预热 5 个常用 query |
| **OpenAI cost 飙升超预算** | 中断当前学派，用 nano-graphrag 重做该学派 |
| **跨学派回答太相似** | 检查 system prompt 中是否有学派身份强引导（必须有：'You ONLY speak in Austrian school terms, never cite Keynes positively'）|

---

## 12. 完成后回到 Hindcast 主项目

GraphRAG 跑完，回到 Claude session，把下面这段贴回去触发集成更新：

```
GraphRAG 4 学派构建完成，Query API 起在 http://localhost:8001/query。
每学派有 N 个 concepts / M 个 person / K 个 history_case。
跨学派 CONTRADICTS 边共 X 条。
请把 query API 调用接入 Hindcast 主项目的 4 学派 Agent prompt 模板里。
```

我会接着把 GraphRAG 集成段落写进 01-PRODUCT-DESIGN-v0.4.md 的 §4 章节，并标注每个学派 Agent 在跑常态/冲击模式时怎么调 GraphRAG。
