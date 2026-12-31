#!/usr/bin/env python3
"""非破坏式 Skill 发布检查与干净导出工具（纯 Python 标准库）。

核心安全原则：
1. 绝不原地删除或改写源目录中的任何文件（保留 CHANGELOG.md、开发记忆、评测集与代码示例）。
2. 先按导出清单把干净文件集复制到独立暂存目录，对“将要发布的产物”运行严格门禁，通过后才落盘。
3. 导出目录/归档若已存在，必须显式 --force；覆盖前旧内容先原子移入备份，失败自动回滚。

用法：
  python release_clean.py [SOURCE]                          # 默认对源码做发布就绪检查
  python release_clean.py [SOURCE] --check                  # 同上，--json 输出机器可读结果
  python release_clean.py [SOURCE] --export OUT_DIR [--force] [--subskill skill-dev] [--no-changelog] [--exclude-evals]
  python release_clean.py [SOURCE] --archive OUT.skill [--force] [--subskill skill-dev] [--keep-evals]
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from _skill_common import (
    SkillError,
    build_export_manifest,
    populate_directory,
    verify_manifest,
)


def _configure_utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def run_gate(target_dir: Path, profile: str, policy: str = "auto", extra_args: list[str] | None = None) -> tuple[int, list[dict]]:
    gate = Path(__file__).resolve().parent.parent / "gates" / "check.py"
    if not gate.is_file():
        raise SkillError(f"找不到机械门禁脚本：{gate}")
    cmd = [
        sys.executable, "-B", str(gate), str(target_dir),
        "--level", "strict", "--profile", profile, "--policy", policy, "--json",
    ]
    if extra_args:
        cmd.extend(extra_args)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    import subprocess

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120)
    try:
        items = json.loads(proc.stdout) if proc.stdout.strip() else []
        if not isinstance(items, list):
            items = [{"check": "gate", "level": "ERROR", "path": str(target_dir), "msg": f"门禁输出异常：{proc.stderr}"}]
    except json.JSONDecodeError:
        items = [{"check": "gate", "level": "ERROR", "path": str(target_dir), "msg": f"门禁 JSON 解析失败：{proc.stdout[:300]} {proc.stderr[:300]}"}]
    return proc.returncode, items


def audit_source(source: Path) -> list[dict]:
    """列出源目录内会被发布导出排除的开发产物（仅提示，不修改）。"""
    notes: list[dict] = []
    dev_dirs = (".research", "__pycache__", ".pytest_cache", "artifacts", "node_modules")
    for d in sorted(dev_dirs):
        found = [p for p in source.rglob(d) if p.is_dir()]
        if found:
            rels = ", ".join(sorted(str(p.relative_to(source).as_posix()) for p in found[:5]))
            notes.append({"level": "INFO", "path": rels, "msg": f"目录将在干净导出时自动排除（源目录不改动）：{d}"})
    for f in sorted(source.rglob("*")):
        if f.is_file() and (f.name == ".dev-memory.md" or f.name.endswith("~") or f.name.endswith(".bak") or ".bak-" in f.name):
            notes.append({
                "level": "WARN" if f.suffix == ".bak" or ".bak-" in f.name else "INFO",
                "path": str(f.relative_to(source).as_posix()),
                "msg": "开发/备份残留，导出时自动排除；建议维护者自行确认后清理源目录",
            })
    if not (source / "CHANGELOG.md").is_file():
        notes.append({"level": "WARN", "path": "CHANGELOG.md", "msg": "缺少项目版本记录文件 CHANGELOG.md（工作区约定建议维护）"})
    return notes


def _assert_safe_output(source: Path, dest: Path) -> None:
    s = source.resolve()
    d = dest.resolve()
    if d == s:
        raise SkillError(f"拒绝原地导出到源目录自身（本工具非破坏式，绝不原地清洗）：{d}")
    try:
        d.relative_to(s)
        raise SkillError(f"拒绝把导出目录写进源目录内部（会污染源与后续门禁）：{d}")
    except ValueError:
        pass


def _swap_into_place(staging: Path, dest: Path, force: bool, manifest: dict[str, Path]) -> Path | None:
    backup: Path | None = None
    if dest.exists():
        if not force:
            raise SkillError(f"目标已存在（如确认覆盖请加 --force，旧内容会先备份）：{dest}")
        backup = dest.with_name(f".{dest.name}.prev-{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 100000}")
        os.rename(str(dest), str(backup))
    try:
        os.rename(str(staging), str(dest))
        diffs = verify_manifest(manifest, dest)
        if diffs:
            raise SkillError("导出后哈希/清单核验失败：" + "; ".join(diffs[:5]))
    except Exception as exc:
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        if backup is not None and backup.exists():
            os.rename(str(backup), str(dest))
        raise SkillError(f"导出落盘失败，已回滚到旧版本：{exc}") from exc
    return backup


def _filter_manifest(manifest: dict[str, Path], exclude_root_evals: bool) -> dict[str, Path]:
    if not exclude_root_evals:
        return manifest
    return {rel: p for rel, p in manifest.items() if not rel.startswith("evals/")}


def cmd_check(args, source: Path) -> int:
    notes = audit_source(source)
    rc, items = run_gate(source, args.profile)
    errors = [x for x in items if x.get("level") == "ERROR"]
    warns = [x for x in items if x.get("level") == "WARN"]
    report = {
        "source": str(source.resolve()),
        "profile": args.profile,
        "gate_exit": rc,
        "errors": len(errors),
        "warnings": len(warns) + sum(1 for n in notes if n["level"] == "WARN"),
        "gate_findings": items,
        "source_notes": notes,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for n in notes:
            print(f"[{n['level']}] {n['path']} | {n['msg']}")
        for x in items:
            if x.get("level") in ("ERROR", "WARN"):
                print(f"[{x['level']}] {x.get('check', '')} | {x.get('path', '')} | {x.get('msg', '')}")
        print(f"[INFO] 发布就绪检查：ERROR {len(errors)}，WARN 合计 {report['warnings']}（档位 {args.profile}）")
        if errors:
            print("[ERROR] 存在门禁错误；本工具不会原地修改源码，请修正源文件后重试。")
    return 1 if errors else 0


def _resolve_skill_name(manifest: dict[str, Path]) -> str:
    from _skill_common import parse_frontmatter, read_text_lenient

    fm = parse_frontmatter(read_text_lenient(manifest["SKILL.md"]))["fields"]
    name = fm.get("name")
    if not isinstance(name, str) or not name.strip():
        raise SkillError("SKILL.md 缺少合法 name，无法构建与 name 同名的暂存目录")
    return name.strip()


def _build_staging(source: Path, args, exclude_root_evals: bool) -> tuple[Path, dict[str, Path]]:
    # 先放完整清单（含 evals/）在暂存目录上跑门禁，使门禁能审查评测集与完整包结构；
    # 门禁通过后再按规则从交付暂存包移除默认排除的导出根 evals/，保证门禁与发布集各自真实。
    full_manifest = build_export_manifest(source, subskill=args.subskill, include_changelog=not args.no_changelog)
    anchor_parent = args.anchor_parent
    anchor_parent.mkdir(parents=True, exist_ok=True)
    work_parent = Path(tempfile.mkdtemp(prefix=f".skill-release-stage-{os.getpid()}-", dir=str(anchor_parent)))
    try:
        name = _resolve_skill_name(full_manifest)
        staging = work_parent / name
        staging.mkdir()
        populate_directory(full_manifest, staging)
        profile = "spec" if args.subskill else args.profile
        policy = "universal" if args.subskill else "auto"
        rc, items = run_gate(staging, profile, policy=policy)
        errors = [x for x in items if x.get("level") == "ERROR"]
        if errors or rc != 0:
            lines = [f"{e.get('path')} | {e.get('msg')}" for e in errors[:15]]
            raise SkillError("待发布暂存包未通过严格门禁，已取消导出：\n  " + "\n  ".join(lines))
        for cache in list(staging.rglob("__pycache__")) + list(staging.rglob(".pytest_cache")):
            if cache.is_dir():
                shutil.rmtree(cache, ignore_errors=True)

        manifest = _filter_manifest(full_manifest, exclude_root_evals)
        if exclude_root_evals and (staging / "evals").exists():
            shutil.rmtree(staging / "evals")
        diffs = verify_manifest(manifest, staging)
        if diffs:
            raise SkillError("暂存目录门禁后清理结果与导出清单不一致：" + "; ".join(diffs[:5]))
        return staging, manifest
    except Exception:
        shutil.rmtree(work_parent, ignore_errors=True)
        raise


def cmd_export(args, source: Path) -> int:
    dest = Path(args.export).expanduser().resolve()
    _assert_safe_output(source, dest)
    if dest.exists() and not dest.is_dir():
        raise SkillError(f"导出目标已存在且不是目录：{dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    args.anchor_parent = dest.parent
    staging, manifest = _build_staging(source, args, args.exclude_evals)
    name = _resolve_skill_name(manifest)
    backup = None
    try:
        backup = _swap_into_place(staging, dest, args.force, manifest)
    finally:
        shutil.rmtree(staging.parent, ignore_errors=True)
    name_dir_mismatch = (dest.name != name)
    summary = {
        "export_dir": str(dest), "files": len(manifest), "backup": str(backup) if backup else None,
        "skill_name": name, "name_dir_mismatch": name_dir_mismatch,
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"[OK] 干净目录导出完成：{dest}（{len(manifest)} 个文件，已通过严格门禁）")
        if name_dir_mismatch:
            print(f"[WARN] 导出目录名 {dest.name!r} 与技能 name {name!r} 不一致；官方 agentskills validate 会拒绝。直接用于校验/安装请改用形如 <父目录>/{name} 的目标路径。")
        if backup:
            print(f"[INFO] 旧目录已备份至：{backup}")
        print("[INFO] 源目录未做任何改动。")
    return 0


def cmd_archive(args, source: Path) -> int:
    archive = Path(args.archive).expanduser().resolve()
    _assert_safe_output(source, archive)
    if archive.exists() and not args.force:
        raise SkillError(f"归档文件已存在（确认覆盖请加 --force）：{archive}")
    # 对齐 Anthropic package_skill.py：发布归档默认不含导出包根目录的 evals/（可通过 --keep-evals 保留）
    exclude_root_evals = not args.keep_evals
    archive.parent.mkdir(parents=True, exist_ok=True)
    args.anchor_parent = archive.parent
    staging, manifest = _build_staging(source, args, exclude_root_evals)
    top_name = args.subskill.split("/")[-1] if args.subskill else source.name
    if args.subskill:
        # 独立子技能包目录名必须与 name 一致，取子技能目录名
        top_name = Path(args.subskill).name
    tmp_zip = archive.with_name(f".{archive.name}.tmp-{os.getpid()}")
    try:
        with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for rel in sorted(manifest.keys()):
                arcname = f"{top_name}/{rel}"
                zf.write(staging / Path(rel), arcname)
        os.replace(tmp_zip, archive)
    finally:
        if tmp_zip.exists():
            tmp_zip.unlink(missing_ok=True)
        shutil.rmtree(staging.parent, ignore_errors=True)
    summary = {"archive": str(archive), "files": len(manifest), "top_level": top_name, "excluded_root_evals": exclude_root_evals}
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"[OK] 发布归档已生成：{archive}（内部根目录 {top_name}/，{len(manifest)} 个文件）")
        print(f"[INFO] 根目录 evals/ 是否排除：{'是' if exclude_root_evals else '否'}；源目录未做任何改动。")
    return 0


def main(argv: list[str] | None = None) -> int:
    _configure_utf8()
    ap = argparse.ArgumentParser(description="非破坏式 Skill 发布检查与干净导出（纯标准库）")
    ap.add_argument("source_pos", nargs="?", default=None, help="源 skill 目录（默认本包根目录）")
    ap.add_argument("--source", "-Source", dest="source_opt", default=None, help="源 skill 目录（同位置参数）")
    ap.add_argument("--check", action="store_true", help="仅做发布就绪检查（默认动作）")
    ap.add_argument("--export", "-Export", default=None, help="导出干净目录到该路径（不碰源目录）")
    ap.add_argument("--archive", "-Archive", default=None, help="导出发布归档（zip/.skill 格式，内部带顶层目录）")
    ap.add_argument("--force", "-Force", action="store_true", help="覆盖已存在的导出目录/归档（覆盖前备份）")
    ap.add_argument("--subskill", default=None, help="只导出指定子技能并闭包打包被引用的包根资源，如 skill-dev")
    ap.add_argument("--no-changelog", action="store_true", help="导出目录时也不带 CHANGELOG.md")
    ap.add_argument("--exclude-evals", action="store_true", help="导出目录时也排除根目录 evals/")
    ap.add_argument("--keep-evals", action="store_true", help="导出归档时也保留根目录 evals/")
    ap.add_argument("--profile", choices=["spec", "claude-code"], default="spec", help="门禁 frontmatter 档位（独立子技能固定用 spec）")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    args = ap.parse_args(argv)

    source_str = args.source_opt or args.source_pos or str(DEFAULT_ROOT)
    source = Path(source_str).expanduser().resolve()
    args.anchor_parent = source.parent

    try:
        if not source.is_dir() or not (source / "SKILL.md").is_file():
            raise SkillError(f"源目录不存在或缺少 SKILL.md：{source}")
        if args.export and args.archive:
            raise SkillError("--export 与 --archive 不能同时使用")
        if args.export:
            return cmd_export(args, source)
        if args.archive:
            return cmd_archive(args, source)
        return cmd_check(args, source)
    except SkillError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"[ERROR] 未预期异常：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
