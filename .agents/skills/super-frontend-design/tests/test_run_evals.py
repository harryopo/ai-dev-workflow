#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contract tests for scripts/run_evals.py — run with: python tests/test_run_evals.py

被测承诺：评测集回归的判定只依赖 evals.json 与路由表的真实形态——
  正常仓库必须全绿；结构坏（缺字段/重复 id）、路由坏（subcommand 不在表）、
  引用坏（提到不存在的文件）三种腐烂必须各自被抓住；evals.json 缺失/非法
  属于输入错误，给 2 而不是假装通过。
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
import run_evals  # noqa: E402

PASS = 0


def with_repo(mutate=None):
    """拷贝最小可审仓库（SKILL.md §2 路由表 + evals/evals.json）到临时目录，
    可选 mutate(data) 后跑 main，返回退出码。"""
    room = Path(tempfile.mkdtemp(prefix="run_evals_test_"))
    try:
        (room / "SKILL.md").write_text(
            "# x\n\n## 2. 子命令路由\n\n"
            "| 子命令 | 触发词 | 加载路径 | 核心功能 |\n|---|---|---|---|\n"
            "| research | 调研 | subskills/research/SKILL.md | 调研 |\n"
            "| design | 设计 | subskills/design/SKILL.md | 设计 |\n\n"
            "### 路由规则\n",
            encoding="utf-8")
        (room / "evals").mkdir()
        data = {"skill": "x", "evals": [
            {"id": "core-001", "category": "core", "subcommand": "research",
             "prompt": "帮我调研",
             "expected_routing": "research 子技能（两段访谈夹调研）",
             "expected_output": ["产出 Design Brief"],
             "anti_pattern": ["不应跳过调研"]},
            {"id": "core-002", "category": "core", "subcommand": "design",
             "prompt": "设计一个页面",
             "expected_routing": "design",
             "expected_output": ["构图六要素"],
             "anti_pattern": ["不应自行改方向"]},
        ]}
        if mutate:
            mutate(data)
        (room / "evals" / "evals.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")
        orig = run_evals.SKILL
        run_evals.SKILL = room
        try:
            return run_evals.main(["--quiet"])
        finally:
            run_evals.SKILL = orig
    finally:
        shutil.rmtree(room, ignore_errors=True)


def case(name, fn):
    global PASS
    fn()
    PASS += 1
    print("%-42s PASS" % name)


def test_clean_repo_passes():
    code = with_repo()
    assert code == 0, "干净仓库应 exit 0，得到 %s" % code


def test_missing_field_fails():
    def bad(d):
        del d["evals"][0]["expected_routing"]
    assert with_repo(bad) == 1, "缺字段必须 1"


def test_duplicate_id_fails():
    def bad(d):
        d["evals"][1]["id"] = d["evals"][0]["id"]
    assert with_repo(bad) == 1, "重复 id 必须 1"


def test_unknown_subcommand_fails():
    def bad(d):
        d["evals"][0]["subcommand"] = "no-such-cmd"
    assert with_repo(bad) == 1, "路由表外 subcommand 必须 1"


def test_dangling_file_ref_fails():
    def bad(d):
        d["evals"][0]["expected_routing"] += "（判定表见 rules/nope.json）"
    assert with_repo(bad) == 1, "引用不存在文件必须 1"


def test_missing_evals_json_is_input_error():
    room = Path(tempfile.mkdtemp(prefix="run_evals_test_"))
    try:
        (room / "SKILL.md").write_text("# x", encoding="utf-8")
        orig = run_evals.SKILL
        run_evals.SKILL = room
        try:
            assert run_evals.main(["--quiet"]) == 2, "evals.json 缺失应为 2（非通过）"
        finally:
            run_evals.SKILL = orig
    finally:
        shutil.rmtree(room, ignore_errors=True)


if __name__ == "__main__":
    for n, fn in [("clean-repo-passes", test_clean_repo_passes),
                  ("missing-field-fails", test_missing_field_fails),
                  ("duplicate-id-fails", test_duplicate_id_fails),
                  ("unknown-subcommand-fails", test_unknown_subcommand_fails),
                  ("dangling-file-ref-fails", test_dangling_file_ref_fails),
                  ("missing-json-input-error", test_missing_evals_json_is_input_error)]:
        case(n, fn)
    print("RESULT: PASS all (%d)" % PASS)
    sys.exit(0)
