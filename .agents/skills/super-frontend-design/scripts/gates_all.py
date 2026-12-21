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
                           capture_output=True, text=True, timeout=300)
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
    ns = ap.parse_args(argv)

    bad = []
    print("== gates_all · 按序九闸（含新增 layout_static 第十闸）==")
    for name, script, optional in GATES:
        if optional and not ns.deep and name != "visual_diff":
            continue
        if name == "visual_diff":
            continue  # 需 --reference 参数，留手工；此处仅登记提示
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
    print("visual_diff：有参考图时手工跑 scripts/visual_diff.py check <html> --reference <图>")
    if bad:
        print("RESULT: FAIL -> " + ", ".join("%s(exit %d)" % b for b in bad))
        return 1
    print("RESULT: PASS all gates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
