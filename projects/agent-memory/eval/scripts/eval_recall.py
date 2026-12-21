#!/usr/bin/env python3
"""eval_recall — 检索召回评估（M4a 第一阶段口径，零 LLM）。

对每题: question 当 query → core.retrieval.search 在该题记忆库 → evidence 命中。
指标: recall@5 / recall@10 / MRR，按 question_type 分组。输出 Markdown 实测表。
诚实声明见 eval/README.md §1（检索层口径，与端到端答案准确率不可直接对比）。

用法: python eval/scripts/eval_recall.py
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from core import retrieval  # noqa: E402

EVAL = Path(__file__).resolve().parent.parent
WORK = EVAL / "work"
RESULTS = EVAL / "results"


def mrr(hit_ranks: list[int]) -> float:
    return sum(1.0 / r for r in hit_ranks) / len(hit_ranks) if hit_ranks else 0.0


def main() -> int:
    qdirs = sorted(d for d in WORK.iterdir() if (d / "evidence.json").is_file()) if WORK.exists() else []
    if not qdirs:
        print("[X] eval/work/ 无已转换题目——先跑 lme_to_memory.py")
        return 1

    rows, by_type = [], defaultdict(lambda: {"r5": [], "r10": [], "ranks": []})
    n_abs_skipped = 0
    for qdir in qdirs:
        meta = json.loads((qdir / "evidence.json").read_text(encoding="utf-8"))
        question, ev = meta["question"], set(meta["evidence_ids"])
        if not question:
            continue
        if meta.get("abstention") or not ev:
            n_abs_skipped += 1  # abstention/无 evidence：检索口径不适用（答案是"不知道"），排除并单列
            continue
        hits = retrieval.search([question], [qdir / "memory"], top=10)
        found = []
        for i, h in enumerate(hits, 1):
            if h["file"].stem in ev:  # 文件名即条目 ID（SES-NNN）
                found.append(i)
        r5 = 1.0 if any(r <= 5 for r in found) else 0.0
        r10 = 1.0 if found else 0.0
        first = min(found) if found else 0
        t = str(meta.get("type") or "unknown")
        rows.append((qdir.name[:40], t, r5, r10, first))
        by_type[t]["r5"].append(r5)
        by_type[t]["r10"].append(r10)
        if first:
            by_type[t]["ranks"].append(first)

    RESULTS.mkdir(exist_ok=True)
    n = len(rows)
    if n == 0:
        print(f"[X] 可评估题数为 0（abstention/无 evidence 排除 {n_abs_skipped} 题后无剩余）")
        return 1
    lines = [
        "# LongMemEval-S · 检索召回实测（BM25-lite）",
        "",
        f"- 题数: {n}（转换 {len(qdirs)} 题、排除 {n_abs_skipped} 道 abstention/无 evidence；"
        "口径见 eval/README.md §1——**会话级 recall，官方定义的评估维度"
        "（answer_session_ids）；非端到端答案准确率，与 Mem0 49.0% 等公开数字不可直接对比**）",
        f"- **recall@5 = {sum(r[2] for r in rows) / n:.3f}** · "
        f"**recall@10 = {sum(r[3] for r in rows) / n:.3f}** · "
        f"**MRR = {mrr([r[4] for r in rows if r[4]]):.3f}**",
        "",
        "| question_type | n | recall@5 | recall@10 | MRR |",
        "|---|---|---|---|---|",
    ]
    for t, v in sorted(by_type.items()):
        nt = len(v["r5"])
        lines.append(f"| {t} | {nt} | {sum(v['r5']) / nt:.3f} | {sum(v['r10']) / nt:.3f} | "
                     f"{mrr(v['ranks']):.3f} |")
    lines += ["", "| 题目 | type | r@5 | r@10 | 首命中位 |", "|---|---|---|---|---|"]
    for name, t, r5, r10, first in rows:
        lines.append(f"| {name} | {t} | {r5:.0f} | {r10:.0f} | {first or '-'} |")
    out = RESULTS / "recall_report.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"[OK] 实测表 → {out}")
    print(f"     recall@5={sum(r[2] for r in rows) / n:.3f} "
          f"recall@10={sum(r[3] for r in rows) / n:.3f} n={n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
