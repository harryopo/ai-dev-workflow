#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gates_all.py — 九道门禁统一入口（吸收自缪斯 guard 单进程合并理念）

一条命令按序跑完产出页的九道门禁（static 组）。可选环节在对应开关下按需启用。
为什么合并：缪斯实测五进程合一从 3.2s 降到 0.8s；SFD 九道逐跑的等待时间同量级。

用法：
    python scripts/gates_all.py <产物目录或.html> [--complexity moderate]
        [--apca] [--deep]
    --complexity   state_check 档位（取 pass-data interaction-complexity）
    --apca         render_probe 追加 APCA 感知对比度
    --deep         追加 render_probe（需 Playwright）与 layout_scan --render

退出码：任一门禁非 0 即 1；参数错误 2。
"""

import argparse
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# (名称, 脚本, 是否可选)
GATES = [
    ("slop_scan",     "scripts/slop_scan.py",     False),
    ("signature",     "scripts/signature_check.py", False),
    ("composition",   "scripts/composition_check.py", False),
    ("state",         "scripts/state_check.py",   False),  # 参数 --complexity
    ("token_lint",    "scripts/token_lint.py",    False),
    ("layout_static", "scripts/layout_scan.py",   False),  # 新增第十闸（v2.26）
    ("render_probe",  "scripts/render_probe.py",  True),   # --deep
    ("layout_render", "scripts/layout_scan.py --render", True),  # --deep
    ("visual_diff",   "scripts/visual_diff.py",   True),   # 有参考图时手工调
]


def run(cmd):
    try:
        r = subprocess.run([sys.executable] + cmd,
                           capture_output=True, text=True, timeout=300,
                           encoding="utf-8", errors="replace")
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return 2, "timeout"


def main(argv=None):
    here = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(prog="gates_all.py")
    ap.add_argument("target", help="产物目录或 .html 文件")
    ap.add_argument("--complexity", default=None)
    ap.add_argument("--apca", action="store_true")
    ap.add_argument("--deep", action="store_true")
    ap.add_argument("--reference", default=None,
                    help="visual_diff 参考图路径；给了才真跑")
    ap.add_argument("--self-audit", action="store_true",
                    help="先跑 audit_integrity.py 自检工具链再开门")
    ns = ap.parse_args(argv)

    bad = []
    if ns.self_audit:
        code, out = run([str(here / "scripts/audit_integrity.py")])
        tail = [l for l in out.strip().splitlines() if l.strip()][-1:]
        print("[PRE] %-14s exit=%d  %s" % ("self-audit", code, "；".join(tail)))
        if code != 0:
            print("RESULT: FAIL -> self-audit（工具链自身不完整，门禁结果不可信）")
            return 1

    print("== gates_all · 按序门禁（含 layout_static）==")
    for name, script, optional in GATES:
        if optional and not ns.deep and name not in ("visual_diff",):
            continue
        if name == "visual_diff":
            if not ns.reference:
                continue  # 无参考图：提示见末尾，不再硬跳过成谜团
            vd_tgt = Path(ns.target)
            if vd_tgt.is_dir():  # 目录 → 找第一个 .html（与 render 类门禁同规则）
                cand = vd_tgt / "index.html"
                if not cand.exists():
                    txts = sorted(vd_tgt.glob("*.html"))
                    cand = txts[0] if txts else None
                if cand is None:
                    print("[OPT] %-14s skip（目录内无 .html）" % name)
                    continue
                vd_tgt = cand
            cmd = [str(here / "scripts/visual_diff.py"), "check", str(vd_tgt),
                   "--reference", str(ns.reference)]
            code, out = run(cmd)
            tail = [l for l in out.strip().splitlines() if l.strip()][-2:]
            print("[%s] %-14s exit=%d  %s" % ("OPT", name, code, "；".join(tail)))
            if code != 0:
                bad.append((name, code))
            continue
        cmd = [str(here / script.split()[0])]
        args = script.split()[1:]
        if name == "state" and ns.complexity:
            args += ["--complexity", ns.complexity]
        if name == "render_probe" and ns.apca:
            args += ["--apca"]
        if name == "layout_render":
            args += ["--render"]
        tgt = ns.target
        if name.startswith("layout") or name == "render_probe":
            tp = Path(tgt)
            if tp.is_dir():
                cand = tp / "index.html"
                if not cand.exists():
                    txts = sorted(tp.glob("*.html"))
                    cand = txts[0] if txts else None
                if cand is None:
                    print("[%s] %-14s skip（目录内无 .html）" % ("OPT" if optional else "RUN", name))
                    continue
                tgt = str(cand)
        cmd += args + [str(tgt)]
        code, out = run(cmd)
        tail = [l for l in out.strip().splitlines() if l.strip()][-2:]
        print("[%s] %-14s exit=%d  %s" % ("OPT" if optional else "RUN", name, code,
                                          "；".join(tail)))
        if code != 0:
            bad.append((name, code))
    print("-" * 60)
    print("visual_diff：未给 --reference，本次未比对（有参考图时加 --reference <图> 真跑）")
    if bad:
        print("RESULT: FAIL -> " + ", ".join("%s(exit %d)" % b for b in bad))
        return 1
    print("RESULT: PASS all gates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
