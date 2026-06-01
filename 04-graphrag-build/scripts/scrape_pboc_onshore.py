"""在岸 PBoC corpus 抓取脚本（必须在中国境内运行 —— pbc.gov.cn 境外不可达）。

自洽：只依赖 requests（标准 venv 已有）。不依赖任何 Claude session 上下文。

抓取目标：
  1. PBoC 货币政策执行报告（季度，PDF）—— pboc_school 子图的核心政策文献
  2. PBoC 公开市场业务交易公告（policy 信号，HTML→text）
  3. 国务院政策文件 / 常务会议（gov.cn，HTML→text）

输出落盘到：04-graphrag-build/corpus/pboc_school/
  - <doc_id>.pdf  或  <doc_id>.md
  - <doc_id>.metadata.json   ← sidecar，让 add_frontmatter.py 自动识别

回到境外后：
    ./venv/bin/python scripts/pdf_to_md.py
    ./venv/bin/python scripts/add_frontmatter.py
    ./venv/bin/python -m graphrag_local.build_index pboc_school --max-chunks-per-doc 30
就能把抓回来的 PBoC corpus 索引进第 5 子图。

用法：
    python scripts/scrape_pboc_onshore.py                # 抓全部，默认近 8 季 MPR
    python scripts/scrape_pboc_onshore.py --mpr-only      # 只抓货币政策执行报告
    python scripts/scrape_pboc_onshore.py --max-mpr 12    # 抓近 12 期 MPR
    python scripts/scrape_pboc_onshore.py --dry-run       # 只列将抓什么，不下载
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import requests

CORPUS = Path(__file__).resolve().parent.parent / "corpus" / "pboc_school"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
TIMEOUT = 40

# ── PBoC 站点已知栏目（在岸可达；境外 502）──────────────────────────
# 货币政策执行报告 列表页
PBOC_MPR_INDEX = "http://www.pbc.gov.cn/zhengcehuobisi/125207/125227/125957/index.html"
# 公开市场业务交易公告 列表页
PBOC_OMO_INDEX = "http://www.pbc.gov.cn/zhengcehuobisi/125207/125213/125431/index.html"
# 国务院政策最新（gov.cn）
GOV_POLICY_INDEX = "https://www.gov.cn/zhengce/zuixin/home.htm"

PBOC_BASE = "http://www.pbc.gov.cn"


def _get(url: str, binary: bool = False):
    try:
        r = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": UA})
        if r.status_code != 200:
            print(f"  ⚠ HTTP {r.status_code}: {url}", file=sys.stderr)
            return None
        return r.content if binary else r.text
    except Exception as e:
        print(f"  ⚠ {type(e).__name__}: {url} ({e})", file=sys.stderr)
        return None


def _slug(text: str, maxlen: int = 60) -> str:
    s = re.sub(r"[^\w一-鿿-]", "_", text.strip())
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:maxlen] or "doc"


def _write_sidecar(stem: str, title: str, year: int, source: str, lang: str = "zh") -> None:
    meta = {
        "school": "pboc_school",
        "doc_id": stem,
        "title": title,
        "author": "中国人民银行" if source.startswith("pboc") else "中华人民共和国国务院",
        "year": year,
        "source": source,
        "lang": lang,
    }
    (CORPUS / f"{stem}.metadata.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2)
    )


def _extract_links(html: str, base: str, pattern: str) -> list[tuple[str, str]]:
    """Return [(absolute_url, anchor_text)] for hrefs matching `pattern`."""
    out: list[tuple[str, str]] = []
    for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.DOTALL):
        href, text = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip()
        if re.search(pattern, href, re.IGNORECASE):
            out.append((urljoin(base, href), text))
    return out


def _year_from(text: str) -> int:
    m = re.search(r"(19|20)\d{2}", text)
    return int(m.group(0)) if m else 0


# ── 1. 货币政策执行报告 ────────────────────────────────────────────
def scrape_mpr(max_n: int, dry_run: bool) -> int:
    print(f"\n[1] 货币政策执行报告（最多 {max_n} 期）")
    idx = _get(PBOC_MPR_INDEX)
    if not idx:
        print("  ✗ 列表页拉取失败（境外不可达？确认在岸运行）")
        return 0
    # 详情页通常是 .../<id>/<id2>/<articleid>/index.html
    detail_links = _extract_links(idx, PBOC_MPR_INDEX, r"/\d+/\d+/(index|\d+)\.html")
    # 去重 + 取前 max_n
    seen: set[str] = set()
    picked: list[tuple[str, str]] = []
    for url, text in detail_links:
        if url in seen or "index.html" == url.rsplit("/", 1)[-1] and url == PBOC_MPR_INDEX:
            continue
        if any(k in text for k in ("报告", "执行", "货币政策")) or re.search(r"\d{4}", text):
            seen.add(url)
            picked.append((url, text))
        if len(picked) >= max_n:
            break

    if not picked:
        print("  ⚠ 未从列表页解析出详情链接（站点结构可能已变；把列表页 HTML 存下来人工看）")
        (CORPUS / "_debug_mpr_index.html").write_text(idx)
        print(f"  已存 _debug_mpr_index.html 供排查")
        return 0

    n = 0
    for url, text in picked:
        print(f"  · {text[:50]}  {url}")
        if dry_run:
            continue
        detail = _get(url)
        if not detail:
            continue
        # 详情页里找 .pdf
        pdfs = _extract_links(detail, url, r"\.pdf(\?|$)")
        if not pdfs:
            # 有些 MPR 是 HTML 正文，直接存文本
            body = re.sub(r"<script.*?</script>", " ", detail, flags=re.DOTALL)
            body = re.sub(r"<style.*?</style>", " ", body, flags=re.DOTALL)
            body = re.sub(r"<[^>]+>", " ", body)
            body = re.sub(r"\s+", " ", body).strip()
            if len(body) < 1500:
                continue
            yr = _year_from(text) or _year_from(body)
            stem = _slug(f"pboc_mpr_{yr}_{text}")
            (CORPUS / f"{stem}.md").write_text(body)
            _write_sidecar(stem, text or f"货币政策执行报告 {yr}", yr, "pboc_mpr_html")
            n += 1
            continue
        pdf_url, _ = pdfs[0]
        blob = _get(pdf_url, binary=True)
        if not blob or blob[:5] != b"%PDF-":
            continue
        yr = _year_from(text) or _year_from(pdf_url)
        stem = _slug(f"pboc_mpr_{yr}_{text}")
        (CORPUS / f"{stem}.pdf").write_bytes(blob)
        _write_sidecar(stem, text or f"货币政策执行报告 {yr}", yr, "pboc_mpr")
        print(f"    ✓ {stem}.pdf ({len(blob)} bytes)")
        n += 1
        time.sleep(1.0)
    return n


# ── 2. 公开市场业务交易公告 ────────────────────────────────────────
def scrape_omo(max_n: int, dry_run: bool) -> int:
    print(f"\n[2] 公开市场业务交易公告（最多 {max_n} 条）")
    idx = _get(PBOC_OMO_INDEX)
    if not idx:
        print("  ✗ 列表页拉取失败")
        return 0
    links = _extract_links(idx, PBOC_OMO_INDEX, r"/\d+/\d+/(index|\d+)\.html")[:max_n]
    n = 0
    for url, text in links:
        if dry_run:
            print(f"  · {text[:50]}")
            continue
        detail = _get(url)
        if not detail:
            continue
        body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", detail, flags=re.DOTALL)
        body = re.sub(r"<[^>]+>", " ", body)
        body = re.sub(r"\s+", " ", body).strip()
        if len(body) < 300:
            continue
        yr = _year_from(text) or _year_from(body) or 2024
        stem = _slug(f"pboc_omo_{yr}_{text}")
        (CORPUS / f"{stem}.md").write_text(body)
        _write_sidecar(stem, text or "公开市场业务交易公告", yr, "pboc_omo")
        n += 1
        time.sleep(0.5)
    return n


# ── 3. 国务院政策（gov.cn）──────────────────────────────────────────
def scrape_gov(max_n: int, dry_run: bool) -> int:
    print(f"\n[3] 国务院政策最新（最多 {max_n} 条）")
    idx = _get(GOV_POLICY_INDEX)
    if not idx:
        print("  ✗ gov.cn 列表页拉取失败")
        return 0
    links = _extract_links(idx, GOV_POLICY_INDEX, r"/zhengce/.*content_\d+\.htm")[:max_n]
    n = 0
    for url, text in links:
        if dry_run:
            print(f"  · {text[:50]}")
            continue
        detail = _get(url)
        if not detail:
            continue
        body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", detail, flags=re.DOTALL)
        body = re.sub(r"<[^>]+>", " ", body)
        body = re.sub(r"\s+", " ", body).strip()
        if len(body) < 500:
            continue
        yr = _year_from(text) or _year_from(body) or 2024
        stem = _slug(f"guowuyuan_{yr}_{text}")
        (CORPUS / f"{stem}.md").write_text(body)
        _write_sidecar(stem, text or "国务院政策", yr, "gov_cn", lang="zh")
        n += 1
        time.sleep(0.5)
    return n


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-mpr", type=int, default=8, help="抓近 N 期货币政策执行报告")
    ap.add_argument("--max-omo", type=int, default=20)
    ap.add_argument("--max-gov", type=int, default=20)
    ap.add_argument("--mpr-only", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    CORPUS.mkdir(parents=True, exist_ok=True)
    print("=" * 64)
    print("PBoC 在岸 corpus 抓取  (必须中国境内运行)")
    print(f"输出目录: {CORPUS}")
    print(f"模式: {'DRY-RUN' if args.dry_run else 'LIVE'}")
    print("=" * 64)

    # 连通性自检
    probe = _get("http://www.pbc.gov.cn/")
    if probe is None:
        print("\n✗✗✗ pbc.gov.cn 不可达。确认你在中国境内运行此脚本。✗✗✗")
        return 2
    print("✓ pbc.gov.cn 可达，开始抓取\n")

    total = 0
    total += scrape_mpr(args.max_mpr, args.dry_run)
    if not args.mpr_only:
        total += scrape_omo(args.max_omo, args.dry_run)
        total += scrape_gov(args.max_gov, args.dry_run)

    print("\n" + "=" * 64)
    print(f"完成。抓取 {total} 个文档 → {CORPUS}")
    print("=" * 64)
    print("""
回到境外机器后，在 04-graphrag-build/ 跑：
    ./venv/bin/python scripts/pdf_to_md.py
    ./venv/bin/python scripts/add_frontmatter.py
    ./venv/bin/python -m graphrag_local.target_tagger --school pboc_school
    ./venv/bin/python -m graphrag_local.build_index pboc_school --max-chunks-per-doc 30
然后重启 Query API 让 pboc_school 子图生效。
""")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
