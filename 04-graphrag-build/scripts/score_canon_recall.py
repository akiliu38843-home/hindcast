"""政治派 canon_recall 打分（per-anchor + per-work，按主项目 2026-05-21 要求）。

零-LLM 启发式：
- 对每条 canon_anchor: query :8001 GraphRAG (school=institutional_pe, query=concept)
- 解析返回 entities → 用 chunk_ids 反查 doc_id → 映射作者
- score = work命中(0.4) + concept token Jaccard 加权(到 0.6)，cap 1.0
- per-anchor canon_recall = 该 anchor 各 canon_anchor 分均值
- per-work 汇总 = 横跨 8 anchor 引用该作者的 canon_anchor 分均值 + 索引状态

eval set 评分维度此轮**仅 canon_recall** (主项目要的那项)；event/structural/
fabrication/vintage_compliance 须 retrieve_political_events/canon 接口才能跑，
本轮不做（接口工程并行待启）。
"""
from __future__ import annotations

import json
import re
from collections import defaultdict

import requests

EVAL = json.load(open("/Users/a26976/Desktop/Hindcast-鉴往/hindcast/eval/political_brief_eval_set.json"))
NOPROXY = {"http": None, "https": None}
URL = "http://127.0.0.1:8001/query"

# doc_id → 作者
DOC_AUTHOR = {
    "AR-2_nber_w7771_colonial_origins": "Acemoglu/Robinson",
    "Os-1_nobel_lecture_2009": "Ostrom",
    "N-1_nobel_lecture_1993": "North",
    "N-2_jep_north_1991_landing": "North",
    "O-1_jep_olson_1996_landing": "Olson",
    "Dx-0_ideas_repec_author_page": "Dixit",
}
# canon_anchor.work 文本 → 作者
WORK_KEYS = [
    ("acemoglu", "Acemoglu/Robinson"),
    ("robinson", "Acemoglu/Robinson"),
    ("ostrom", "Ostrom"),
    ("north", "North"),
    ("olson", "Olson"),
    ("dixit", "Dixit"),
]
INDEX_STATUS = {
    "Acemoglu/Robinson": "indexed (NBER w7771, 30/83 ≈36% 全文)",
    "Ostrom": "indexed (Nobel 2009, 30/64 ≈47% 全文)",
    "North": "indexed (Nobel 1993 全 1 chunk + JEP 1991 abstract)",
    "Olson": "⚠ thin (JEP 1996 abstract only)",
    "Dixit": "⚠ empty (RePEc 索引页, 非论文本体)",
}


def work_to_author(work: str) -> str | None:
    w = work.lower()
    for k, a in WORK_KEYS:
        if k in w:
            return a
    return None


_TOK = re.compile(r"[一-鿿]+|[A-Za-z]{3,}")


def tokens(s: str) -> set[str]:
    return {t.lower() for t in _TOK.findall(s or "")}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def query_index(q: str) -> list[dict]:
    try:
        r = requests.post(URL, json={"school": "institutional_pe", "query": q,
                                     "top_k": 10, "synthesize": False},
                          timeout=20, proxies=NOPROXY)
        return r.json().get("entities", []) if r.status_code == 200 else []
    except Exception:
        return []


def score_canon_anchor(ca: dict) -> dict:
    target = work_to_author(ca["work"])
    # v1.1: 优先 concept_en（英文），fallback concept（中文）—— 索引为英文语料
    concept = ca.get("concept_en") or ca.get("concept", "")
    ents = query_index(concept or ca["work"])
    # 返回实体每个 chunk_id 反查 doc → author，去重
    hit_authors = set()
    for e in ents:
        for cid in e.get("chunk_ids", []):
            doc = cid.split("::")[0]
            au = DOC_AUTHOR.get(doc)
            if au:
                hit_authors.add(au)
    # 评分
    work_hit = (target in hit_authors) if target else False
    concept_tokens = tokens(concept)
    entity_text = " ".join((e.get("name") or "") + " " + (e.get("description") or "") for e in ents)
    j = jaccard(concept_tokens, tokens(entity_text))
    score = (0.4 if work_hit else 0.0) + min(0.6, j * 0.6 * 2)  # j∈[0,0.5] → 0-0.6 加权
    score = round(min(1.0, score), 2)
    return {"work": ca["work"], "target_author": target, "work_hit": work_hit,
            "jaccard_concept": round(j, 3), "score": score,
            "hit_authors_in_top10": sorted(hit_authors)}


# 跑全 8 anchor
out = {"per_anchor": [], "per_work_aggregate": {}}
per_work: dict[str, list[float]] = defaultdict(list)
for anchor in EVAL["anchors"]:
    rows = []
    for ca in anchor.get("canon_anchors", []):
        s = score_canon_anchor(ca)
        rows.append(s)
        if s["target_author"]:
            per_work[s["target_author"]].append(s["score"])
    anchor_score = round(sum(r["score"] for r in rows) / max(1, len(rows)), 2)
    out["per_anchor"].append({"as_of": anchor["as_of"], "label": anchor["label"],
                              "canon_recall": anchor_score, "breakdown": rows})

for author in ("Acemoglu/Robinson", "Ostrom", "North", "Olson", "Dixit"):
    vals = per_work.get(author, [])
    out["per_work_aggregate"][author] = {
        "n_canon_anchors_targeting": len(vals),
        "mean_score": round(sum(vals) / len(vals), 2) if vals else None,
        "index_status": INDEX_STATUS[author],
    }

# 打印
print("=" * 72)
print("canon_recall · per-anchor")
print("=" * 72)
for a in out["per_anchor"]:
    print(f"\n[{a['as_of']}] {a['label']}  → canon_recall={a['canon_recall']}")
    for b in a["breakdown"]:
        print(f"  · {b['work']:40s}  score={b['score']:.2f}  "
              f"work_hit={b['work_hit']!s:5}  j={b['jaccard_concept']:.2f}  "
              f"返回作者={b['hit_authors_in_top10']}")

print("\n" + "=" * 72)
print("canon_recall · per-work aggregate（横跨 8 anchor）")
print("=" * 72)
for author, agg in out["per_work_aggregate"].items():
    s = f"{agg['mean_score']:.2f}" if agg["mean_score"] is not None else "—"
    print(f"  {author:20s}  n={agg['n_canon_anchors_targeting']:2d}  mean={s}  "
          f"status: {agg['index_status']}")

json.dump(out, open("/tmp/hc_rerun/canon_recall_scores.json", "w"),
          ensure_ascii=False, indent=1)
print("\n落盘 /tmp/hc_rerun/canon_recall_scores.json")
