"""core.retrieval — 记忆排序检索（BM25 + CJK 二元组 + Tags 加权）。

从 super-memory scripts/search.py 演进：多查询合并、多库检索、Tags 字段加权。
M-HARDEN 后：IDF 由常数升级为语料统计（两阶段：先扫描建 df 再打分，内存驻留零服务）；
同分时新文件优先（mtime 决胜）；diagnose() 提供空结果诊断（借鉴 Cognee）。
纯标准库；与 scripts/search.py 同算法（M1 期间两处并存，安装位暂独立）。

用法:
  from core import retrieval
  hits = retrieval.search(["git 提交 门禁"], roots=[Path(".ai"), Path.home()/".qoder/memory"], top=10)
自测: `python -m core.retrieval`
"""
from __future__ import annotations

import math
import re
from pathlib import Path

NOISE = ("/node_modules/", "/.git/", "/dist/", "/build/", "/.mimosa/",
         "/.venv/", "/venv/", "/opensource-reference/", "/.trae/", "/htmlcov/")
CJK = re.compile(r"[\u4e00-\u9fff]")
K1, B, AVG_LEN = 1.5, 0.75, 200.0   # BM25 经典参数（与 Cognee 手写实现同值，业界互证）

# 换词三连的同义词表（检索纪律的机器可读版；可按需追加）
SYNONYMS = {
    "错误": ["踩坑", "failure"], "踩坑": ["错误", "pitfall"],
    "交接": ["进度", "handoff"], "进度": ["交接", "progress"],
    "决策": ["拍板", "decision"], "门禁": ["拦截", "gate"],
    "提交": ["commit"], "部署": ["deploy"],
}


def terms(text: str) -> list[str]:
    r"""中英混合切词：拉丁词按 \w 切，CJK 按单字+二元组。"""
    out = []
    for w in re.findall(r"[a-zA-Z0-9_]+", text.lower()):
        if len(w) > 1:
            out.append(w)
    for run in re.findall(r"[\u4e00-\u9fff]+", text):
        out.extend(run[i:i + 2] for i in range(len(run) - 1))
        if len(run) == 1:
            out.append(run)
    return out


def expand(query: str) -> list[str]:
    """换词三连的机器版：原查询 + 同义词替换的变体查询。"""
    variants = [query]
    for word, subs in SYNONYMS.items():
        if word in query:
            for s in subs:
                variants.append(query.replace(word, s))
    return list(dict.fromkeys(variants))


def _scan_file(path: Path, q_terms: set) -> tuple[dict, int, list, float]:
    """单文件扫描：返回 (per_term 加权词频, 总词数, 命中行采样, mtime)。"""
    try:
        raw = path.read_text(encoding="utf-8", errors="ignore")
        mtime = path.stat().st_mtime
    except OSError:
        return {}, 0, [], 0.0
    tf, total, hits = {}, 0, []
    for i, line in enumerate(raw.splitlines(), 1):
        weight = 3.0 if line.lstrip().startswith("#") else 1.0
        if "**Tags**" in line or line.startswith("- Tags:"):
            weight = 4.0  # Tags 行加权：同义命中主通道
        lt = terms(line)
        total += len(lt)
        for t in q_terms:
            c = lt.count(t)
            if c:
                tf[t] = tf.get(t, 0) + c * weight
                if len(hits) < 3:
                    hits.append((i, line.strip()[:110]))
    return tf, total, hits, mtime


def _iter_md(root: Path, pattern: str = "*.md"):
    for p in root.rglob(pattern):
        s = p.as_posix()
        if any(n in "/" + s for n in NOISE):
            continue
        if p.is_file():
            yield p


def search(queries, roots, top: int = 10, pattern: str = "*.md") -> list[dict]:
    """多查询 × 多库合并检索（两阶段：扫描建 df → 统计 IDF 打分）。

    queries: 查询词列表（换词三连的各变体）；roots: 记忆位目录列表。
    返回 [{file, score, hits:[(line_no, text)]}]，分数降序、同分新文件优先（mtime 决胜）、跨库去重。
    """
    q_terms = []
    for q in queries:
        q_terms.extend(terms(q))
    if not q_terms:
        return []
    # 阶段一：全库扫描，收集加权词频与文档频率
    scanned = []          # (path, tf, total, hits, mtime)
    df = {}               # term -> 出现该词的文件数
    seen = set()
    for root in roots:
        root = Path(root)
        if not root.exists():
            continue
        for p in _iter_md(root, pattern):
            key = p.resolve().as_posix()
            if key in seen:
                continue
            seen.add(key)
            tf, total, hits, mtime = _scan_file(p, set(q_terms))
            if total:
                scanned.append((p, tf, total, hits, mtime))
                for t in tf:
                    df[t] = df.get(t, 0) + 1
    if not scanned:
        return []
    # 阶段二：统计 IDF 打分（BM25+ 平滑式）
    n = len(scanned)
    scored = []           # (score, mtime, path, hits)
    for p, tf, total, hits, mtime in scanned:
        score = 0.0
        for t in set(q_terms):
            f = tf.get(t, 0)
            if f:
                d = df.get(t, 0)
                idf = math.log(1 + (n - d + 0.5) / (d + 0.5))
                score += idf * f * (K1 + 1) / (f + K1 * (1 - B + B * total / max(AVG_LEN, 1)))
        if score > 0:
            scored.append((score, mtime, p, hits))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    return [{"file": p, "score": s, "hits": h} for s, _, p, h in scored[:top]]


def diagnose(queries, roots, pattern: str = "*.md") -> dict:
    """空结果诊断（借鉴 Cognee get_recall_state）：各库文件数 / 各查询词命中文件数 / 下一步建议。

    search() 空手而归时调用——返回结构化 dict，调用方（MCP/agent）据此自纠查询。
    """
    q_terms = set()
    for q in queries:
        q_terms.update(terms(q))
    per_root, term_hits = {}, {}
    n_files = 0
    for root in roots:
        root = Path(root)
        files = list(_iter_md(root, pattern)) if root.exists() else []
        per_root[str(root)] = len(files)
        n_files += len(files)
        for p in files:
            try:
                doc_terms = set(terms(p.read_text(encoding="utf-8", errors="ignore")))
            except OSError:
                continue
            for t in q_terms:
                if t in doc_terms:
                    term_hits[t] = term_hits.get(t, 0) + 1
    hits = {t: term_hits.get(t, 0) for t in q_terms}
    suggestions = []
    if n_files == 0:
        suggestions.append("所有记忆位为空或不存在——先 capture 写入或检查寻址（A04）")
    elif all(c == 0 for c in hits.values()):
        suggestions.append("全部查询词零命中——词太窄：试上位词/换词三连（expand）/Tags 路径")
    else:
        hit = [t for t, c in hits.items() if c > 0]
        suggestions.append(f"部分词命中（{', '.join(hit[:3])}）——用命中词单独重搜，或加 Tags 约束")
    return {"roots": per_root, "term_hits": hits, "suggestions": suggestions}


def selftest():
    import tempfile
    ok = True
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        (base / "libA").mkdir()
        (base / "libB").mkdir()
        (base / "libA" / "near.md").write_text(
            "# 门禁串联\n\n验证与提交串联必须 && 短路。\n", encoding="utf-8")
        (base / "libB" / "exact.md").write_text(
            "# 钩子拦截\n\n安全钩子（门禁）会拦截 git 提交：正解是终端直提。\n**Tags**：门禁 拦截 git\n",
            encoding="utf-8")
        # 先定库：两库都搜，真目标在 libB
        hits = search(["git 提交 门禁 拦截"], [base / "libA", base / "libB"], top=5)
        files = [h["file"].name for h in hits]
        ok &= "exact.md" in files and files.index("exact.md") < len(files) - 1
        exact = next(h for h in hits if h["file"].name == "exact.md")
        near = next((h for h in hits if h["file"].name == "near.md"), None)
        ok &= near is not None and exact["score"] > near["score"]  # 精确 > 近似
        # 换词扩展
        ok &= len(expand("git 提交 拦截")) >= 2
    print("retrieval selftest:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    import sys
    sys.exit(selftest())
