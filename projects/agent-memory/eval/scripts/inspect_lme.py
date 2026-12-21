#!/usr/bin/env python3
"""inspect_lme — LongMemEval 数据体检（评估前的第一步，fail-closed）。

打印数据集的真实结构：题数/键名/值类型/会话数分布/question_type 分布。
键名以实际数据为准（官方 README 未逐字公开 JSON schema）——本脚本先看清楚再转换，
字段不符即停并给出样本键清单。纯标准库。

用法: python eval/scripts/inspect_lme.py [--file eval/data/longmemeval_s.json]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

DEFAULT_FILE = Path(__file__).resolve().parent.parent / "data" / "longmemeval_s.json"

# 官方 schema（repo README 2025-09 cleaned 版）：question_id/question_type/question/answer/
# question_date/haystack_session_ids/haystack_dates/haystack_sessions/answer_session_ids；
# 轮次含 has_answer:true（轮级评估用）；question_id 以 _abs 结尾=abstention 题
Q_KEYS = ("question", "question_text", "query")
A_KEYS = ("answer", "gold_answer")
HAY_KEYS = ("haystack_sessions", "haystack", "sessions")
ID_KEYS = ("haystack_session_ids", "session_ids")
EV_KEYS = ("answer_session_ids", "evidence", "evidence_sessions")
TYPE_KEYS = ("question_type", "question_types", "type")


def _pick(d: dict, keys) -> str | None:
    for k in keys:
        if k in d:
            return k
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", type=Path, default=DEFAULT_FILE)
    args = ap.parse_args()

    if not args.file.exists():
        print(f"[X] 数据文件不存在: {args.file}")
        print("    获取方式见 eval/README.md §5（HF xiaowu0162/longmemeval-cleaned，")
        print("    本机国际网络受限需代理或手动下载后放 eval/data/）")
        return 1

    data = json.loads(args.file.read_text(encoding="utf-8"))
    if isinstance(data, dict):  # 有的发行版包一层 {"data": [...]}
        for v in data.values():
            if isinstance(v, list):
                data = v
                break
    print(f"[1] 顶层类型: {type(data).__name__}  题数: {len(data)}")
    if not data or not isinstance(data[0], dict):
        print("[X] 首题非 dict——结构未知，打印首 300 字符人工判断：")
        print(repr(str(data[:1]))[:300])
        return 1

    q0 = data[0]
    print(f"[2] 首题键名: {sorted(q0.keys())}")
    qk, ak = _pick(q0, Q_KEYS), _pick(q0, A_KEYS)
    hk, ek = _pick(q0, HAY_KEYS), _pick(q0, EV_KEYS)
    idk, tk = _pick(q0, ID_KEYS), _pick(q0, TYPE_KEYS)
    abs_n = sum(1 for q in data if str(q.get("question_id", "")).endswith("_abs"))
    print(f"[3] 字段判定: question={qk} answer={ak} haystack={hk} "
          f"session_ids={idk} evidence={ek} type={tk}")
    print(f"    abstention 题（_abs 后缀）: {abs_n}/{len(data)}")
    missing = [n for n, v in (("question", qk), ("haystack", hk), ("evidence", ek)) if v is None]
    if missing:
        print(f"[X] 必备字段未识别: {missing}——请人工核对 [2] 的键名并更新三脚本的候选清单")
        return 1

    hay = q0[hk]
    print(f"[4] haystack 形态: {'list' if isinstance(hay, list) else type(hay).__name__}"
          f" 首题会话数 {len(hay) if isinstance(hay, list) else '-'}")
    if hay and isinstance(hay[0], list):
        print(f"    会话=轮次列表: 首轮样本 {str(hay[0][0])[:120]}")
    elif hay:
        print(f"    会话样本: {str(hay[0])[:120]}")
    print(f"[5] evidence 样本: {str(q0[ek])[:200]}")
    if idk and hk:
        n_id = len(q0[idk]) if isinstance(q0[idk], list) else 0
        print(f"    session_ids({n_id}) 与 sessions({len(hay)}) 长度"
              f"{'一致 ✓' if n_id == len(hay) else '不一致 ✗'}")

    n_sessions = [len(q[hk]) for q in data if hk in q and isinstance(q[hk], list)]
    if n_sessions:
        print(f"[6] 每题会话数: min={min(n_sessions)} 中位={statistics.median(n_sessions):.0f}"
              f" max={max(n_sessions)}")
    if tk:
        print(f"[7] question_type 分布: {dict(Counter(str(q[tk]) for q in data).most_common())}")
    ev_n = [len(q[ek]) if isinstance(q[ek], list) else 1 for q in data if ek in q]
    if ev_n:
        print(f"[8] 每题 evidence 数: min={min(ev_n)} 中位={statistics.median(ev_n):.0f} max={max(ev_n)}")
    print("\n体检通过——可跑 lme_to_memory.py（键名确认后再跑）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
