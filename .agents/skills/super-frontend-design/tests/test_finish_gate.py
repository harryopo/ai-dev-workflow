#!/usr/bin/env python3
"""Contract tests for scripts/finish_gate.py — run with: python tests/test_finish_gate.py

被测承诺：完工闸的退出码是收工判定的唯一真值源——
  0 只能给"机检全绿"；有 FAIL 永远给 1（继续修）或 3（轮次上限，交用户）；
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

PASS_OUT = """== gates_all · 按序九闸 ==
[RUN] slop_scan      exit=0  ok
[RUN] signature      exit=0  ok
[RUN] composition    exit=0  ok
[RUN] state          exit=0  ok
[RUN] token_lint     exit=0  ok
[RUN] layout_static  exit=0  ok
[OPT] render_probe   skip
[OPT] layout_render  skip
RESULT: PASS all gates
"""

FAIL_OUT = """== gates_all · 按序九闸 ==
[RUN] slop_scan      exit=1  bad
[RUN] signature      exit=0  ok
[RUN] composition    exit=0  ok
[RUN] state          exit=0  ok
[RUN] token_lint     exit=0  ok
[RUN] layout_static  exit=0  ok
RESULT: FAIL -> slop_scan(exit 1)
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
        if len(ledger["rounds"]) != 1 or ledger["rounds"][0]["fail"]:
            fails.append("账本应记录一轮零 FAIL：%s" % ledger)
        if "RESULT: PASS" not in out:
            fails.append("输出缺 RESULT: PASS")
        if "视觉闭环" not in out:
            fails.append("机检绿 ≠ 视觉达标的口径提醒丢失")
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
        if any("slop_scan" not in r["fail"] for r in ledger["rounds"]):
            fails.append("账本未记 FAIL 项")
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


if __name__ == "__main__":
    all_fails, name = [], ""
    for fn in (test_pass_allows_finish, test_fail_round1_says_continue,
               test_round3_caps_and_defers_to_user, test_explicit_round_over_3_still_caps,
               test_gates_all_broken_is_not_pass, test_reset_forgives_ledger,
               test_missing_target_errors):
        name, before = fn.__name__, len(all_fails)
        fn(all_fails)
        print("%-42s %s" % (name, "PASS" if len(all_fails) == before else "FAIL"))
    print("RESULT: " + ("PASS all" if not all_fails else "FAIL (%s)" % all_fails))
    sys.exit(1 if all_fails else 0)
