#!/usr/bin/env python3
"""跨平台安全部署与同步工具（纯 Python 标准库，默认 dry-run）。

替代旧文档中的 `Copy-Item -Recurse -Force`（覆盖时嵌套成 demo/demo）与裸 `rm -rf`（无备份删除）。

用法：
  python deploy_skill.py --source <skill目录> --target-dir <skills父目录>            # 预览差异，不写盘
  python deploy_skill.py --source <skill目录> --host claude-code --scope user --apply # 执行部署
  python deploy_skill.py --source <skill目录> --subskill skill-dev --target-dir <dir> --apply
  python deploy_skill.py --target-dir <skills父目录> --restore-backup <备份目录> --apply

安全保证：
- 默认 dry-run，只有 --apply 才写目标。
- 部署前先对干净暂存包跑严格门禁；根目录 evals/ 默认不部署（对齐官方 package_skill.py，防测试答案暴露）。
- 旧目标先原子移到 skills 目录之外的备份目录（宿主不会把备份扫描成同名 skill），再原子就位新目录。
- 就位后逐文件哈希核验；任何失败自动把旧目录移回原位。
- 目标已是符号链接/Junction 时拒绝直接覆盖链接条目，提示改用其物理父目录，避免误断链接。
- 多目标按 Path.resolve() 物理路径去重（Junction/软链接不会重复写两遍）。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_SOURCE = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from _skill_common import (
    NAME_RE,
    SkillError,
    build_export_manifest,
    is_reparse_point,
    parse_frontmatter,
    populate_directory,
    read_text_lenient,
    verify_manifest,
)

BACKUP_ROOT_NAME = ".skill-workspace-backup"


def _configure_utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def find_repo_root(start: Path) -> Path:
    cur = start.resolve()
    for p in [cur] + list(cur.parents):
        if (p / ".git").exists():
            return p
    return cur


def resolve_target_parents(target_dirs: list[str], hosts: list[str], scopes: list[str], project_root: str | None) -> list[Path]:
    parents: list[Path] = []
    for t in target_dirs:
        if t.strip():
            parents.append(Path(t).expanduser().resolve())

    proj_base = Path(project_root).expanduser().resolve() if project_root else find_repo_root(Path.cwd())
    home = Path.home().resolve()

    for host in hosts:
        for scope in scopes:
            if scope not in ("user", "project"):
                raise SkillError(f"非法 scope：{scope}（可选 user / project）")
            if host == "claude-code":
                parents.append((home / ".claude" / "skills") if scope == "user" else (proj_base / ".claude" / "skills"))
            elif host in ("codex", "agents"):
                # OpenAI 官方文档：Codex USER 级目录为 $HOME/.agents/skills，REPO 级为 .agents/skills
                parents.append((home / ".agents" / "skills") if scope == "user" else (proj_base / ".agents" / "skills"))
            else:
                raise SkillError(f"未内置未经官方核实的宿主预设：{host}。请显式传 --target-dir <该宿主的 skills 父目录>。")

    # 按物理路径去重，保留顺序
    seen: set[str] = set()
    unique: list[Path] = []
    for p in parents:
        try:
            real = p.resolve()
        except OSError:
            real = p
        key = os.path.normcase(str(real))
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def target_skill_name(source: Path, subskill: str | None) -> str:
    if subskill:
        name = Path(subskill).name
        if not NAME_RE.match(name):
            raise SkillError(f"子技能名不符合规范 kebab-case：{name}")
        return name
    skill_md = source / "SKILL.md"
    fm = parse_frontmatter(read_text_lenient(skill_md))["fields"]
    name = fm.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        raise SkillError(f"源 SKILL.md 的 name 非法或不是字符串：{name!r}")
    return name


def check_relationships(source: Path, target: Path) -> None:
    s = source.resolve()
    t_parent = target.resolve()
    if t_parent == s or s in t_parent.parents or t_parent in s.parents:
        raise SkillError(f"部署目标与源目录互相包含或相同，拒绝执行：source={s} target={t_parent}")


def backup_root_for(skills_parent: Path) -> Path:
    # skills 目录的同级隐藏目录，宿主只扫描 skills/ 直接子目录，不会扫到这里
    return skills_parent.parent / BACKUP_ROOT_NAME


def make_backup(skills_parent: Path, name: str) -> Path:
    root = backup_root_for(skills_parent)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    cand = root / f"{name}-{stamp}"
    n = 1
    while cand.exists():
        cand = root / f"{name}-{stamp}-{n}"
        n += 1
    return cand


def swap_directory(new_dir: Path, dest: Path, backup_to: Path | None) -> Path | None:
    """原子交换目录；返回旧目录备份路径（无旧目录返回 None）。失败自动回滚。"""
    dest_parent = dest.parent
    dest_parent.mkdir(parents=True, exist_ok=True)
    if backup_to is not None:
        backup_to.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and is_reparse_point(dest):
        real = dest.resolve()
        raise SkillError(f"目标本身是符号链接/Junction，拒绝覆盖链接条目。请直接对其物理父目录执行：{real.parent}")
    old_moved = False
    try:
        if dest.exists():
            os.rename(str(dest), str(backup_to))
            old_moved = True
        os.rename(str(new_dir), str(dest))
    except Exception as exc:
        # 尝试清理半成品并回滚
        if dest.exists() and not is_reparse_point(dest):
            try:
                shutil.rmtree(dest)
            except OSError:
                pass
        if old_moved and backup_to is not None and backup_to.exists() and not dest.exists():
            os.rename(str(backup_to), str(dest))
        raise SkillError(f"目录交换失败，已尝试回滚：{exc}") from exc
    return backup_to if old_moved else None


def run_gate_on_dir(staging: Path, profile: str, policy: str) -> list[str]:
    import subprocess

    gate = SCRIPT_DIR.parent / "gates" / "check.py"
    cmd = [
        sys.executable, "-B", str(gate), str(staging),
        "--level", "strict", "--profile", profile, "--policy", policy, "--json",
    ]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120)
    try:
        items = json.loads(proc.stdout) if proc.stdout.strip() else []
    except json.JSONDecodeError:
        return [f"门禁输出非 JSON：{proc.stdout[:200]} {proc.stderr[:200]}"]
    errors = [f"{x.get('check')} | {x.get('path')} | {x.get('msg')}" for x in items if x.get("level") == "ERROR"]
    if proc.returncode != 0 and not errors:
        errors.append(f"门禁退出码 {proc.returncode}：{proc.stderr[:300]}")
    return errors


def _prepare_staging_manifest(source: Path, staging: Path, args) -> dict[str, Path]:
    """在 staging 上放完整清单过门禁，门禁通过后按默认规则剔除导出根 evals/ 并返回最终交付清单。"""
    full_manifest = build_export_manifest(source, subskill=args.subskill, include_changelog=not args.no_changelog)
    populate_directory(full_manifest, staging)
    policy = "universal" if args.subskill else args.policy_gate
    errors = run_gate_on_dir(staging, args.profile, policy)
    if errors:
        raise SkillError("源包未通过严格门禁，拒绝部署：\n  " + "\n  ".join(errors[:12]))
    for cache in list(staging.rglob("__pycache__")) + list(staging.rglob(".pytest_cache")):
        if cache.is_dir():
            shutil.rmtree(cache, ignore_errors=True)
    manifest = full_manifest
    if not args.include_evals:
        manifest = {rel: p for rel, p in full_manifest.items() if not rel.startswith("evals/")}
        if (staging / "evals").exists():
            shutil.rmtree(staging / "evals")
    diffs = verify_manifest(manifest, staging)
    if diffs:
        raise SkillError("部署暂存包在默认排除项处理后与交付清单不一致：" + "; ".join(diffs[:5]))
    return manifest


def build_verified_staging(source: Path, anchor_parent: Path, name: str, args) -> tuple[Path, dict[str, Path]]:
    # 门禁要求 name == 目录名，故放入外层随机工作目录的 <name>/ 内层（同盘保证 rename 原子性）
    anchor_parent.mkdir(parents=True, exist_ok=True)
    work_parent = Path(tempfile.mkdtemp(prefix=f".{name}.stage-", dir=str(anchor_parent)))
    staging = work_parent / name
    try:
        staging.mkdir()
        manifest = _prepare_staging_manifest(source, staging, args)
        return staging, manifest
    except Exception:
        shutil.rmtree(work_parent, ignore_errors=True)
        raise


def cmd_deploy(args, source: Path) -> int:
    parents = resolve_target_parents(args.target_dir, args.host, args.scope, args.project_root)
    if not parents:
        raise SkillError("未指定部署目标。请用 --target-dir <skills父目录> 或 --host <host> --scope <user|project>。")
    name = target_skill_name(source, args.subskill)

    if not args.apply:
        work_dir = Path(tempfile.mkdtemp(prefix="deploy-preview-", dir=tempfile.gettempdir()))
        try:
            staging = work_dir / name
            staging.mkdir()
            manifest = _prepare_staging_manifest(source, staging, args)
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

        plans = []
        for parent in parents:
            dest = parent / name
            check_relationships(source, dest)
            diffs = verify_manifest(manifest, dest) if dest.exists() else [f"目标尚不存在（将新建）：{dest}"]
            is_link = dest.exists() and is_reparse_point(dest)
            plans.append({
                "target": str(dest),
                "skills_parent": str(parent),
                "files": len(manifest),
                "link_blocked": is_link,
                "diff_count": len(diffs),
                "diff_sample": diffs[:5],
            })
        if args.json:
            print(json.dumps({"apply": False, "skill_name": name, "plans": plans}, ensure_ascii=False, indent=2))
        else:
            evals_note = "含 evals/（--include-evals）" if args.include_evals else "默认不含导出包根 evals/"
            print(f"[INFO] [dry-run] 部署预览：skill={name}，干净文件数={len(manifest)}（{evals_note}）")
            for p in plans:
                state = "将被跳过（符号链接/Junction，需指向物理目录）" if p["link_blocked"] else f"{p['diff_count']} 处差异将同步"
                print(f"  目标：{p['target']} -> {state}")
                for d in p["diff_sample"]:
                    print(f"    - {d}")
            print("[INFO] 未做任何修改。确认无误后加 --apply 执行（自动备份、原子替换、哈希核验）。")
        return 0

    results = []
    had_error = False
    for parent in parents:
        dest = parent / name
        try:
            check_relationships(source, dest)
            staging, manifest = build_verified_staging(source, parent, name, args)
            backup_path = make_backup(parent, name)
            try:
                actual_backup = swap_directory(staging, dest, backup_path)
            finally:
                shutil.rmtree(staging.parent, ignore_errors=True)
            diffs = verify_manifest(manifest, dest)
            if diffs:
                # 核验失败：把刚写入的坏版本移除并把备份恢复回去
                bad_dir = parent / f".{name}.bad-{time.time_ns()}"
                os.rename(str(dest), str(bad_dir))
                if actual_backup is not None and actual_backup.exists():
                    os.rename(str(actual_backup), str(dest))
                shutil.rmtree(bad_dir, ignore_errors=True)
                raise SkillError("部署后哈希核验失败，已自动恢复旧版本：" + "; ".join(diffs[:5]))
            results.append({"target": str(dest), "status": "OK", "files": len(manifest), "backup": str(actual_backup) if actual_backup else None})
            print(f"[OK] 已部署并核验一致：{dest}（{len(manifest)} 个文件）")
            if actual_backup:
                print(f"     旧版备份：{actual_backup}")
        except SkillError as exc:
            had_error = True
            results.append({"target": str(dest), "status": "ERROR", "error": str(exc)})
            print(f"[ERROR] 部署失败（目标 {dest}）：{exc}", file=sys.stderr)
    if args.json:
        print(json.dumps({"apply": True, "skill_name": name, "results": results}, ensure_ascii=False, indent=2))
    return 1 if had_error else 0


def cmd_restore(args) -> int:
    backup = Path(args.restore_backup).expanduser().resolve()
    if not backup.is_dir():
        raise SkillError(f"备份目录不存在：{backup}")
    parents = resolve_target_parents(args.target_dir, [], [], args.project_root)
    if len(parents) != 1:
        raise SkillError("恢复备份时须且只能指定一个 --target-dir <skills父目录>")
    parent = parents[0]
    # 备份目录命名是 <name>-YYYYmmdd-HHMMSS[-n]，从备份内 SKILL.md 取真实 name 最可靠
    fm = parse_frontmatter(read_text_lenient(backup / "SKILL.md"))["fields"]
    name = fm.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        raise SkillError("备份目录内的 SKILL.md 缺少合法 name，拒绝恢复")
    dest_name = name
    dest = parent / dest_name
    if not args.apply:
        print(f"[INFO] [dry-run] 将把备份 {backup} 恢复到 {dest}（当前目标会先备份）。加 --apply 执行。")
        return 0
    # 校验备份自身是完整可用包（不含 dev 排除项差异也没关系，直接核验目录结构）
    if not (backup / "SKILL.md").is_file():
        raise SkillError(f"备份目录缺少 SKILL.md：{backup}")
    tmp_copy = Path(tempfile.mkdtemp(prefix=f".restore-{dest_name}-", dir=str(parent)))
    try:
        shutil.copytree(backup, tmp_copy, dirs_exist_ok=True)
        new_backup = make_backup(parent, dest_name)
        actual_backup = swap_directory(tmp_copy, dest, new_backup)
    finally:
        if tmp_copy.exists():
            shutil.rmtree(tmp_copy, ignore_errors=True)
    print(f"[OK] 已从备份恢复：{dest}")
    if actual_backup:
        print(f"     恢复前版本备份在：{actual_backup}")
    return 0


def main(argv: list[str] | None = None) -> int:
    _configure_utf8()
    ap = argparse.ArgumentParser(description="跨平台安全部署与同步（默认 dry-run）")
    ap.add_argument("--source", default=str(DEFAULT_SOURCE), help="源 skill 目录（默认本包根目录）")
    ap.add_argument("--target-dir", action="append", default=[], help="目标 skills 父目录（可重复，不是单个 skill 目录）")
    ap.add_argument("--host", action="append", default=[], choices=["claude-code", "codex", "agents"], help="已核实官方路径的宿主预设（可重复）")
    ap.add_argument("--scope", action="append", default=[], choices=["user", "project"], help="配合 --host 的范围（user/project）")
    ap.add_argument("--project-root", default=None, help="project 范围的项目根目录（默认向上探测 .git，找不到则用 cwd）")
    ap.add_argument("--subskill", default=None, help="独立部署子技能（如 skill-dev），自动闭包打包依赖资源")
    ap.add_argument("--profile", choices=["spec", "claude-code"], default="spec", help="门禁 frontmatter 档位")
    ap.add_argument("--policy-gate", dest="policy_gate", choices=["auto", "workbench", "universal"], default="auto", help="门禁策略档位（默认 auto：按源包自身结构判断 workbench/universal）")
    ap.add_argument("--include-evals", action="store_true", help="部署时也包含根目录 evals/（默认不包含，对齐官方打包）")
    ap.add_argument("--no-changelog", action="store_true", help="部署时不包含 CHANGELOG.md")
    ap.add_argument("--restore-backup", default=None, help="从指定备份目录恢复部署")
    ap.add_argument("--apply", "-Apply", action="store_true", help="实际写入（默认 dry-run）")
    ap.add_argument("--json", action="store_true", help="输出 JSON 摘要")
    args = ap.parse_args(argv)

    try:
        if args.scope and not args.host:
            raise SkillError("传了 --scope 但未传 --host。")
        if args.host and not args.scope:
            args.scope = ["user"]
        source = Path(args.source).expanduser().resolve()
        if not args.restore_backup:
            if not source.is_dir() or not (source / "SKILL.md").is_file():
                raise SkillError(f"源目录不存在或缺少 SKILL.md：{source}")
            return cmd_deploy(args, source)
        return cmd_restore(args)
    except SkillError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"[ERROR] 未预期异常：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
