#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contract tests for layout_scan static L3/L4 exemptions (v2.31 dogfood fixes).
覆盖三条豁免与一条仍须拦截的对照——run: python tests/test_layout_scan_rules.py"""
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import layout_scan  # noqa: E402

CASES = [
    # (name, css-line, expect_rule_hit or None)
    ("display-clamp-large-lh1-ok",
     ".num{font-size:clamp(96px,16vw,180px);line-height:1;color:var(--ink)}", None),
    ("touch-btn-minheight-lh1-ok",
     ".cta{min-height:44px;line-height:1;padding:12px 32px}", None),
    ("unit-scale-em-ok",
     ".unit{font-size:.38em;font-weight:700}", None),
    ("body-text-lh1-must-fail",
     ".lead{line-height:1}", "L3"),
    ("tiny-px-font-must-fail",
     ".tiny{font-size:9px}", "L4"),
    ("display-px-large-lh1-ok",
     ".sig{font-size:110px;line-height:1}", None),
]

fails = []
passed = 0
for name, css, expect in CASES:
    html = "<!DOCTYPE html><html><head><style>\n%s\n</style></head><body><p>x</p></body></html>" % css
    issues = layout_scan.static_scan(html)
    if expect is None:
        hit = next((i for i in issues if i.code in ("L3", "L4")), None)
        ok = hit is None
    else:
        ok = any(i.code == expect for i in issues)
    if ok:
        passed += 1
        print("%-32s PASS" % name)
    else:
        fails.append(name)
        got = ",".join(sorted({i.code for i in issues})) or "none"
        print("%-32s FAIL (expect %s, got rules: %s)" % (name, expect or "no L3/L4", got))

print("RESULT: " + ("PASS all (%d)" % passed if not fails else "FAIL %s" % fails))
sys.exit(1 if fails else 0)
