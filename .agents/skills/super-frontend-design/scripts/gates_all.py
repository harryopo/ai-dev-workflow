#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gates_all.py — 十道门禁统一编排入口（唯一清单：rules/gates.json）

一条命令按序跑完全部已登记门禁。门禁集合、顺序与 optional 标志一律读
rules/gates.json——本文件不另抄一份清单；每条登记的 id 必须在 RUNNERS 里有接线，
缺接线判 FAIL（fail closed），audit_integrity.py 的 gates-wiring 检查也会拦。

用法：
    python scripts/gates_all.py <产物目录或.html> [--complexity moderate]
        [--apca] [--deep] [--reference 参考图.png]

    --complexity  state-check 档位（取 pass-data 的 interaction-complexity）
    --apca        render-probe 追加 APCA 感知对比度
    --deep        layout-scan 追加渲染层（--render，需 Playwright）
    --reference   有参考图时运行 visual-diff；没有则记 N/A（不适用不算失败）
    --self-audit  兼容别名（audit-integrity 现在本身是第 1 道门禁，每次都跑）

单闸状态（finish_gate.py 按这些状态判收工）：
    [PASS]       exit 0
    [FAIL]       exit 1，或非预期退出码 / 超时
    [UNAVAIL]    必跑闸的环境前提不满足（如 exit 2：缺 Playwright）——阻塞通过
    [SKIP]       仅 optional=true 的闸可跳过（如 structure-lint 缺 .sfd-tools）
    [N/A]        条件闸不适用（visual-diff 未提供 --reference）
退出码：0 = 全部 PASS（允许 SKIP/N/A，摘要逐项列出）；1 = 有 FAIL 或 UNAVAIL；
        2 = 参数错误 / 编排器自身异常。
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent.parent  # skill 根目录
TIMEOUT = 300


def _py(script, *args):
    return [sys.executable, str(HERE / "scripts" / script)] + [str(a) for a in args]


def _structure_lint(ctx):
    node = shutil.which("node")
    if not node:
        return {"na": "本机没有 node（optional 闸，跳过）"}
    return {"cmd": [node, str(HERE / "scripts" / "structure_lint.mjs"), str(ctx["target"])]}


def _visual_diff(ctx):
    if not ctx["reference"]:
        return {"na": "未提供 --reference（有参考图时加 --reference <图> 真跑）"}
    return {"cmd": _py("visual_diff.py", "check", ctx["html"] or ctx["target"],
                       "--reference", ctx["reference"])}


# gates.json 的 id → 命令构建器。ctx 键：target / html / complexity / apca / deep / reference。
# 返回 {"cmd": [...]} 或 {"na": "不适用原因"}；是否 optional 由 gates.json 决定，不在这里重复。
RUNNERS = {
    "audit-integrity": lambda ctx: {"cmd": _py("audit_integrity.py")},
    "slop-scan": lambda ctx: {"cmd": _py("slop_scan.py", ctx["target"])},
    "signature-check": lambda ctx: {"cmd": _py("signature_check.py", ctx["target"])},
    "composition-check": lambda ctx: {"cmd": _py("composition_check.py", ctx["target"])},
    "state-check": lambda ctx: {"cmd": _py("state_check.py", ctx["target"]) + (
        ["--complexity", ctx["complexity"]] if ctx["complexity"] else [])},
    "token-lint": lambda ctx: {"cmd": _py("token_lint.py", ctx["target"])},
    "structure-lint": _structure_lint,
    "render-probe": lambda ctx: {"cmd": _py("render_probe.py", ctx["html"] or ctx["target"]) + (
        ["--apca"] if ctx["apca"] else [])},
    "visual-diff": _visual_diff,
    "layout-scan": lambda ctx: {"cmd": _py("layout_scan.py", ctx["html"] or ctx["target"]) + (
        ["--render"] if ctx["deep"] else [])},
}


def load_gates():
    data = json.loads((HERE / "rules" / "gates.json").read_bytes().decode("utf-8"))
    return data["gates"]


def resolve_html(target):
    """目录 → index.html（没有就取排序后第一个 .html）；否则原样返回。"""
    tp = Path(target)
    if tp.is_dir():
        cand = tp / "index.html"
        if not cand.exists():
            txts = sorted(tp.glob("*.html"))
            cand = txts[0] if txts else None
        return str(cand) if cand else None
    return str(tp)


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT,
                           encoding="utf-8", errors="replace")
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return None, "timeout (%ds)" % TIMEOUT
    except OSError as exc:
        return None, "无法启动：%s" % exc


def _tail(out, limit=150):
    lines = [x.strip() for x in out.strip().splitlines() if x.strip()]
    return "；".join(lines[-2:])[:limit]


def classify(code, optional):
    """退出码 → 状态标签。exit 2 只在 optional 闸上算 SKIP，其余一律 UNAVAIL。"""
    if code == 0:
        return "PASS"
    if code == 1:
        return "FAIL"
    if code == 2:
        return "SKIP" if optional else "UNAVAIL"
    return "FAIL"  # None（超时/起不动）或非预期退出码：fail closed


def main(argv=None):
    ap = argparse.ArgumentParser(prog="gates_all.py")
    ap.add_argument("target", help="产物目录或 .html 文件")
    ap.add_argument("--complexity", default=None)
    ap.add_argument("--apca", action="store_true")
    ap.add_argument("--deep", action="store_true")
    ap.add_argument("--reference", default=None)
    ap.add_argument("--self-audit", action="store_true",
                    help="兼容别名：audit-integrity 现在每次都跑，无需单独开启")
    ns = ap.parse_args(argv)

    target = Path(ns.target)
    if not target.exists():
        sys.stderr.write("产物不存在: %s\n" % ns.target)
        return 2
    html = resolve_html(ns.target)
    ctx = {"target": str(target), "html": html, "complexity": ns.complexity,
           "apca": ns.apca, "deep": ns.deep, "reference": ns.reference}

    gates = load_gates()
    print("== gates_all · %d 道门禁（顺序与 optional 读自 rules/gates.json）==" % len(gates))
    counts = {"PASS": 0, "FAIL": 0, "UNAVAIL": 0, "SKIP": 0, "N/A": 0}
    bad = []
    for g in gates:
        gid = g["id"]
        optional = bool(g.get("optional"))
        builder = RUNNERS.get(gid)
        if builder is None:
            print("[FAIL] %-16s exit=-  %s" % (gid, "gates.json 登记了但 RUNNERS 没有接线（fail closed）"))
            counts["FAIL"] += 1
            bad.append("%s(unwired)" % gid)
            continue
        spec = builder(ctx)
        if "na" in spec:
            status = "SKIP" if optional else "N/A"
            counts[status] += 1
            print("[%s] %-16s exit=-  %s" % (status, gid, spec["na"]))
            continue
        code, out = run(spec["cmd"])
        status = classify(code, optional)
        counts[status] += 1
        if status in ("FAIL", "UNAVAIL"):
            bad.append("%s(%s)" % (gid, "exit %s" % code if code is not None else "无法启动"))
        print("[%s] %-16s exit=%s  %s" % (
            status, gid, "-" if code is None else code, _tail(out)))

    print("-" * 60)
    print("门禁 %d 道：PASS %d · FAIL %d · UNAVAIL %d · SKIP(optional) %d · N/A %d" % (
        len(gates), counts["PASS"], counts["FAIL"], counts["UNAVAIL"], counts["SKIP"], counts["N/A"]))
    if bad:
        print("RESULT: FAIL -> " + ", ".join(bad))
        return 1
    print("RESULT: PASS all gates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
