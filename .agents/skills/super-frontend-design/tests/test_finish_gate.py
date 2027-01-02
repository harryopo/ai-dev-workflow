#!/usr/bin/env python3
"""Contract tests for scripts/finish_gate.py — run with: python tests/test_finish_gate.py

被测承诺：完工闸的退出码是收工判定的唯一真值源——
  0 只能给"零 FAIL 零 UNAVAIL"的轮次（optional SKIP 与 N/A 在摘要里点名）；
  [FAIL] / [UNAVAIL] 永远不许被吞掉（含 --deep 下曾经逃过解析的 [OPT] 失败）；
  gates_all 退出码非 0 而解析不到失败项时 fail closed；
  gates_all 自身没跑成（exit 2）绝不能伪装成通过；账本必须留痕且可重置。
"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(SKILL / "scripts"))
import finish_gate  # noqa: E402

PASS_OUT = """== gates_all · 10 道门禁（顺序与 optional 读自 rules/gates.json）==
[PASS] audit-integrity  exit=0  findings=0 checks_passed=46
[PASS] slop-scan        exit=0  ok
[PASS] signature-check  exit=0  ok
[PASS] composition-check exit=0  ok
[PASS] state-check      exit=0  ok
[PASS] token-lint       exit=0  ok
[SKIP] structure-lint   exit=2  找不到结构层依赖
[PASS] render-probe     exit=0  probed=1
[N/A]  visual-diff      exit=-  未提供 --reference
[PASS] layout-scan      exit=0  ok
------------------------------------------------------------
门禁 10 道：PASS 8 · FAIL 0 · UNAVAIL 0 · SKIP(optional) 1 · N/A 1
RESULT: PASS all gates
"""

FAIL_OUT = """== gates_all · 10 道门禁（顺序与 optional 读自 rules/gates.json）==
[FAIL] audit-integrity  exit=1  findings=1
[FAIL] slop-scan        exit=1  bad
[PASS] signature-check  exit=0  ok
[PASS] composition-check exit=0  ok
[PASS] state-check      exit=0  ok
[PASS] token-lint       exit=0  ok
[SKIP] structure-lint   exit=2  optional
[PASS] render-probe     exit=0  ok
[N/A]  visual-diff      exit=-  no reference
[PASS] layout-scan      exit=0  ok
------------------------------------------------------------
RESULT: FAIL -> slop-scan(exit 1)
"""

# 旧版解析器只认 [RUN] 行：--deep 下可选闸（render_probe / layout_render）FAIL 会被吞掉
UNAVAIL_OUT = """== gates_all · 10 道门禁 ==
[PASS] audit-integrity  exit=0  ok
[PASS] slop-scan        exit=0  ok
[PASS] signature-check  exit=0  ok
[PASS] composition-check exit=0  ok
[PASS] state-check      exit=0  ok
[PASS] token-lint       exit=0  ok
[SKIP] structure-lint   exit=2  optional
[UNAVAIL] render-probe  exit=2  需要本机 Playwright（当前不可用）
[N/A]  visual-diff      exit=-  no reference
[PASS] layout-scan      exit=0  ok
RESULT: FAIL -> render-probe(exit 2)
"""

# gates_all 退出码说 1，但输出里解析不到任何失败项（例如格式被改坏）——必须 fail closed
SWALLOW_OUT = """== gates_all ==
[PASS] slop-scan        exit=0  ok
[PASS] signature-check  exit=0  ok
RESULT: FAIL -> something(exit 1)
"""


def make_room():
    room = Path(tempfile.mkdtemp(prefix="finish_gate_test_"))
    page = room / "index.html"
    page.write_text("<html><body>fixture</body></html>", encoding="utf-8")
    return room, page


def with_stub(code, out, target, *extra):
    """替换 run_gates 为固定结果的桩，跑 main，返回 (ret, ledger, printed)"""
    import io
    import contextlib
    real = finish_gate.run_gates
    finish_gate.run_gates = lambda *a, **k: (code, out)
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            ret = finish_gate.main([str(target)] + list(extra))
    finally:
        finish_gate.run_gates = real
    lp = finish_gate.ledger_path_for(target)
    ledger = json.loads(lp.read_bytes().decode("utf-8")) if lp.is_file() else {"rounds": []}
    return ret, ledger, buf.getvalue()


def test_pass_allows_finish(fails):
    room, page = make_room()
    try:
        ret, ledger, out = with_stub(0, PASS_OUT, page)
        if ret != 0:
            fails.append("全绿应 exit 0，得到 %s" % ret)
        r0 = ledger["rounds"][0]
        if r0.get("fail") or r0.get("unavailable"):
            fails.append("账本应记录一轮零 FAIL/零 UNAVAIL：%s" % r0)
        if r0.get("skipped_optional") != ["structure-lint"] or r0.get("not_applicable") != ["visual-diff"]:
            fails.append("账本应点名 optional SKIP 与 N/A：%s" % r0)
        if "RESULT: PASS" not in out:
            fails.append("输出缺 RESULT: PASS")
        if "视觉闭环" not in out:
            fails.append("机检绿 ≠ 视觉达标的口径提醒丢失")
        if "未计入通过清单" not in out or "structure-lint" not in out:
            fails.append("optional SKIP 必须在摘要里点名，不能静默")
    finally:
        shutil.rmtree(room, ignore_errors=True)


def test_fail_round1_says_continue(fails):
    room, page = make_room()
    try:
        ret, ledger, out = with_stub(1, FAIL_OUT, page)
        if ret != 1:
            fails.append("第 1 轮 FAIL 应 exit 1，得到 %s" % ret)
        if "--round 2" not in out:
            fails.append("应提示下一轮 --round 2")
        if "slop-scan" not in ledger["rounds"][0].get("fail", []):
            fails.append("账本未记 FAIL 项")
    finally:
        shutil.rmtree(room, ignore_errors=True)


def test_unavailable_gate_blocks_pass(fails):
    """必跑闸 UNAVAIL 绝不能被当成通过（旧的 [OPT] 解析洞的回归用例）。"""
    room, page = make_room()
    try:
        ret, ledger, out = with_stub(1, UNAVAIL_OUT, page)
        if ret != 1:
            fails.append("UNAVAIL 应 exit 1，得到 %s" % ret)
        if "render-probe" not in ledger["rounds"][0].get("unavailable", []):
            fails.append("账本应记 UNAVAIL 项：%s" % ledger["rounds"][0])
        if "RESULT: PASS" in out:
            fails.append("UNAVAIL 时不许输出 RESULT: PASS")
    finally:
        shutil.rmtree(room, ignore_errors=True)


def test_exit_code_nonzero_fails_closed(fails):
    """gates_all 退出码非 0 但解析不到失败项——fail closed，不许 PASS。"""
    room, page = make_room()
    try:
        ret, _, out = with_stub(1, SWALLOW_OUT, page)
        if ret != 1:
            fails.append("退出码 1 但解析无失败项必须 fail closed（exit 1），得到 %s" % ret)
        if "RESULT: PASS" in out:
            fails.append("fail closed 场景输出了 PASS")
    finally:
        shutil.rmtree(room, ignore_errors=True)


def test_round3_caps_and_defers_to_user(fails):
    room, page = make_room()
    try:
        for r in (1, 2):
            ret, _, _ = with_stub(1, FAIL_OUT, page, "--round", str(r))
            if ret != 1:
                fails.append("第 %d 轮 FAIL 应 exit 1，得到 %s" % (r, ret))
        ret, ledger, out = with_stub(1, FAIL_OUT, page)  # 第 3 轮（按账本自动递增）
        if ret != 3:
            fails.append("第 3 轮仍有 FAIL 应 exit 3（呈报用户），得到 %s" % ret)
        if "呈报用户" not in out:
            fails.append("上限后必须指示原样呈报用户")
        if len(ledger["rounds"]) != 3:
            fails.append("账本应恰好 3 轮，得到 %d" % len(ledger["rounds"]))
    finally:
        shutil.rmtree(room, ignore_errors=True)


def test_explicit_round_over_3_still_caps(fails):
    room, page = make_room()
    try:
        ret, _, out = with_stub(1, FAIL_OUT, page, "--round", "4")
        if ret != 3:
            fails.append("--round 4 超上限应立即 exit 3，得到 %s" % ret)
        if "上限" not in out:
            fails.append("输出应写明轮次上限")
    finally:
        shutil.rmtree(room, ignore_errors=True)


def test_gates_all_broken_is_not_pass(fails):
    room, page = make_room()
    try:
        ret, _, out = with_stub(2, "参数错误", page)
        if ret != 2:
            fails.append("gates_all 异常应 exit 2 且判定无效，得到 %s" % ret)
        if "禁止收工" not in out:
            fails.append("应明示判定无效禁止收工")
    finally:
        shutil.rmtree(room, ignore_errors=True)


def test_reset_forgives_ledger(fails):
    room, page = make_room()
    try:
        for _ in range(3):
            with_stub(1, FAIL_OUT, page)
        ret, ledger, _ = with_stub(0, PASS_OUT, page, "--reset")
        if ret != 0:
            fails.append("reset 后全绿应 exit 0，得到 %s" % ret)
        if len(ledger["rounds"]) != 1:
            fails.append("reset 后账本应只含一轮，得到 %d" % len(ledger["rounds"]))
    finally:
        shutil.rmtree(room, ignore_errors=True)


def test_missing_target_errors(fails):
    room = Path(tempfile.mkdtemp(prefix="finish_gate_test_"))
    try:
        ret = finish_gate.main([str(room / "nope.html")])
        if ret != 2:
            fails.append("产物不存在应 exit 2，得到 %s" % ret)
    finally:
        shutil.rmtree(room, ignore_errors=True)


def test_parse_ignores_prose_lines(fails):
    """解析器只认状态行，不能被正文里出现的 [PASS] 字样骗到。"""
    parsed = finish_gate.parse_gates(
        "正文提到 [PASS] 是状态词但不算行首状态行\n[PASS] token-lint  exit=0  ok\n")
    if [n for n, _ in parsed["passed"]] != ["token-lint"]:
        fails.append("解析器误读正文行：%s" % parsed)


if __name__ == "__main__":
    all_fails, name = [], ""
    for fn in (test_pass_allows_finish, test_fail_round1_says_continue,
               test_unavailable_gate_blocks_pass, test_exit_code_nonzero_fails_closed,
               test_round3_caps_and_defers_to_user, test_explicit_round_over_3_still_caps,
               test_gates_all_broken_is_not_pass, test_reset_forgives_ledger,
               test_missing_target_errors, test_parse_ignores_prose_lines):
        name, before = fn.__name__, len(all_fails)
        fn(all_fails)
        print("%-46s %s" % (name, "PASS" if len(all_fails) == before else "FAIL"))
    print("RESULT: " + ("PASS all" if not all_fails else "FAIL (%s)" % all_fails))
    sys.exit(1 if all_fails else 0)
