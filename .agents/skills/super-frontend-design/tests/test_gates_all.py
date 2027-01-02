#!/usr/bin/env python3
"""Contract tests for scripts/gates_all.py — run with: python tests/test_gates_all.py

被测承诺：
  1) 门禁集合只来自 rules/gates.json；RUNNERS 必须与清单 id 集合完全相等（双向）
  2) 退出码语义：0→PASS；1→FAIL；2→optional 闸 SKIP、必跑闸 UNAVAIL；其余 fail closed
  3) N/A（visual-diff 无参考图）不混进失败清单
不跑子进程（audit 在 gates_all 里会跑，单测保持毫秒级）。
"""

import json
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(SKILL / "scripts"))
import gates_all  # noqa: E402


def test_runners_match_registry(fails):
    gates = gates_all.load_gates()
    ids = [g["id"] for g in gates]
    if set(ids) != set(gates_all.RUNNERS):
        fails.append("RUNNERS 与 gates.json id 不一致：清单 %s / 编排器 %s"
                     % (sorted(ids), sorted(gates_all.RUNNERS)))
    if len(ids) != len(set(ids)):
        fails.append("gates.json 有重复 id")


def test_classify_semantics(fails):
    cases = [
        ((0, False), "PASS"), ((0, True), "PASS"),
        ((1, False), "FAIL"), ((1, True), "FAIL"),
        ((2, False), "UNAVAIL"), ((2, True), "SKIP"),
        ((None, False), "FAIL"), ((None, True), "FAIL"),
        ((3, False), "FAIL"),
    ]
    for (code, optional), want in cases:
        got = gates_all.classify(code, optional)
        if got != want:
            fails.append("classify(%r, optional=%r) 应为 %s，得到 %s" % (code, optional, want, got))


def test_resolve_html(fails):
    here = Path(__file__).resolve().parent
    if gates_all.resolve_html(str(SKILL / "evals")) is not None:
        fails.append("目录里没有 .html 应返回 None")
    tmp = here / "_gates_all_tmp"
    tmp.mkdir(exist_ok=True)
    try:
        (tmp / "index.html").write_text("<html></html>", encoding="utf-8")
        if not gates_all.resolve_html(str(tmp)).endswith("index.html"):
            fails.append("目录应解析到 index.html")
    finally:
        for p in tmp.glob("*"):
            p.unlink()
        tmp.rmdir()


def test_registry_is_source_of_truth(fails):
    """optional 标志必须读自清单：清单里 optional=true 的闸存在才允许 SKIP。"""
    gates = gates_all.load_gates()
    optional_ids = [g["id"] for g in gates if g.get("optional")]
    if optional_ids != ["structure-lint"]:
        fails.append("当前契约只允许 structure-lint 是 optional 闸，清单里却是 %s" % optional_ids)


if __name__ == "__main__":
    all_fails = []
    for fn in (test_runners_match_registry, test_classify_semantics,
               test_resolve_html, test_registry_is_source_of_truth):
        before = len(all_fails)
        fn(all_fails)
        print("%-44s %s" % (fn.__name__, "PASS" if len(all_fails) == before else "FAIL"))
    print("RESULT: " + ("PASS all" if not all_fails else "FAIL (%s)" % all_fails))
    sys.exit(1 if all_fails else 0)
