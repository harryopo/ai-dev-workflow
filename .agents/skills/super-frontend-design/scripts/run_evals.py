#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_evals.py — evals.json 结构与引用完整性回归（v2.30 工程化断点修复）

背景：evals/evals.json 曾只是"被 audit 读取 version 字段对账"的死数据——89 条用例
没有 runner，坏了没人知道。本脚本把评测集变成可跑回归：

校验四层（全部失败即退非 0）：
  1) 结构：id 唯一且格式合法；category/subcommand/prompt/expected_routing/
     expected_output/anti_pattern 六字段齐全；数组字段非空
  2) 路由对账：每条 subcommand 必须真实存在于主 SKILL.md §2 子命令路由表
     （动态解析，不硬编码——路由改名时这里会红）
  3) 引用完整性：expected_routing / expected_output / anti_pattern / prompt 里
     提到的 references/* scripts/* rules/* subskills/* 等仓库内路径必须真实存在
     （防"文档说引用了 X，X 早被删了"的无声腐烂）
  4) 统计：输出类别/子命令分布，供人看覆盖面

用法：
    python scripts/run_evals.py            # 校验 + 统计
    python scripts/run_evals.py --quiet    # 只退出码（CI 用）

退出码：0 全过｜1 有 FAIL（明细逐条打印）｜2 参数/读入错误
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SKILL = Path(__file__).resolve().parent.parent
REQUIRED_FIELDS = ("id", "category", "subcommand", "prompt",
                   "expected_routing", "expected_output", "anti_pattern")
FILE_REF = re.compile(
    r"\b((?:references|scripts|rules|subskills|templates|tests|themes|evals)"
    r"/[\w\-./\u4e00-\u9fff]+\.(?:md|py|json|mjs|js|css|yaml|yml|html|txt))\b")


def parse_route_table():
    """从主 SKILL.md §2 解析子命令全集（动态，防路由漂移）。"""
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8", errors="replace")
    names = set()
    in_table = False
    for line in text.splitlines():
        if line.startswith("## 2. 子命令路由"):
            in_table = True
            continue
        if in_table:
            m = re.match(r"^\|\s*([a-z][a-z0-9-]*)\s*\|", line)
            if m:
                names.add(m.group(1))
            elif line.startswith("## "):  # 下一节，收表
                break
    return names


def check(ev, i, route, fails):
    """单条用例校验；失败信息累积进 fails。"""
    where = "evals[%d]" % i
    for f in REQUIRED_FIELDS:
        v = ev.get(f)
        if v is None or (isinstance(v, (list, str)) and len(v) == 0):
            fails.append("%s 缺字段/空值：%s" % (where, f))
    eid = ev.get("id", "")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9.]+)*", eid or ""):
        fails.append("%s id 格式非法：%r" % (where, eid))
    sub = ev.get("subcommand", "")
    if sub and sub not in route:
        fails.append("%s (%s) subcommand %r 不在 SKILL.md 路由表" % (where, eid, sub))
    # 引用完整性：拼全部文本字段扫路径引用
    blob = " ".join(str(ev.get(k, "")) for k in
                    ("prompt", "expected_routing", "expected_output", "anti_pattern"))
    for ref in FILE_REF.findall(blob):
        if not (SKILL / ref).exists():
            fails.append("%s (%s) 引用了不存在的文件：%s" % (where, eid, ref))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_evals.py")
    ap.add_argument("--quiet", action="store_true", help="只退出码不打印明细")
    ns = ap.parse_args(argv)

    p = SKILL / "evals" / "evals.json"
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print("evals.json 读取失败：%s" % e)
        return 2
    evs = data.get("evals")
    if not isinstance(evs, list) or not evs:
        print("evals.json 无 evals 数组")
        return 2

    route = parse_route_table()
    if not route:
        print("SKILL.md 路由表解析为空（表结构变了吗？）")
        return 2

    fails, ids = [], {}
    for i, ev in enumerate(evs):
        check(ev, i, route, fails)
        eid = ev.get("id", "")
        if eid in ids:
            fails.append("重复 id：%s（首见 evals[%d]）" % (eid, ids[eid]))
        ids[eid] = i

    from collections import Counter
    subs = Counter(e.get("subcommand", "?") for e in evs)
    cats = Counter(e.get("category", "?") for e in evs)

    if ns.quiet:
        return 1 if fails else 0

    print("== run_evals · %d 条用例 · 路由表 %d 个子命令 ==" % (len(evs), len(route)))
    print("子命令分布：" + "；".join("%s=%d" % kv for kv in sorted(subs.items())))
    print("类别分布：" + "；".join("%s=%d" % kv for kv in sorted(cats.items())))
    if fails:
        print("-" * 60)
        for f in fails:
            print("FAIL  %s" % f)
        print("RESULT: FAIL（%d 处）" % len(fails))
        return 1
    print("RESULT: PASS（结构/路由/引用三层全过）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
