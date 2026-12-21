#!/usr/bin/env python3
"""lme_to_memory — haystack 会话 → core 记忆库转换（每题独立库，不混库）。

每题: eval/work/<question_id>/memory/*.md（learnings 格式条目，正文=对话原文）
      eval/work/<question_id>/evidence.json（gold evidence 会话序号清单）
不加 Tags/人工元数据——避免给检索器作弊优势（eval/README.md §3）。
纯标准库；抽题固定种子可复现。

用法: python eval/scripts/lme_to_memory.py [--sample 50] [--seed 42]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from core import store  # noqa: E402  仅复用字段解析约定，转换本身自写

EVAL = Path(__file__).resolve().parent.parent
DEFAULT_FILE = EVAL / "data" / "longmemeval_s_cleaned.json"
WORK = EVAL / "work"


def _pick(d: dict, keys):
    for k in keys:
        if k in d:
            return d[k]
    return None


def session_text(sess) -> str:
    """会话 → 正文：轮次列表（dict role/content）拼行；字符串原样。"""
    if isinstance(sess, str):
        return sess
    if isinstance(sess, list):
        turns = []
        for t in sess:
            if isinstance(t, dict):
                role = t.get("role") or t.get("speaker") or "turn"
                content = t.get("content") or t.get("text") or ""
                turns.append(f"{role}: {content}")
            else:
                turns.append(str(t))
        return "\n\n".join(turns)
    return str(sess)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", type=Path, default=DEFAULT_FILE)
    ap.add_argument("--sample", type=int, default=50)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    if not args.file.exists():
        print(f"[X] 数据文件不存在: {args.file}（获取方式见 eval/README.md §5）")
        return 1
    data = json.loads(args.file.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        for v in data.values():
            if isinstance(v, list):
                data = v
                break

    random.Random(args.seed).shuffle(data)
    picked = data[: args.sample]
    print(f"[1] 抽样 {len(picked)}/{len(data)} 题（seed={args.seed}）")

    n_ok = 0
    for q in picked:
        qid = str(_pick(q, ("question_id", "id", "question")) or "")[:60].replace(" ", "_")
        if not qid:
            print("[X] 题目缺 ID 字段——先跑 inspect_lme.py")
            return 1
        hay = _pick(q, ("haystack_sessions", "haystack", "sessions")) or []
        sess_ids = _pick(q, ("haystack_session_ids", "session_ids")) or []
        ev = _pick(q, ("answer_session_ids", "evidence", "evidence_sessions")) or []
        abstention = qid.endswith("_abs")
        qdir = WORK / qid
        (qdir / "memory").mkdir(parents=True, exist_ok=True)
        # 官方 schema：evidence=answer_session_ids（会话 ID），与 haystack_session_ids 逐位对齐
        evidence_ids = {f"SES-{i + 1:03d}" for i, sid in enumerate(sess_ids) if sid in set(ev)}
        if not evidence_ids and not abstention:
            print(f"[X] {qid}: 非 abstention 题但 evidence 解析为空"
                  f"（ev={str(ev)[:80]} ids={str(sess_ids)[:60]}）——先跑 inspect_lme.py 核对 schema")
            return 1
        for i, sess in enumerate(hay, 1):
            eid = f"SES-{i:03d}"
            text = session_text(sess)
            if not text.strip():
                continue
            md = (f"## [{eid}] 会话 {i}\n\n**Logged**: 1970-01-01\n**Priority**: low\n"
                  f"**Status**: resolved\n\n{text}\n")
            (qdir / "memory" / f"{eid}.md").write_text(md, encoding="utf-8", newline="\n")
        (qdir / "evidence.json").write_text(
            json.dumps({"question": _pick(q, ("question", "question_text", "query")),
                        "answer": _pick(q, ("answer", "gold_answer")),
                        "type": _pick(q, ("question_type", "question_types", "type")),
                        "abstention": abstention,
                        "evidence_ids": sorted(evidence_ids)},
                       ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        n_ok += 1
    print(f"[2] 转换完成: {n_ok} 题 → eval/work/<question_id>/{{memory/*.md, evidence.json}}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
