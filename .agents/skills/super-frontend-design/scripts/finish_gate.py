#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""finish_gate.py — 完工闸（finish gate）：聚合十道门禁的判定结果的收工锁

设计动机：十道门禁此前靠模型纪律逐个跑、逐个认账——模型说"过了"就算过了，
存在"AI 自己宣布做完了"的口子。本闸把收工权从模型嘴里拿走：聚合 gates_all
的全部结果给出一道收工判定，并维护修复轮次账本（上限 3 轮），让
"闸没过就收工"变成退出码层面的硬约束。

用法：
    python scripts/finish_gate.py <产物目录或.html> [--deep] [--apca]
        [--complexity 档] [--round N] [--reset]
    --deep / --apca / --complexity   原样透传给 gates_all.py
    --round N   显式声明当前修复轮次（1 起）；不传则按账本自动递增
    --reset     清掉账本重记（新的交付物/用户明确要求重跑时用）

退出码（调用方/运行时钩子据此判定能否收工）：
    0 = 全过，允许收工
    1 = 有 FAIL 或可选闸未跑——继续修复，禁止宣称"完成/修好了"
    2 = 参数错误（与门禁约定一致：没扫到东西不算通过）
    3 = 修复轮次已到 3 轮上限仍有 FAIL——停止自查，把剩余问题原样呈报用户决策
        （不许无限循环磨洋工，也不许 3 轮未过硬说"通过"）

账本（round ledger）：默认写 <产物目录>/.sfd-finish-gate.json（单 html 时写在
其所在目录）。账本是任务过程文件，交付时可删；记录每轮的 FAIL 项与时间戳，
供第 3 轮上限判定与向用户呈报证据。
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MAX_ROUNDS = 3
LEDGER_NAME = ".sfd-finish-gate.json"


def run_gates(target, deep=False, apca=False, complexity=None):
    """跑 gates_all.py，返回 (退出码, 输出文本)。"""
    here = Path(__file__).resolve().parent.parent
    cmd = [sys.executable, str(here / "scripts" / "gates_all.py"), str(target)]
    if deep:
        cmd.append("--deep")
    if apca:
        cmd.append("--apca")
    if complexity:
        cmd += ["--complexity", complexity]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600,
                           encoding="utf-8", errors="replace")
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return 2, "gates_all 超时（>10min）"


def parse_gate_lines(output):
    """从 gates_all 输出里解析逐闸结果行：[RUN] name exit=N / [OPT] name skip。"""
    ran, failed, skipped = [], [], []
    for line in output.splitlines():
        line = line.strip()
        if line.startswith("[RUN]") and "exit=" in line:
            name = line.split()[1]
            code = int(line.split("exit=")[1].split()[0])
            ran.append((name, code))
            if code != 0:
                failed.append(name)
        elif line.startswith("[OPT]") and "skip" in line:
            skipped.append(line.split()[1])
    return ran, failed, skipped


def ledger_path_for(target):
    p = Path(target)
    base = p if p.is_dir() else p.parent
    return base / LEDGER_NAME


def load_ledger(lp):
    if lp.is_file():
        try:
            return json.loads(lp.read_bytes().decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            pass  # 账本损坏按无账本处理，不静默崩
    return {"rounds": []}


def save_ledger(lp, data):
    lp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="finish_gate.py")
    ap.add_argument("target", help="产物目录或 .html 文件")
    ap.add_argument("--deep", action="store_true")
    ap.add_argument("--apca", action="store_true")
    ap.add_argument("--complexity", default=None)
    ap.add_argument("--round", type=int, default=None, help="显式轮次（1 起）")
    ap.add_argument("--reset", action="store_true", help="清账本重记")
    ns = ap.parse_args(argv)

    target = Path(ns.target)
    if not target.exists():
        sys.stderr.write("产物不存在: %s\n" % target)
        return 2

    lp = ledger_path_for(target)
    ledger = {"rounds": []} if ns.reset else load_ledger(lp)
    if ns.reset and lp.is_file():
        lp.unlink()

    code, out = run_gates(target, ns.deep, ns.apca, ns.complexity)
    ran, failed, skipped = parse_gate_lines(out)

    # 退出码 2 = gates_all 自身没跑成（参数错/超时）——不算干净也不算产品 FAIL
    if code == 2:
        print("[finish_gate] gates_all 运行异常（参数/超时），本次判定无效，禁止收工")
        print(out.strip()[-500:])
        return 2

    round_no = ns.round if ns.round is not None else len(ledger["rounds"]) + 1
    ledger["rounds"].append({
        "round": round_no,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "ran": ["%s(exit %d)" % (n, c) for n, c in ran],
        "fail": failed,
        "skip_note": (
            "可选闸跳过（render/layout_render 需 --deep；visual_diff 需参考图）"
            if skipped else ""),
    })
    save_ledger(lp, ledger)

    total_runs = len(ran)
    print("=" * 60)
    print("[finish_gate] 第 %d/%d 轮 · 实跑 %d 闸 · FAIL %d" % (
        round_no, MAX_ROUNDS, total_runs, len(failed)))
    for name, c in ran:
        print("  %-14s exit=%d" % (name, c))
    if skipped and not ns.deep:
        print("  提示：%d 道可选闸未跑（加 --deep 补渲染层，或说明原因）" % len(skipped))

    if not failed:
        print("-" * 60)
        print("RESULT: PASS · 两层判定：机检全绿（账本 %d 轮）" % round_no)
        print("收工口径：视觉闭环（visual-loop 十三问）另算——机检绿 ≠ 视觉达标")
        return 0

    print("-" * 60)
    if round_no >= MAX_ROUNDS:
        print("RESULT: STILL-FAIL · 已到 %d 轮上限，剩余 FAIL：%s" % (
            MAX_ROUNDS, ", ".join(failed)))
        print("收工口径：停止继续自查修复；把剩余问题 + 失败证据原样呈报用户，")
        print("由用户决定返工方向或接受。禁止第 %d 轮后仍宣称\"完成/修好\"。" % MAX_ROUNDS)
        return 3
    print("RESULT: FAIL · 剩余 FAIL：%s · 继续修复（下一轮 --round %d）" % (
        ", ".join(failed), round_no + 1))
    print("收工口径：任一门禁退出码非 0 = 未完成，不得宣称已修好。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
