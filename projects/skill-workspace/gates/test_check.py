#!/usr/bin/env python3
"""门禁 check.py 与 fm_parser.py 的回归测试（纯标准库 unittest，零第三方依赖）。

运行方式（均支持）：
  python -B gates/test_check.py
  python -B -m unittest gates/test_check.py
  pytest gates/test_check.py -p no:cacheprovider   # 可选，Miniconda 等有 pytest 环境

测试原则：每条跳过/豁免规则同时做“该跳过的确实跳过 + 不该跳过的仍然报错”两侧断言，
防止单通道抑制门被注释或语境误关。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import check
import fm_parser

try:
    import yaml  # type: ignore
    HAS_YAML = True
except Exception:
    yaml = None
    HAS_YAML = False

CHECK_PY = HERE / "check.py"


def run_gate(skill_dir: Path, *, profile: str = "spec", policy: str = "universal", level: str = "strict", extra=()):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    cmd = [
        sys.executable, "-B", str(CHECK_PY), str(skill_dir),
        "--profile", profile, "--policy", policy, "--level", level, "--json",
    ] + list(extra)
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=60)
    try:
        items = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"stdout 不是纯 JSON：{proc.stdout[:300]}\nstderr={proc.stderr[:300]}") from exc
    return proc.returncode, items


def errors_of(items, check_name: str | None = None):
    return [x for x in items if x["level"] == "ERROR" and (check_name is None or x["check"] == check_name)]


def make_skill(root: Path, name: str = "demo-skill", desc: str | None = None, body: str | None = None, extra_fm: str = "") -> Path:
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    if desc is None:
        desc = "用于测试的演示技能，处理文本输入并输出整理结果。当用户要求执行测试演示任务时使用。Use when running demo test tasks."
    if body is None:
        body = "## 步骤\n\n1. 读取输入。\n2. 处理并输出结果。\n"
    text = f"---\nname: {name}\ndescription: {desc}\n{extra_fm}---\n\n# {name}\n\n{body}"
    (d / "SKILL.md").write_text(text, encoding="utf-8", newline="\n")
    return d


class CheckRunnerMixin(unittest.TestCase):
    def setUp(self):
        self.tmp_ctx = tempfile.TemporaryDirectory(prefix="sw-gate-test-")
        self.tmp = Path(self.tmp_ctx.name)
        self.addCleanup(self.tmp_ctx.cleanup)

    def run_checks_inproc(self, root: Path, fns, profile: str = "spec", policy: str = "workbench"):
        old_root, old_profile, old_policy = check.ROOT, check.PROFILE, check.POLICY
        try:
            check.ROOT = root.resolve()
            check.PROFILE = profile
            check.POLICY = policy
            out, add = check.findings()
            for fn in fns:
                fn(add)
            return [{"check": c, "level": l, "path": p, "msg": m} for c, l, p, m in out]
        finally:
            check.ROOT, check.PROFILE, check.POLICY = old_root, old_profile, old_policy


class TestFrontmatterParser(unittest.TestCase):
    def test_strictness_duplicate_keys_tab_and_plain_colon(self):
        with self.assertRaises(ValueError):
            fm_parser.parse_frontmatter("---\nname: a\nname: b\n---\nbody")
        with self.assertRaises(ValueError):
            fm_parser.parse_frontmatter("---\nname: a\nmetadata:\n\tversion: '1.0.0'\n---\n")
        with self.assertRaises(ValueError):
            fm_parser.parse_frontmatter("---\nname: a\ndescription: foo: bar\n---\n")
        with self.assertRaises(ValueError):
            fm_parser.parse_frontmatter("\ufeff---\nname: a\n---\n")
        with self.assertRaises(ValueError):
            fm_parser.parse_frontmatter("name: a\n---\n")

    def test_block_scalars_chomping_and_more_indented(self):
        literal = fm_parser.parse_frontmatter("---\ndescription: |\n  line1\n  line2\n---\n")["fields"]["description"]
        self.assertEqual(literal, "line1\nline2\n")
        strip = fm_parser.parse_frontmatter("---\ndescription: |-\n  line1\n  line2\n\n---\n")["fields"]["description"]
        self.assertEqual(strip, "line1\nline2")
        folded = fm_parser.parse_frontmatter("---\ndescription: >-\n  第一段第一行\n  第二行\n           超缩进对齐行\n  普通行\n---\n")["fields"]["description"]
        self.assertEqual(folded, "第一段第一行 第二行\n         超缩进对齐行\n普通行")

    def test_nested_map_sequence_flow_and_plain_multiline(self):
        text = (
            "---\n"
            "name: demo\n"
            "description:\n"
            "  第一行普通描述\n"
            "  第二行继续说明\n"
            "allowed-tools:\n"
            "  - Read\n"
            "  - Bash\n"
            "metadata:\n"
            "  openclaw:\n"
            "    requires: { bins: [curl, git,], }\n"
            "items:\n"
            "  - name: a\n"
            "    value: 2\n"
            "  - name: b\n"
            "---\n"
        )
        f = fm_parser.parse_frontmatter(text)["fields"]
        self.assertEqual(f["description"], "第一行普通描述 第二行继续说明")
        self.assertEqual(f["allowed-tools"], ["Read", "Bash"])
        self.assertEqual(f["metadata"]["openclaw"]["requires"]["bins"], ["curl", "git"])
        self.assertEqual(f["items"][0], {"name": "a", "value": 2})
        self.assertEqual(f["items"][1], {"name": "b"})

    def test_dates_stay_strings_and_crlf_normalized(self):
        text = "---\r\nmetadata:\r\n  date: 2026-08-04\r\n  flag: yes\r\n  ok: true\r\n---\r\n\r\n正文\r\n"
        parsed = fm_parser.parse_frontmatter(text)
        self.assertEqual(parsed["fields"]["metadata"], {"date": "2026-08-04", "flag": "yes", "ok": True})
        self.assertNotIn("\r", parsed["body"])

    @unittest.skipUnless(HAS_YAML, "当前解释器无 PyYAML，跳过外部差分对照（保留标准库自测）")
    def test_pyyaml_parity_on_corpus_and_local_skills(self):
        import datetime

        corpus = [
            "---\nname: a\ndescription: |\n  l1\n  l2\n\n  l4\nmetadata:\n  version: '1.0.0'\n---\n",
            "---\nname: b\ndescription: >-\n  p1\n  p2\n    ind\n  p3\n\n  end\n---\n",
            "---\nname: c\ndescription:\n  plain\n  continuation\nmetadata:\n  req:\n    bins:\n      - curl\n      - git\n---\n",
            "---\nname: d\nmetadata: {\n  a: '1', b: [x, y,],\n}\n---\n",
        ]
        for raw in corpus:
            lines = raw.replace("\r\n", "\n").split("\n")
            end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
            expected = yaml.safe_load("\n".join(lines[1:end]) + "\n")
            got = fm_parser.parse_frontmatter(raw)["fields"]
            self.assertEqual(got, expected, f"语料不一致：{raw!r}")

        local_root = Path.home() / ".agents" / "skills"
        if not local_root.is_dir():
            return
        compared = 0
        for p in sorted(local_root.glob("*/SKILL.md")):
            raw = p.read_bytes().decode("utf-8-sig", errors="replace")
            lines = raw.replace("\r\n", "\n").split("\n")
            if not lines or lines[0].strip() != "---":
                continue
            end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
            if end is None:
                continue
            fm_part = "\n".join(lines[1:end]) + "\n"
            try:
                yobj = yaml.safe_load(fm_part)
            except Exception:
                continue
            if not isinstance(yobj, dict):
                continue
            our = fm_parser.parse_frontmatter("\n".join(lines[: end + 1]) + "\n")["fields"]

            def norm(x):
                if isinstance(x, dict):
                    return {str(k): norm(v) for k, v in x.items()}
                if isinstance(x, list):
                    return [norm(i) for i in x]
                if isinstance(x, (datetime.date, datetime.datetime)):
                    return x.isoformat()
                # YAML 1.1 布尔（yes/no/on/off）与 YAML 1.2 字符串差异按类型忽略比较
                return x

            def strip_bool(x):
                if isinstance(x, dict):
                    return {k: strip_bool(v) for k, v in x.items()}
                if isinstance(x, list):
                    return [strip_bool(i) for i in x]
                return "<BOOL>" if isinstance(x, bool) else x

            self.assertEqual(strip_bool(norm(our)), strip_bool(norm(yobj)), f"真实文件 frontmatter 不一致：{p}")
            compared += 1
        self.assertGreater(compared, 100, "应至少对照 100 个真实技能")


class TestFrontmatterGate(CheckRunnerMixin):
    def test_spec_fields_and_name_dir(self):
        ok_dir = make_skill(self.tmp, "good-skill")
        rc, items = run_gate(ok_dir)
        self.assertEqual(rc, 0, items)

        bad = make_skill(self.tmp, "dir-name", extra_fm="")
        # 修改 name 使其与目录不同
        (bad / "SKILL.md").write_text((bad / "SKILL.md").read_text(encoding="utf-8").replace("name: dir-name", "name: other-name"), encoding="utf-8")
        rc, items = run_gate(bad)
        self.assertEqual(rc, 1)
        self.assertTrue(any("目录名" in x["msg"] for x in errors_of(items, "frontmatter")))

        for bad_name in ("Bad_Name", "-lead", "trail-", "double--dash", "a" * 65):
            d = make_skill(self.tmp / "cases", bad_name)
            (d / "SKILL.md").write_text((d / "SKILL.md").read_text(encoding="utf-8").replace(f"name: {bad_name}", f"name: {bad_name}"), encoding="utf-8")
            # 构造父目录名与非法 name 相同时不能通过 kebab 校验：直接放在同名非法目录下
            _, items2 = run_gate(d)
            self.assertTrue(errors_of(items2, "frontmatter"), f"非法 name 未拦截：{bad_name}")

    def test_profile_spec_vs_claude_code_fields(self):
        extra = 'argument-hint: "[arg]"\ncontext: fork\n'
        d = make_skill(self.tmp, "prof-skill", extra_fm=extra)
        _, items_spec = run_gate(d, profile="spec")
        self.assertGreaterEqual(len(errors_of(items_spec, "frontmatter")), 2)
        # claude-code 档允许 argument-hint/context: fork（仅 context 值非 fork 报错），这里 context 值合法
        rc, items_cc = run_gate(d, profile="claude-code")
        self.assertEqual(rc, 0, items_cc)

        bad_meta = make_skill(self.tmp, "meta-skill", extra_fm="metadata: not-a-map\n")
        _, items_meta = run_gate(bad_meta)
        self.assertTrue(any("metadata 必须是" in x["msg"] for x in errors_of(items_meta, "frontmatter")))

        non_str_meta = make_skill(self.tmp, "meta-num", extra_fm="metadata:\n  count: 3\n")
        _, items_num = run_gate(non_str_meta, profile="spec")
        self.assertTrue(any("不是字符串" in x["msg"] for x in errors_of(items_num, "frontmatter")))
        _, items_num_cc = run_gate(non_str_meta, profile="claude-code")
        self.assertFalse(errors_of(items_num_cc, "frontmatter"))

    def test_allowed_tools_string_and_broad_shell_warn(self):
        d_list = make_skill(self.tmp, "at-list", extra_fm="allowed-tools:\n  - Read\n")
        _, items_spec = run_gate(d_list, profile="spec")
        self.assertTrue(errors_of(items_spec, "frontmatter"))
        _, items_cc = run_gate(d_list, profile="claude-code")
        self.assertFalse(errors_of(items_cc, "frontmatter"))

        d_bash = make_skill(self.tmp, "at-bash", extra_fm='allowed-tools: "Bash Read"\n')
        _, items_bash = run_gate(d_bash, profile="spec")
        self.assertFalse(errors_of(items_bash))
        self.assertTrue(any("Shell" in x["msg"] and x["level"] == "WARN" for x in items_bash))

    def test_description_constraints_and_purity(self):
        long_d = make_skill(self.tmp, "desc-long", desc="a" * 1030)
        _, items = run_gate(long_d)
        self.assertTrue(errors_of(items, "frontmatter"))

        angle_d = make_skill(self.tmp, "desc-angle", desc="处理文档 <tag> 的测试技能")
        _, items = run_gate(angle_d)
        self.assertTrue(any("尖括号" in x["msg"] for x in errors_of(items, "frontmatter")))

        nbsp_d = make_skill(self.tmp, "desc-nbsp", desc="处理文档\u00a0格式的测试技能")
        _, items = run_gate(nbsp_d)
        self.assertTrue(any("NBSP" in x["msg"] for x in errors_of(items, "frontmatter")))

        ver_d = make_skill(self.tmp, "desc-ver", desc="v2.1 全新的测试演示技能说明")
        _, items = run_gate(ver_d)
        self.assertTrue(errors_of(items, "purity"))


class TestUniversalRules(CheckRunnerMixin):
    def test_budget_tokens_and_lines(self):
        # 600 行 x 每行约 14 个汉字 -> 估算 CJK tokens 约 8400，超过 5,000 tokens 预算（即使 universal 档也报 ERROR）
        many_lines = make_skill(self.tmp, "long-lines", body="\n".join(f"- 第 {i} 行用于验证正文预算的说明文字内容" for i in range(600)))
        _, items = run_gate(many_lines, policy="universal")
        self.assertFalse(errors_of(items, "budget"), "universal 档超 5000 tokens 为 WARN 而非 ERROR")
        self.assertTrue(any(x["level"] == "WARN" and "tokens" in x["msg"] for x in items))
        out_tok_wb = self.run_checks_inproc(many_lines, [check.check_budget], policy="workbench")
        self.assertTrue(errors_of(out_tok_wb, "budget"), "workbench 档超 5000 tokens 应报 ERROR")

        # 行数预算硬上限 500 行是 workbench 策略特有（universal 档只按官方建议告警），在进程内锁两侧断言
        d = make_skill(self.tmp, "lines-only", body="\n".join(f"{i}" for i in range(505)))
        out_wb = self.run_checks_inproc(d, [check.check_budget], policy="workbench")
        self.assertTrue(errors_of(out_wb, "budget"), "workbench 档超过 500 行应报 ERROR")
        out_un = self.run_checks_inproc(d, [check.check_budget], policy="universal")
        self.assertFalse(errors_of(out_un, "budget"), "universal 档超行数只告警不报 ERROR")

    def test_placeholder_gate_scans_even_fenced_and_keeps_plain_names(self):
        d = make_skill(self.tmp, "ph-skill", body="## 命令\n\n```bash\npython ${SKILL_DIR}/scripts/a.py\n```\n普通说明 `CLAUDE_SKILL_DIR` 与 `{技能目录}/scripts/a.sh`。\n")
        _, items = run_gate(d)
        ph = errors_of(items, "placeholder")
        self.assertEqual(len(ph), 1)
        self.assertIn("SKILL_DIR", ph[0]["msg"])

    def test_refs_existence_fence_tree_and_escape(self):
        body = (
            "## 引用\n\n"
            "- 真实脚本：`scripts/real.py`\n"
            "- 坏脚本引用：scripts/missing.py\n"
            "- 外链：[官网](https://example.com/scripts/fake.py)\n"
            "- 占位：`<技能目录>/scripts/xxx.py` 与 `{dir}/scripts/xxx.py`\n"
            "- 可选目录类别裸提及：`references/` 与 `assets/`\n\n"
            "```text\n这里举坏例子 scripts/also_missing.py 不应报错\n```\n\n"
            "| 目录树 |\n| --- |\n| ├── scripts/tree_missing.py |\n"
        )
        d = make_skill(self.tmp, "ref-skill", body=body)
        (d / "scripts").mkdir()
        (d / "scripts" / "real.py").write_text("print('ok')\n", encoding="utf-8")
        _, items = run_gate(d)
        ref_errs = errors_of(items, "refs")
        msgs = [x["msg"] for x in ref_errs]
        self.assertTrue(any("scripts/missing.py" in m for m in msgs), msgs)
        self.assertFalse(any("real.py" in m for m in msgs))
        self.assertFalse(any("also_missing" in m or "tree_missing" in m for m in msgs), msgs)
        self.assertFalse(any("references" in m or "assets" in m for m in msgs), msgs)

        # 逃逸出包根（即使是存在的文件也不允许）
        outside = self.tmp / "outside.md"
        outside.write_text("external", encoding="utf-8")
        d2 = make_skill(self.tmp / "pack", "esc-skill", body="见 ../outside.md 或 [link](../outside.md)\n")
        _, items2 = run_gate(d2)
        self.assertTrue(any("逃逸" in x["msg"] for x in errors_of(items2, "refs")), items2)

    def test_hygiene_ps1_ascii_and_code_emoji_and_cache(self):
        d = make_skill(self.tmp, "hyg-skill")
        (d / "scripts").mkdir()
        ps1 = d / "scripts" / "bad.ps1"
        ps1.write_bytes("# 中文注释\nWrite-Output 'hi'\n".encode("utf-8"))
        py = d / "scripts" / "bad.py"
        py.write_text('print("ok")\nX = "' + chr(0x2713) + '"\n', encoding="utf-8")
        (d / "scripts" / "__pycache__").mkdir()
        _, items = run_gate(d)
        self.assertTrue(errors_of(items, "hygiene"))
        self.assertTrue(errors_of(items, "code-emoji"))

        ps1.write_bytes(b"Write-Output 'hi'\n")
        py.write_text('print("ok")\nX = "PASS"\n', encoding="utf-8")
        # universal 档缓存仅 WARN，清除后完全干净
        import shutil
        shutil.rmtree(d / "scripts" / "__pycache__")
        _, clean_items = run_gate(d)
        self.assertFalse(errors_of(clean_items))

    def test_cli_warn_vs_strict_and_json_purity(self):
        d = make_skill(self.tmp, "cli-skill")
        (d / "SKILL.md").write_text("no frontmatter at all\n", encoding="utf-8")
        rc_warn, items_warn = run_gate(d, level="warn")
        self.assertEqual(rc_warn, 0)
        self.assertTrue(errors_of(items_warn))
        rc_strict, _ = run_gate(d, level="strict")
        self.assertEqual(rc_strict, 1)


class TestWorkbenchPolicy(CheckRunnerMixin):
    def _make_min_workbench(self) -> Path:
        root = self.tmp / "wb"
        root.mkdir(parents=True, exist_ok=True)
        (root / "flows").mkdir()
        (root / "subskills" / "skill-review" / "references").mkdir(parents=True)
        desc = "用于测试的工作台技能说明，包含测试触发词。当用户测试工作台规则时使用。"
        (root / "SKILL.md").write_text(
            f'---\nname: wb\ndescription: {desc}\nmetadata:\n  version: "6.0.0"\n---\n\n# wb\n\n1. 执行步骤。\n',
            encoding="utf-8", newline="\n",
        )
        (root / "CHANGELOG.md").write_text("# Changelog\n\n## [6.0.0] - 2026-12-31\n\n- init\n", encoding="utf-8")
        (root / "subskills" / "skill-review" / "references" / "security.md").write_text(
            "# 安全规则\n\n- SAFE：无风险。\n- WARNING：注意。\n- DANGER：高危。\n- BLOCK：阻断。\n", encoding="utf-8"
        )
        (root / "evals").mkdir()
        (root / "evals" / "evals.json").write_text(json.dumps({
            "skill_name": "wb",
            "evals": [{"id": 1, "prompt": "测试任务", "expected_output": "输出结果", "expectations": ["包含结果字段"]}],
        }, ensure_ascii=False), encoding="utf-8")
        (root / "evals" / "trigger_evals.json").write_text(json.dumps([
            {"query": "正向问题", "should_trigger": True},
            {"query": "反向问题", "should_trigger": False},
        ], ensure_ascii=False), encoding="utf-8")
        return root

    def test_full_minimal_workbench_passes_then_detects_each_rule(self):
        root = self._make_min_workbench()
        rc, items = run_gate(root, policy="workbench")
        self.assertEqual(rc, 0, items)
        rc_auto, _ = run_gate(root, policy="auto")
        self.assertEqual(rc_auto, 0, "policy auto 应识别 flows+subskills 为 workbench")

        # 1) CHANGELOG 版本不一致
        (root / "CHANGELOG.md").write_text("# Changelog\n\n## [5.0.0] - 2026-01-01\n", encoding="utf-8")
        _, it = run_gate(root, policy="workbench")
        self.assertTrue(errors_of(it, "version"))
        (root / "CHANGELOG.md").write_text("# Changelog\n\n## [6.0.0] - 2026-12-31\n", encoding="utf-8")

        # 2) 子技能声明 version 报错
        sub = make_skill(root / "subskills", "child-skill", extra_fm='metadata:\n  version: "1.0.0"\n')
        _, it2 = run_gate(root, policy="workbench")
        self.assertTrue(any("子技能 SKILL.md 不单独声明" in x["msg"] for x in errors_of(it2, "version")))
        import shutil
        shutil.rmtree(sub)

        # 3) 废弃评分口径与安全字母评级
        doc = root / "knowledge-test.md"
        doc.write_text("正常正文要求 10 个维度打分。\n安全审查结论 >= B 才放行。\n", encoding="utf-8")
        out = self.run_checks_inproc(root, [check.check_consistency], policy="workbench")
        self.assertTrue(errors_of(out, "consistency"))
        # 反语境豁免：否定/反例提及不报，但混合句只豁免局部
        doc.write_text("禁止写 10 个维度；安全评级不得写 >= B。\n", encoding="utf-8")
        out_neg = self.run_checks_inproc(root, [check.check_consistency], policy="workbench")
        self.assertFalse(errors_of(out_neg, "consistency"), out_neg)

        # 4) A/B 区间一致性
        doc.write_text("等级 A=80-100，B：70-89\n", encoding="utf-8")
        out_ab = self.run_checks_inproc(root, [check.check_consistency], policy="workbench")
        self.assertGreaterEqual(len(errors_of(out_ab, "consistency")), 2)
        doc.write_text("等级 A（90-100），B：75-89\n| 75-89 | B |\n", encoding="utf-8")
        out_ab_ok = self.run_checks_inproc(root, [check.check_consistency], policy="workbench")
        self.assertFalse(errors_of(out_ab_ok, "consistency"), out_ab_ok)

        # 5) SAFE 唯一定义
        doc.write_text("- SAFE：第二个定义\n", encoding="utf-8")
        out_sec = self.run_checks_inproc(root, [check.check_consistency], policy="workbench")
        self.assertTrue(any("SAFE 评级定义应只出现" in x["msg"] for x in errors_of(out_sec, "consistency")))
        doc.unlink()

    def test_official_evals_schema_rules(self):
        root = self._make_min_workbench()
        ev_p = root / "evals" / "evals.json"
        bad_cases = [
            {"skill_name": "wb", "version": "1.0.0", "evals": [{"id": 1, "prompt": "p", "expected_output": "o", "expectations": ["e"]}]},
            {"skill_name": "wb", "evals": [{"id": 1, "prompt": "p", "expected_output": "o", "assertions": ["e"]}]},
            {"skill_name": "wb", "evals": [{"id": "1", "prompt": "p", "expected_output": "o", "expectations": ["e"]}]},
            {"skill_name": "wb", "evals": [
                {"id": 1, "prompt": "p", "expected_output": "o", "expectations": ["e"]},
                {"id": 1, "prompt": "p2", "expected_output": "o2", "expectations": ["e2"]},
            ]},
            {"skill_name": "wb", "evals": [{"id": 1, "prompt": "p", "expected_output": "o", "expectations": ["e"], "files": ["missing.txt"]}]},
        ]
        for bc in bad_cases:
            ev_p.write_text(json.dumps(bc, ensure_ascii=False), encoding="utf-8")
            _, items = run_gate(root, policy="workbench")
            self.assertTrue(errors_of(items, "evals"), f"坏 evals 未被拦截：{bc}")

        # trigger_evals 冲突与全正例
        (root / "evals" / "trigger_evals.json").write_text(json.dumps([
            {"query": "同一个问题", "should_trigger": True},
            {"query": "同一个问题", "should_trigger": False},
        ], ensure_ascii=False), encoding="utf-8")
        _, it_trig = run_gate(root, policy="workbench")
        self.assertTrue(errors_of(it_trig, "evals"))

        # 遗留冲突 test-cases.json
        legacy = root / "subskills" / "child" / "evals"
        legacy.mkdir(parents=True)
        (legacy / "test-cases.json").write_text("[]", encoding="utf-8")
        _, it_leg = run_gate(root, policy="workbench")
        self.assertTrue(any("test-cases.json" in x["msg"] for x in errors_of(it_leg, "evals")))


class TestSelfPackage(CheckRunnerMixin):
    def test_real_package_passes_strict_workbench(self):
        rc, items = run_gate(ROOT, policy="auto")
        self.assertEqual(rc, 0, f"本工作台自身未通过严格门禁：{items}")
        self.assertEqual(len(errors_of(items)), 0)
        warns = [x for x in items if x["level"] == "WARN"]
        self.assertEqual(warns, [], f"本工作台自身应无 WARN：{warns}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
