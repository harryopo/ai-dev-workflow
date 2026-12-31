#!/usr/bin/env python3
"""scripts/、tools/、gates/ 工具的端到端与单元回归测试（纯标准库 unittest，零第三方依赖）。

运行方式：
  python -B tests/test_scripts.py
  pytest tests/test_scripts.py -p no:cacheprovider

所有会写盘的测试都在 tempfile.TemporaryDirectory 隔离目录中执行，绝不触碰真实安装位或用户源码。
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import zipfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

PKG = Path(__file__).resolve().parent.parent
for sub in ("scripts", "tools", "gates"):
    p = str(PKG / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import _skill_common as sc
import release_clean
import deploy_skill
import source_cleanup as sclean
import skill_search
import catalog_audit
import ratchet


def write_text(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def make_valid_skill(root: Path, name: str = "demo-skill", desc: str | None = None, version: str | None = None) -> Path:
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    if desc is None:
        desc = "演示技能用于自动化测试，将输入文本转换为大写形式。当用户要求转换测试字符串时使用。Use when converting demo strings."
    ver_line = f'metadata:\n  version: "{version}"\n' if version else ""
    write_text(
        d / "SKILL.md",
        f"---\nname: {name}\ndescription: {desc}\n{ver_line}---\n\n# {name}\n\n1. 读取输入。\n2. 输出结果。\n",
    )
    return d


def run_cli(script_rel: str, *args, cwd: Path | None = None, extra_env: dict | None = None):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    if extra_env:
        env.update(extra_env)
    cmd = [sys.executable, "-B", str(PKG / script_rel)] + [str(a) for a in args]
    return subprocess.run(
        cmd, cwd=str(cwd or PKG), capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=env, timeout=120,
    )


class TempBase(unittest.TestCase):
    def setUp(self):
        self.tmp_ctx = tempfile.TemporaryDirectory(prefix="sw-scripts-test-")
        self.tmp = Path(self.tmp_ctx.name)
        self.addCleanup(self.tmp_ctx.cleanup)


class TestReleaseClean(TempBase):
    def test_manifest_exclusions_and_source_untouched(self):
        src = make_valid_skill(self.tmp, "clean-src", version="1.0.0")
        write_text(src / "CHANGELOG.md", "# Changelog\n\n## [1.0.0]\n- init\n")
        write_text(src / ".dev-memory.md", "dev secret notes\n")
        write_text(src / "scripts" / "__pycache__" / "x.pyc", "cache")
        write_text(src / "notes.md.bak", "backup")
        write_text(src / "guide.md", "version:\n  nested: keep-me\n")
        write_text(src / "SKILL.md", (src / "SKILL.md").read_text(encoding="utf-8") + "\n```yaml\nversion: 1.2.3\n```\n")
        (src / "evals").mkdir()
        write_text(src / "evals" / "evals.json", '{"skill_name":"clean-src","evals":[{"id":1,"prompt":"p","expected_output":"o","expectations":["e"]}]}')

        before = {p.relative_to(src).as_posix(): p.read_bytes() for p in src.rglob("*") if p.is_file()}

        # 清单排除验证
        manifest = sc.build_export_manifest(src)
        self.assertIn("CHANGELOG.md", manifest)
        self.assertIn("guide.md", manifest)
        self.assertNotIn(".dev-memory.md", manifest)
        self.assertNotIn("notes.md.bak", manifest)
        self.assertFalse(any("__pycache__" in k for k in manifest))

        m_nocl = sc.build_export_manifest(src, include_changelog=False)
        self.assertNotIn("CHANGELOG.md", m_nocl)

        # 子技能闭包导出测试
        wb = self.tmp / "wb_src"
        (wb / "flows").mkdir(parents=True)
        sub = make_valid_skill(wb / "subskills", "skill-demo")
        write_text(sub / "SKILL.md", (sub / "SKILL.md").read_text(encoding="utf-8") + "\n参考 `rubric/rubric-a.md`。\n")
        write_text(wb / "rubric" / "rubric-a.md", "评分规则引用 `knowledge/spec-extra.md`。\n")
        write_text(wb / "knowledge" / "spec-extra.md", "额外规范内容。\n")
        sub_manifest = sc.build_export_manifest(wb, subskill="skill-demo")
        self.assertIn("SKILL.md", sub_manifest)
        self.assertIn("rubric/rubric-a.md", sub_manifest)
        self.assertIn("knowledge/spec-extra.md", sub_manifest, "闭包应收集二级传递引用")

        # CLI 导出与归档
        export_dir = self.tmp / "out" / "clean-export"
        rc = release_clean.main(["--source", str(src), "--export", str(export_dir)])
        self.assertEqual(rc, 0)
        self.assertTrue((export_dir / "SKILL.md").is_file())
        self.assertFalse((export_dir / ".dev-memory.md").exists())
        # 门禁把 export 目录列为检查目录后会产生缓存吗？验证源目录完全未变：
        after = {p.relative_to(src).as_posix(): p.read_bytes() for p in src.rglob("*") if p.is_file()}
        self.assertEqual(before, after, "非破坏式导出不得改变源目录任何字节或新增/删除文件")
        self.assertIn("version: 1.2.3", (export_dir / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("nested: keep-me", (export_dir / "guide.md").read_text(encoding="utf-8"))

        # 归档默认排除导出根 evals/，保留 CHANGELOG；加 --keep-evals 可带
        arc = self.tmp / "out" / "clean-skill.skill"
        rc_arc = release_clean.main(["--source", str(src), "--archive", str(arc)])
        self.assertEqual(rc_arc, 0)
        with zipfile.ZipFile(arc) as zf:
            names = zf.namelist()
        self.assertIn("clean-src/SKILL.md", names)
        self.assertIn("clean-src/CHANGELOG.md", names)
        self.assertFalse(any(n.startswith("clean-src/evals/") for n in names))
        self.assertFalse(any(".dev-memory.md" in n for n in names))

        arc2 = self.tmp / "out" / "clean-with-evals.zip"
        rc_arc2 = release_clean.main(["--source", str(src), "--archive", str(arc2), "--keep-evals", "--no-changelog"])
        self.assertEqual(rc_arc2, 0)
        with zipfile.ZipFile(arc2) as zf:
            names2 = zf.namelist()
        self.assertIn("clean-src/evals/evals.json", names2)
        self.assertNotIn("clean-src/CHANGELOG.md", names2)

    def test_refuses_in_place_and_inner_export_and_backup_on_force(self):
        src = make_valid_skill(self.tmp, "no-inplace")
        rc_same = release_clean.main(["--source", str(src), "--export", str(src)])
        self.assertEqual(rc_same, 1)
        rc_inner = release_clean.main(["--source", str(src), "--export", str(src / "dist")])
        self.assertEqual(rc_inner, 1)
        self.assertFalse((src / "dist").exists())

        dest = self.tmp / "existing"
        write_text(dest / "old.txt", "old-version-content")
        rc_no_force = release_clean.main(["--source", str(src), "--export", str(dest)])
        self.assertEqual(rc_no_force, 1, "目标已存在且未加 --force 应拒绝")
        rc_force = release_clean.main(["--source", str(src), "--export", str(dest), "--force"])
        self.assertEqual(rc_force, 0)
        self.assertFalse((dest / "old.txt").exists(), "新目录不应残留旧文件")
        backups = list(dest.parent.glob(f".{dest.name}.prev-*"))
        self.assertTrue(backups and (backups[0] / "old.txt").is_file(), "覆盖前必须保留旧目录备份")

    def test_archive_top_dir_uses_frontmatter_name_not_folder_name(self):
        # 源文件夹名与 frontmatter name 不一致时（如 git clone 目录），归档顶层目录仍必须等于 name
        parent = self.tmp / "cloned"
        parent.mkdir()
        src = make_valid_skill(parent, "real-skill-name")
        renamed = parent / "cloned-repo-folder"
        src.rename(renamed)
        arc = self.tmp / "out" / "named-archive.skill"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            rc = release_clean.main(["--source", str(renamed), "--archive", str(arc)])
        self.assertEqual(rc, 0)
        with zipfile.ZipFile(arc) as zf:
            names = zf.namelist()
        self.assertTrue(names, "归档不能为空")
        self.assertTrue(all(n.startswith("real-skill-name/") for n in names), f"归档顶层目录应等于 frontmatter name，实际：{names[:3]}")
        self.assertIn("real-skill-name/SKILL.md", names)

    def test_subskill_standalone_closure_scripts_run_inside_export(self):
        # 锁定闭包契约：凡收进独立子包的脚本（release_clean / pipeline / check）在子包内部必须真能运行
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        for sub in ("skill-dev", "skill-review"):
            dst = self.tmp / "standalone" / sub
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc = release_clean.main(["--source", str(PKG), "--subskill", sub, "--export", str(dst)])
            self.assertEqual(rc, 0, f"{sub} 子包导出失败")

            self.assertTrue((dst / "gates" / "fm_parser.py").is_file(), "子包缺 gates/fm_parser.py（_skill_common 运行依赖）")
            self.assertTrue((dst / "gates" / "check.py").is_file(), "子包缺 gates/check.py（发布门禁依赖）")
            self.assertTrue((dst / "scripts" / "_skill_common.py").is_file(), "子包缺 scripts/_skill_common.py")

            # 子包内部的 release_clean.py 自检查与打包必须真实可跑
            r_chk = subprocess.run(
                [sys.executable, "-B", str(dst / "scripts" / "release_clean.py"), "--source", str(dst), "--check"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120,
            )
            self.assertEqual(r_chk.returncode, 0, f"{sub} 子包内 release_clean --check 失败：{r_chk.stderr[-400:]}\n{r_chk.stdout[-400:]}")

            arc = self.tmp / f"{sub}.skill"
            r_arc = subprocess.run(
                [sys.executable, "-B", str(dst / "scripts" / "release_clean.py"), "--source", str(dst), "--archive", str(arc)],
                capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120,
            )
            self.assertEqual(r_arc.returncode, 0, f"{sub} 子包内打包归档失败：{r_arc.stderr[-400:]}")
            with zipfile.ZipFile(arc) as zf:
                self.assertIn(f"{sub}/SKILL.md", zf.namelist())

            # 子包自带的门禁脚本独立运行（--export-target 依赖 _skill_common，也一并测）
            r_gate = subprocess.run(
                [sys.executable, "-B", str(dst / "gates" / "check.py"), str(dst), "--profile", "spec", "--policy", "universal", "--level", "strict", "--json"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120,
            )
            self.assertEqual(r_gate.returncode, 0, f"{sub} 子包内自带 check.py 报错：{r_gate.stderr[-400:]}\n{r_gate.stdout[-600:]}")

            # 若闭包含有 pipeline.py 与 security_scan.py，则它们在独立子包内自检也必须通过
            if (dst / "scripts" / "pipeline.py").is_file():
                r_pipe = subprocess.run(
                    [sys.executable, "-B", str(dst / "scripts" / "pipeline.py"), "inspect", str(dst), "--no-external", "--json"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120,
                )
                self.assertEqual(r_pipe.returncode, 0, f"{sub} 子包内 pipeline inspect 报错：{r_pipe.stderr[-400:]}\n{r_pipe.stdout[-600:]}")
                prep = json.loads(r_pipe.stdout)
                self.assertEqual(prep["verdict"], "pass")
                self.assertEqual(prep["safety_label"], "SAFE")



class TestDeploySkill(TempBase):
    def test_dry_run_apply_atomic_replace_and_rollback(self):
        src = make_valid_skill(self.tmp, "deploy-demo", version="1.0.0")
        write_text(src / "scripts" / "run.py", "print('v1')\n")
        write_text(src / "scripts" / "__pycache__" / "run.cpython-313.pyc", "x")
        write_text(src / "evals" / "evals.json", '{"skill_name":"deploy-demo","evals":[{"id":1,"prompt":"测试输入","expected_output":"预期输出","expectations":["包含预期输出"]}]}')

        skills_parent = self.tmp / "host" / "skills"
        skills_parent.mkdir(parents=True)

        # 1) 先验证：坏 evals 即使后续会被剥离，也不能蒙混过部署前门禁
        write_text(src / "evals" / "evals.json", '{"skill_name":"deploy-demo","evals":[]}')
        p_bad_ev = run_cli("scripts/deploy_skill.py", "--source", src, "--target-dir", skills_parent)
        self.assertEqual(p_bad_ev.returncode, 1, "损坏的 evals 在门禁阶段就应被拦截，不能因为后续会排除而漏检")
        write_text(src / "evals" / "evals.json", '{"skill_name":"deploy-demo","evals":[{"id":1,"prompt":"测试输入","expected_output":"预期输出","expectations":["包含预期输出"]}]}')

        # 2) 默认 dry-run 不写目标
        p_dry = run_cli("scripts/deploy_skill.py", "--source", src, "--target-dir", skills_parent, "--json")
        self.assertEqual(p_dry.returncode, 0, p_dry.stderr)
        j_dry = json.loads(p_dry.stdout)
        self.assertFalse(j_dry["apply"])
        self.assertFalse((skills_parent / "deploy-demo").exists())

        # 3) --apply 首次部署
        p1 = run_cli("scripts/deploy_skill.py", "--source", src, "--target-dir", skills_parent, "--apply")
        self.assertEqual(p1.returncode, 0, p1.stderr + p1.stdout)
        dest = skills_parent / "deploy-demo"
        self.assertTrue((dest / "SKILL.md").is_file())
        self.assertTrue((dest / "scripts" / "run.py").is_file())
        self.assertFalse((dest / "scripts" / "__pycache__").exists())
        self.assertFalse((dest / "evals").exists(), "部署默认应排除根目录 evals")

        # 3) 模拟已存在部署位的二次同步：先放入旧残留文件与 v1 内容，再发 v2，验证不嵌套且无残留
        write_text(dest / "stale.txt", "stale")
        write_text(src / "scripts" / "run.py", "print('v2')\n")
        p2 = run_cli("scripts/deploy_skill.py", "--source", src, "--target-dir", skills_parent, "--apply")
        self.assertEqual(p2.returncode, 0, p2.stderr + p2.stdout)
        self.assertFalse((dest / "deploy-demo").exists(), "禁止出现双层嵌套目录")
        self.assertFalse((dest / "stale.txt").exists(), "已删除的旧文件不应残留")
        self.assertIn("v2", (dest / "scripts" / "run.py").read_text(encoding="utf-8"))

        # 备份在 skills 父目录之外
        backup_root = skills_parent.parent / ".skill-workspace-backup"
        backups = list(backup_root.glob("deploy-demo-*"))
        self.assertTrue(backups, "应存在包外备份目录")
        self.assertIn("v1", (backups[-1] / "scripts" / "run.py").read_text(encoding="utf-8"))
        self.assertTrue((backups[-1] / "stale.txt").is_file(), "备份应完整保存旧目录内容")

        # 4) 从备份恢复（先 dry-run 后 apply）
        pr_dry = run_cli("scripts/deploy_skill.py", "--target-dir", skills_parent, "--restore-backup", backups[-1])
        self.assertEqual(pr_dry.returncode, 0)
        self.assertIn("v2", (dest / "scripts" / "run.py").read_text(encoding="utf-8"))
        pr = run_cli("scripts/deploy_skill.py", "--target-dir", skills_parent, "--restore-backup", backups[-1], "--apply")
        self.assertEqual(pr.returncode, 0, pr.stderr + pr.stdout)
        self.assertIn("v1", (dest / "scripts" / "run.py").read_text(encoding="utf-8"))

    def test_deploy_rejects_relationship_overlap_and_symlink_dest(self):
        src = make_valid_skill(self.tmp, "rel-demo")
        # 目标父目录在源内部 -> 拒绝
        rc_inner = deploy_skill.main(["--source", str(src), "--target-dir", str(src / "skills")])
        self.assertEqual(rc_inner, 1)

        # 符号链接目标拒绝覆盖（无权限创建链接时跳过该子断言）
        real_target = self.tmp / "real-target"
        write_text(real_target / "SKILL.md", "real")
        link = self.tmp / "links" / "rel-demo"
        link.parent.mkdir(parents=True)
        link_created = False
        try:
            os.symlink(str(real_target), str(link), target_is_directory=True)
        except (OSError, NotImplementedError):
            pass
        # 部分沙箱环境 os.symlink 会已建好条目后再抛错，故以磁盘真实状态为准
        if not os.path.lexists(str(link)) and os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(real_target)], capture_output=True, text=True)
        link_created = os.path.lexists(str(link)) and sc.is_reparse_point(link)
        if not link_created:
            self.skipTest("当前环境无法创建符号链接或 Junction")
        try:
            rc_link = deploy_skill.main(["--source", str(src), "--target-dir", str(link.parent), "--apply"])
            self.assertEqual(rc_link, 1, "目标是符号链接/Junction 时必须拒绝覆盖")
            self.assertEqual((real_target / "SKILL.md").read_text(encoding="utf-8"), "real")
            # source_cleanup 遍历根目录子项时跳过 Junction
            self.assertFalse(any(p.name == link.name for p in sclean.iter_root_children(link.parent)))
        finally:
            # 只移除 Junction/链接条目本身（os.rmdir 不跟随到目标目录内容），保证测试清理安全
            if os.path.lexists(str(link)) and sc.is_reparse_point(link):
                os.rmdir(str(link))
        self.assertTrue((real_target / "SKILL.md").is_file(), "清理链接条目后目标原目录必须完好")

    def test_tools_export_guard(self):
        p_bad = run_cli("tools/export.py", "--apply", cwd=self.tmp)
        self.assertEqual(p_bad.returncode, 2, "tools/export.py 无目标却 --apply 必须拒绝")
        src = PKG
        p_dry = run_cli("tools/export.py", "--source", src, "--target-dir", self.tmp / "skills_preview", "--json")
        self.assertEqual(p_dry.returncode, 0, p_dry.stderr + p_dry.stdout)
        self.assertFalse((self.tmp / "skills_preview" / "skill-workspace").exists())


class TestSourceCleanup(TempBase):
    def _make_managed_dir(self, root: Path, name: str = "repo-one") -> Path:
        root.mkdir(parents=True, exist_ok=True)
        d = root / name
        d.mkdir()
        write_text(d / "README.md", "开源仓库临时克隆内容" * 200)
        proc = run_cli("scripts/source_cleanup.py", "register", "--root", root, "--name", name, "--url", "https://example.com/repo.git")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return d

    def test_full_lifecycle_and_staged_epoch_cooldown_bug_regression(self):
        root = self.tmp / "managed_sources"
        d = self._make_managed_dir(root, "repo-one")
        marker = d / sclean.MARKER_FILE
        raw0 = marker.read_bytes()
        self.assertFalse(raw0.startswith(b"\xef\xbb\xbf"), "marker 必须 UTF-8 无 BOM")
        self.assertNotIn(b"\r\n", raw0, "marker 换行必须为 LF")

        # release 只改标记不移动文件
        p_rel = run_cli("scripts/source_cleanup.py", "release", "repo-one", "--root", root)
        self.assertEqual(p_rel.returncode, 0, p_rel.stderr)
        self.assertTrue(d.is_dir())
        self.assertEqual(sclean.read_marker_fields(d)["status"], "releasable")

        # auto 移入 .trash，记录 staged_epoch
        p_auto = run_cli("scripts/source_cleanup.py", "auto", "--root", root)
        self.assertEqual(p_auto.returncode, 0, p_auto.stderr)
        self.assertFalse(d.exists())
        trash_items = [p for p in (root / ".trash").iterdir() if p.is_dir()]
        self.assertEqual(len(trash_items), 1)
        staged = trash_items[0]
        fields = sclean.read_marker_fields(staged)
        self.assertEqual(fields["status"], "staged")
        self.assertTrue(fields.get("staged_epoch", "").isdigit())

        # 核心回归测试（旧 PS1 的致命 bug）：目录 mtime 被人改成 30 天前，但刚暂存 1 秒，绝不可被 purge 删除！
        old_time = time.time() - 30 * 86400
        os.utime(staged, (old_time, old_time))
        p_purge_yes = run_cli("scripts/source_cleanup.py", "purge", "--root", root, "--yes", "--older-than", "7")
        self.assertEqual(p_purge_yes.returncode, 0, p_purge_yes.stderr)
        self.assertTrue(staged.exists(), "staged_epoch 未满冷静期时，即使目录 mtime 很旧也不能被 purge --yes 删除")

        # purge --json 在冷静期未满时输出纯 JSON
        p_json = run_cli("scripts/source_cleanup.py", "purge", "--root", root, "--json")
        self.assertEqual(p_json.returncode, 0)
        j = json.loads(p_json.stdout)
        self.assertTrue(j["dry_run"])
        self.assertEqual(j["candidate_count"], 0)

        # restore 回到原名并恢复 in-use，清除 staged_epoch
        staged_name = staged.name
        p_rest = run_cli("scripts/source_cleanup.py", "restore", staged_name, "--root", root)
        self.assertEqual(p_rest.returncode, 0, p_rest.stderr)
        self.assertTrue(d.exists())
        f_rest = sclean.read_marker_fields(d)
        self.assertEqual(f_rest["status"], "in-use")
        self.assertNotIn("staged_epoch", f_rest)

        # 再 release -> stage -> 手动把 staged_epoch 改到 30 天前 -> purge 无 --yes 不删，有 --yes 删除且释放字节数 > 0
        run_cli("scripts/source_cleanup.py", "release", "repo-one", "--root", root)
        p_st2 = run_cli("scripts/source_cleanup.py", "stage", "repo-one", "--root", root)
        self.assertEqual(p_st2.returncode, 0, p_st2.stderr)
        staged2 = next(p for p in (root / ".trash").iterdir() if p.is_dir())
        sclean.update_marker_fields(staged2, {"staged_epoch": str(int(time.time()) - 30 * 86400)})

        p_preview = run_cli("scripts/source_cleanup.py", "purge", "--root", root, "--older-than", "7")
        self.assertEqual(p_preview.returncode, 0)
        self.assertTrue(staged2.exists(), "不带 --yes 的 purge 只能预览不能真删")

        p_del = run_cli("scripts/source_cleanup.py", "purge", "--root", root, "--older-than", "7", "--yes", "--json")
        self.assertEqual(p_del.returncode, 0, p_del.stderr)
        jd = json.loads(p_del.stdout)
        self.assertEqual(jd["deleted"], 1)
        self.assertGreater(jd["freed_bytes"], 1000, "freed_bytes 必须先统计再删，不能恒为 0")
        self.assertFalse(staged2.exists())

    def test_unmanaged_trash_dirs_untouched_and_root_guards(self):
        root = self.tmp / "managed"
        root.mkdir()
        # .trash 下无标记目录永不删除
        unmanaged = root / ".trash" / "random-folder"
        write_text(unmanaged / "keep.txt", "do not touch")
        p = run_cli("scripts/source_cleanup.py", "purge", "--root", root, "--yes", "--older-than", "0")
        self.assertEqual(p.returncode, 0)
        self.assertTrue((unmanaged / "keep.txt").is_file())

        # 空 trash + --json 依然纯 JSON
        shutil.rmtree(root / ".trash")
        pe = run_cli("scripts/source_cleanup.py", "purge", "--root", root, "--json")
        self.assertEqual(pe.returncode, 0)
        self.assertEqual(json.loads(pe.stdout)["candidate_count"], 0)

        # in-use 非交互环境不加 --yes 拒绝移动（不挂起等输入）
        inuse = self._make_managed_dir(root, "inuse-item")
        ps = run_cli("scripts/source_cleanup.py", "stage", "inuse-item", "--root", root)
        self.assertNotEqual(ps.returncode, 0)
        self.assertTrue(inuse.exists(), "非交互未加 --yes 时不得移动 in-use 目录")

        # 路径护栏：home、盘符根、cwd 本身、git 根、SKILL 根全部拒绝
        with self.assertRaises(sc.SkillError):
            sclean.canonical_root(str(Path.home()))
        with self.assertRaises(sc.SkillError):
            sclean.canonical_root(Path(root.anchor).as_posix())
        with self.assertRaises(sc.SkillError):
            sclean.canonical_root(str(Path.cwd()))
        git_root = self.tmp / "git-repo"
        (git_root / ".git").mkdir(parents=True)
        with self.assertRaises(sc.SkillError):
            sclean.canonical_root(str(git_root))
        skill_root = self.tmp / "skill-root"
        write_text(skill_root / "SKILL.md", "---\nname: x\n---\n")
        with self.assertRaises(sc.SkillError):
            sclean.canonical_root(str(skill_root))

        for bad_name in ("..", "a/b", ".hidden", "CON", "NUL", "COM1"):
            with self.assertRaises(sc.SkillError, msg=bad_name):
                sclean.assert_safe_name(bad_name)

    def test_powershell_wrappers_ps51_and_pwsh(self):
        ps1 = PKG / "scripts" / "source-cleanup.ps1"
        raw_ps1 = ps1.read_bytes()
        self.assertTrue(all(b < 128 for b in raw_ps1), ".ps1 包装必须纯 ASCII（含无 BOM）")
        self.assertFalse(raw_ps1.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"\n", raw_ps1)

        shells = []
        ps5 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        if ps5.is_file():
            shells.append(str(ps5))
        pwsh = shutil.which("pwsh")
        if pwsh:
            shells.append(pwsh)
        if not shells:
            self.skipTest("未找到 PowerShell 解释器")

        root = self.tmp / "ps_sources"
        d = self._make_managed_dir(root, "ps-item")

        for shell in shells:
            with self.subTest(shell=shell):
                def run_ps(*ps_args):
                    return subprocess.run(
                        [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1)] + list(ps_args),
                        capture_output=True, text=True, encoding="utf-8", errors="replace",
                        stdin=subprocess.DEVNULL, timeout=60,
                    )

                r1 = run_ps("-Command", "release", "-Target", "ps-item", "-Root", str(root))
                self.assertEqual(r1.returncode, 0, r1.stderr + r1.stdout)
                r2 = run_ps("-Command", "auto", "-Root", str(root))
                self.assertEqual(r2.returncode, 0, r2.stderr + r2.stdout)
                trash_item = next(p for p in (root / ".trash").iterdir() if p.is_dir())
                # PS5.1 操作后 marker 仍必须无 BOM、无 CRLF
                mbytes = (trash_item / sclean.MARKER_FILE).read_bytes()
                self.assertFalse(mbytes.startswith(b"\xef\xbb\xbf"))
                self.assertNotIn(b"\r\n", mbytes)
                r3 = run_ps("-Command", "purge", "-Root", str(root), "-DryRun", "-Json")
                self.assertEqual(r3.returncode, 0, r3.stderr + r3.stdout)
                self.assertEqual(json.loads(r3.stdout)["candidate_count"], 0)
                r4 = run_ps("-Command", "restore", "-Target", trash_item.name, "-Root", str(root))
                self.assertEqual(r4.returncode, 0, r4.stderr + r4.stdout)
                self.assertTrue(d.exists())

    def test_git_bash_wrappers(self):
        candidates = [Path(r"C:\Program Files\Git\bin\bash.exe"), Path(r"C:\Program Files (x86)\Git\bin\bash.exe")]
        bash_path = next((str(p) for p in candidates if p.is_file()), None)
        if not bash_path:
            self.skipTest("未找到 Git Bash")

        for sh_rel in ("scripts/source-cleanup.sh", "scripts/release-clean.sh", "tools/export.sh"):
            raw = (PKG / sh_rel).read_bytes()
            self.assertNotIn(b"\r\n", raw, f"{sh_rel} 必须为 LF 换行")

        root = self.tmp / "sh_sources"
        self._make_managed_dir(root, "sh-item")
        p_list = subprocess.run(
            [bash_path, str((PKG / "scripts" / "source-cleanup.sh").as_posix()), "list", "--root", root.as_posix()],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        self.assertEqual(p_list.returncode, 0, p_list.stderr + p_list.stdout)
        p_chk = subprocess.run(
            [bash_path, str((PKG / "scripts" / "release-clean.sh").as_posix()), "--source", PKG.as_posix(), "--check"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
        )
        self.assertEqual(p_chk.returncode, 0, p_chk.stderr[-500:] + p_chk.stdout[-500:])


class TestRatchet(TempBase):
    def test_decide_exact_priority_rules(self):
        self.assertEqual(ratchet.decide(10, 0, 0, regressed_checks=1)["action"], "revert")
        self.assertEqual(ratchet.decide(2, 2, 1, disputed=2)["action"], "rerun")
        self.assertEqual(ratchet.decide(3, 2, 0, disputed=1)["action"], "rerun", "净胜差 1 且有争议未重跑也应先 rerun")
        self.assertEqual(ratchet.decide(3, 2, 0, disputed=1, after_rerun=True)["action"], "keep")
        self.assertEqual(ratchet.decide(4, 1, 0)["action"], "keep")
        self.assertEqual(ratchet.decide(1, 4, 0)["action"], "revert")
        self.assertEqual(ratchet.decide(2, 2, 1, old_bytes=100, new_bytes=90)["action"], "keep")
        self.assertEqual(ratchet.decide(2, 2, 1, old_bytes=100, new_bytes=100)["action"], "revert")
        self.assertEqual(ratchet.decide(2, 2, 1, old_bytes=None, new_bytes=90)["action"], "revert")
        with self.assertRaises(sc.SkillError):
            ratchet.decide(-1, 0, 0)

    def test_pair_blindness_and_tally_validation(self):
        base = self.tmp / "base_out"
        cand = self.tmp / "cand_out"
        for case in ("c1", "c2"):
            write_text(base / case / "out.txt", f"baseline answer {case} from {base}\n")
            write_text(cand / case / "out.txt", f"candidate answer {case} from {cand}\n")
            write_text(base / case / "evals.json", "SECRET_ANSWER_MUST_NOT_LEAK")
            write_text(cand / case / "evals.json", "SECRET_ANSWER_MUST_NOT_LEAK")

        out = self.tmp / "ratchet_run"
        p_pair = ratchet.main(["pair", "--baseline-dir", str(base), "--candidate-dir", str(cand), "--out", str(out), "--json"])
        self.assertEqual(p_pair, 0)
        # 注意直接调用 main 的 stdout 上面没捕获，下面用 subprocess 检查 JSON 不泄露 mapping
        proc_pair_json = run_cli("scripts/ratchet.py", "pair", "--baseline-dir", base, "--candidate-dir", cand, "--out", self.tmp / "ratchet_run2", "--json")
        self.assertEqual(proc_pair_json.returncode, 0)
        j_pair = json.loads(proc_pair_json.stdout)
        self.assertNotIn("mapping", j_pair)

        for case in ("c1", "c2"):
            for ab in ("A", "B"):
                d = out / "blind" / case / ab
                self.assertTrue((d / "out.txt").is_file())
                self.assertFalse((d / "evals.json").exists(), "测试答案文件绝不能进入评委盲评目录")
                content = (d / "out.txt").read_text(encoding="utf-8")
                self.assertNotIn(str(base), content)
                self.assertNotIn(str(cand), content)

        key = out / "keys" / "blind_key.json"
        self.assertTrue(key.is_file())
        mapping = json.loads(key.read_text(encoding="utf-8"))["mapping"]
        # 根据密钥反推一份“评委认为候选更好”的投票（盲选 A/B 写对）
        votes_dir = out / "votes"
        v1 = []
        v2 = []
        for case in ("c1", "c2"):
            cand_label = "A" if mapping[case]["A"] == "candidate" else "B"
            v1.append({"case": case, "choice": cand_label})
            v2.append({"case": case, "choice": cand_label})
        write_text(votes_dir / "j1.json", json.dumps({"votes": v1}))
        write_text(votes_dir / "j2.json", json.dumps({"votes": v2}))

        proc_t = run_cli("scripts/ratchet.py", "tally", "--key", key, "--votes", votes_dir, "--json")
        self.assertEqual(proc_t.returncode, 0, proc_t.stderr)
        jt = json.loads(proc_t.stdout)
        self.assertEqual(jt["wins"], 2)
        self.assertEqual(jt["verdict"], "keep")
        self.assertEqual(jt["judges"], 2)

        # 非法投票：choice 为 C -> 拒绝且退出码非 0
        write_text(votes_dir / "bad.json", json.dumps({"votes": [{"case": "c1", "choice": "C"}, {"case": "c2", "choice": "tie"}]}))
        proc_bad = run_cli("scripts/ratchet.py", "tally", "--key", key, "--votes", votes_dir / "bad.json", "--json")
        self.assertEqual(proc_bad.returncode, 1)

        # 缺票：每个 case 必须恰 1 票 -> 拒绝
        write_text(votes_dir / "missing.json", json.dumps({"votes": [{"case": "c1", "choice": "A"}]}))
        proc_miss = run_cli("scripts/ratchet.py", "tally", "--key", key, "--votes", votes_dir / "missing.json", "--json")
        self.assertEqual(proc_miss.returncode, 1)

        # 平局比大小端到端：两评委全投 tie -> ties=2
        (votes_dir / "bad.json").unlink()
        (votes_dir / "missing.json").unlink()
        write_text(votes_dir / "j1.json", json.dumps({"votes": [{"case": c, "choice": "tie"} for c in ("c1", "c2")]}))
        write_text(votes_dir / "j2.json", json.dumps({"votes": [{"case": c, "choice": "tie"} for c in ("c1", "c2")]}))
        p_tie_keep = run_cli("scripts/ratchet.py", "tally", "--key", key, "--votes", votes_dir, "--old-bytes", "100", "--new-bytes", "80", "--json")
        self.assertEqual(json.loads(p_tie_keep.stdout)["verdict"], "keep")
        p_tie_revert = run_cli("scripts/ratchet.py", "tally", "--key", key, "--votes", votes_dir, "--old-bytes", "100", "--new-bytes", "120", "--json")
        self.assertEqual(json.loads(p_tie_revert.stdout)["verdict"], "revert")

    def test_pair_rejects_out_inside_input(self):
        base = self.tmp / "b"
        cand = self.tmp / "c"
        write_text(base / "c1" / "x.txt", "a")
        write_text(cand / "c1" / "x.txt", "b")
        rc = ratchet.main(["pair", "--baseline-dir", str(base), "--candidate-dir", str(cand), "--out", str(base / "inner")])
        self.assertEqual(rc, 1)
        self.assertFalse((base / "inner").exists())


class TestSkillSearchOffline(TempBase):
    def test_skillsmp_marks_repo_stars_and_github_uses_valid_query(self):
        fake_mp = {"success": True, "data": {"skills": [{"name": "pdf-x", "description": "pdf tool", "githubUrl": "https://github.com/o/r/tree/main/s1", "stars": 99999}]}}
        with mock.patch.object(skill_search, "http_get_json", return_value=fake_mp) as m_get:
            res = skill_search.search_skillsmp("pdf", 5, 10)
        self.assertEqual(res[0]["stars_kind"], "repo")
        self.assertIn("skillsmp.com/api/v1/skills/search?", m_get.call_args[0][0])

        # GitHub 仓库搜索 URL 不能含 filename:
        fake_gh = {"items": [{"name": "repo1", "full_name": "o/repo1", "owner": {"login": "o"}, "html_url": "https://github.com/o/repo1", "stargazers_count": 50, "description": "d"}]}
        with mock.patch.object(skill_search, "http_get_json", return_value=fake_gh) as m_gh:
            res_gh = skill_search.search_github("pdf", 5, 10)
        called_url = m_gh.call_args_list[0][0][0]
        self.assertNotIn("filename", called_url)
        self.assertIn("topic", called_url)
        self.assertEqual(res_gh[0]["stars_kind"], "repo")

    def test_github_403_falls_back_to_authenticated_gh(self):
        err403 = urllib.error.HTTPError("https://api.github.com/search/repositories", 403, "Forbidden", hdrs=None, fp=io.BytesIO(b""))
        fake_gh = {"items": [{"name": "fallback-repo", "full_name": "o/fallback", "html_url": "https://github.com/o/fallback", "stargazers_count": 12}]}
        with mock.patch.object(skill_search, "http_get_json", side_effect=err403), \
             mock.patch.object(skill_search, "_run_gh_api", return_value=fake_gh) as m_gh:
            res = skill_search.search_github("pdf", 3, 5)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["name"], "fallback-repo")
        self.assertTrue(m_gh.called)

        # 非限流错误（如 400 参数错误）不走认证回退，直接抛出让上层记录源故障
        err400 = urllib.error.HTTPError("https://api.github.com/search/repositories", 400, "Bad Request", hdrs=None, fp=io.BytesIO(b""))
        with mock.patch.object(skill_search, "http_get_json", side_effect=err400), \
             mock.patch.object(skill_search, "_run_gh_api") as m_gh2:
            with self.assertRaises(urllib.error.HTTPError):
                skill_search.search_github("pdf", 3, 5)
            self.assertFalse(m_gh2.called)

    def test_merge_prefers_installs_over_repo_stars_and_degrades(self):
        emoji_char = chr(0x1F9D1) + chr(0x200D) + chr(0x1F692)
        a = [{"name": "huge-repo-skill", "description": emoji_char + " remote desc " + emoji_char, "url": "https://github.com/o/big/tree/main/s", "stars": 500000, "stars_kind": "repo", "source": "skillsmp", "installs": None}]
        b = [
            {"name": "popular-skill", "url": "https://github.com/o/small", "stars": 20, "stars_kind": "repo", "source": "github", "installs": 20000},
            {"name": "popular-skill", "url": "https://github.com/o/small/", "stars": 25, "stars_kind": "repo", "source": "skills-sh", "installs": "20000"},
        ]
        merged = skill_search.merge_results([a, b])
        self.assertEqual(len(merged), 2, "同 URL 应去重合并（尾部斜杠差异归一）")
        self.assertEqual(merged[0]["name"], "popular-skill", "技能安装量应优先于仓库总星标参与排序")
        self.assertNotIn(chr(0x200D), merged[1]["description"])
        self.assertNotIn(chr(0x1F9D1), merged[1]["description"], "远程简介里的 emoji 与 ZWJ 应被清洗掉")
        self.assertIn("remote desc", merged[1]["description"])

        # run_search 单源超时降级：部分成功 partial=True、all_failed=False
        with mock.patch.object(skill_search, "search_skillsmp", side_effect=TimeoutError("slow")), \
             mock.patch.object(skill_search, "search_github", return_value=[{"name": "g", "url": "https://github.com/o/g", "source": "github", "stars": 1}]):
            rep = skill_search.run_search("pdf", 5, 5, ["skillsmp", "github"])
        self.assertTrue(rep["partial"])
        self.assertFalse(rep["all_failed"])
        self.assertEqual(rep["total_results"], 1)
        self.assertFalse(rep["source_status"]["skillsmp"]["ok"])

        # 全部失败 all_failed=True，CLI 返回退出码 1
        with mock.patch.object(skill_search, "search_skillsmp", side_effect=RuntimeError("down")), \
             mock.patch.object(skill_search, "search_github", side_effect=RuntimeError("down")):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = skill_search.main(["pdf", "--sources", "skillsmp,github", "--json"])
            self.assertEqual(rc, 1)
            j = json.loads(buf.getvalue())
            self.assertTrue(j["all_failed"])


class TestCatalogAudit(TempBase):
    def test_read_only_audit_collisions_overlaps_and_dedup(self):
        r1 = self.tmp / "r1"
        r2 = self.tmp / "r2"
        shared_desc = "用于处理 PDF 文档解析、页面提取与文本转换的专业工具，支持批量 PDF 文件读取与内容导出。当用户需要处理 PDF 文件时使用。"
        make_valid_skill(r1, "alpha", desc=shared_desc)
        # 两个不同 skills 根下各有一个同名目录 alpha 与相同 name: alpha，制造典型跨目录同名冲突
        make_valid_skill(r2, "alpha", desc=shared_desc)
        make_valid_skill(r1, "synced", desc="保留名测试技能，用于验证保留名称被正确识别。当测试保留名时使用。")
        make_valid_skill(r1, "broken-fm", desc="x")
        write_text(r1 / "broken-fm" / "SKILL.md", "---\nname: broken-fm\nname: dup\n---\n")

        def snapshot(dirs):
            snap = {}
            for d in dirs:
                for p in d.rglob("*"):
                    if p.is_file():
                        snap[str(p)] = (p.read_bytes(), p.stat().st_mtime_ns)
            return snap

        before = snapshot([r1, r2])
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = catalog_audit.main(["--dir", str(r1), "--dir", str(r2), "--json", "--fail-on-collision"])
        self.assertEqual(rc, 1, "--fail-on-collision 遇到同名冲突应退出 1")
        rep = json.loads(buf.getvalue())
        s = rep["summary"]
        self.assertEqual(s["physical_skill_count"], 4, f"物理技能数应为 4：{s}")
        self.assertGreaterEqual(s["name_collision_groups"], 1)
        self.assertEqual(s["reserved_name_count"], 1)
        self.assertGreaterEqual(s["invalid_frontmatter_count"], 1, f"重复键 frontmatter 应被识别：{rep['invalid_frontmatter']}")
        self.assertGreaterEqual(s["description_overlap_pairs_total"], 1)

        # 不带 fail-on-collision 正常返回 0
        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = catalog_audit.main(["--dir", str(r1), "--dir", str(r2), "--json"])
        self.assertEqual(rc2, 0)

        after = snapshot([r1, r2])
        self.assertEqual(before, after, "catalog_audit 必须严格只读，不得改动被扫描目录的文件与 mtime")


if __name__ == "__main__":
    unittest.main(verbosity=2)
