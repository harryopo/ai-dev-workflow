#!/usr/bin/env python3
"""受管第三方源码工作区两段式回收工具（纯 Python 标准库，跨平台统一实现）。

安全红线（代码强制，不可参数绕过）：
1. 只操作规范化后受管根目录的直接子目录；拒绝根目录自身、盘符根、用户主目录、cwd 根、仓库根与 Skill 根作为回收根。
2. 目标必须是真实目录且不是符号链接/Junction/重解析点，真实路径的父目录必须等于受管根。
3. 标记文件 `.skill-workspace-source` 必须是 UTF-8 文本且精确含 `marker=skill-workspace-source` 键值对。
4. 两段式状态机：in-use -> releasable -> staged（.trash）-> purge；无跳过 .trash 的直接删除命令。
5. 冷静期只按 marker 内 staged_epoch（Unix 秒）计算：now_epoch - staged_epoch >= days*86400；
   旧标记无 staged_epoch 时回退 marker 文件自身 mtime，绝不使用目录 mtime。
6. 标记写入一律 UTF-8 无 BOM、LF、原子替换，拒绝值内换行注入；purge 只删标记合法且 status=staged 的目录。
7. purge 默认 dry-run，显式 --yes 才物理删除；非交互环境绝不调用 input()/Read-Host。

用法（兼容旧 Bash 与 PowerShell 参数写法）：
  python source_cleanup.py list [--root DIR] [--skill NAME] [--json]
  python source_cleanup.py clone --url URL [--repo-name NAME] [--skill NAME] [--purpose dev] [--root DIR]
  python source_cleanup.py register --name DIRNAME --url URL [--skill NAME] [--purpose review] [--root DIR]
  python source_cleanup.py release <name> [--root DIR] [--dry-run]
  python source_cleanup.py stage <name|all> [--root DIR] [--skill NAME] [--yes] [--dry-run]
  python source_cleanup.py auto [--root DIR] [--skill NAME] [--yes] [--dry-run]
  python source_cleanup.py purge [--root DIR] [--older-than N] [--yes] [--dry-run] [--json]
  python source_cleanup.py restore <staged-name> [--root DIR] [--dry-run]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _skill_common import SkillError, atomic_write_text, is_reparse_point, read_text

MARKER_FILE = ".skill-workspace-source"
MARKER_KEY = "skill-workspace-source"
TRASH_DIR = ".trash"
KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
STAMP_SUFFIX_RE = re.compile(r"-\d{8}-\d{6}(?:-\d+)?$")
WINDOWS_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
VALID_STATUS = {"in-use", "releasable", "staged"}


def _configure_utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def canonical_root(raw_root: str) -> Path:
    p = Path(raw_root).expanduser().resolve()
    cwd = Path.cwd().resolve()
    home = Path.home().resolve()
    anchor = Path(p.anchor).resolve() if p.anchor else p
    if p == anchor or p.parent == p:
        raise SkillError(f"拒绝使用盘符/文件系统根目录作为回收根：{p}")
    if p == home:
        raise SkillError(f"拒绝使用用户主目录作为回收根：{p}")
    if p == cwd:
        raise SkillError(f"拒绝把当前工作目录本身作为回收根（请指向具体的 .cache/sources 子目录）：{p}")
    if (p / ".git").exists() or (p / "SKILL.md").exists():
        raise SkillError(f"该目录是 git 仓库根或 Skill 根目录，拒绝作为受管源码回收根：{p}")
    return p


def assert_safe_name(name: str) -> str:
    if not name or not isinstance(name, str):
        raise SkillError("目标名为空")
    if name in (".", ".."):
        raise SkillError(f"非法目标名：{name}")
    if "/" in name or "\\" in name or "\x00" in name:
        raise SkillError(f"目标名不允许包含路径分隔符或 NUL：{name!r}")
    if name.startswith("."):
        raise SkillError(f"拒绝操作隐藏目录：{name}")
    if len(name) > 120:
        raise SkillError(f"目标名过长（>120 字符）：{len(name)}")
    stem = name.split(".", 1)[0].upper()
    if stem in WINDOWS_RESERVED:
        raise SkillError(f"拒绝操作系统保留设备名：{name}")
    return name


def resolve_direct_child(root: Path, name: str, base_dir: Path | None = None) -> Path:
    assert_safe_name(name)
    base = base_dir if base_dir is not None else root
    base_real = base.resolve()
    cand = base / name
    if not os.path.lexists(str(cand)):
        raise SkillError(f"目标不存在：{cand}")
    if is_reparse_point(cand):
        raise SkillError(f"安全拒绝：目标是符号链接/Junction/重解析点：{cand}")
    if not cand.is_dir():
        raise SkillError(f"安全拒绝：目标不是目录：{cand}")
    real = cand.resolve()
    if real.parent != base_real:
        raise SkillError(f"安全拒绝：目标真实路径不是根目录的直接子目录：{real}")
    return real


def read_marker_fields(directory: Path) -> dict[str, str] | None:
    marker = directory / MARKER_FILE
    if not marker.is_file() or is_reparse_point(marker):
        return None
    try:
        # 读取时兼容历史 PS5.1 写出的 BOM，写回时统一无 BOM + LF
        raw = marker.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        return None
    fields: dict[str, str] = {}
    for line in raw.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        if KEY_RE.match(k):
            fields[k] = v.strip()
    return fields


def require_marker(directory: Path) -> dict[str, str]:
    fields = read_marker_fields(directory)
    if fields is None:
        raise SkillError(f"安全拒绝：缺少可解析的标记文件 {MARKER_FILE}：{directory}")
    if fields.get("marker") != MARKER_KEY:
        raise SkillError(f"安全拒绝：marker 字段值不等于 {MARKER_KEY}：{directory}")
    return fields


def write_marker(directory: Path, fields: dict[str, str]) -> None:
    lines: list[str] = []
    seen: set[str] = set()
    ordered_keys = ["marker", "source_url", "skill_name", "purpose", "cloned_at", "status"]
    keys = [k for k in ordered_keys if k in fields] + sorted(k for k in fields if k not in ordered_keys)
    for k in keys:
        if not KEY_RE.match(k):
            raise SkillError(f"非法 marker 键名：{k!r}")
        if k in seen:
            continue
        seen.add(k)
        v = str(fields[k]).strip()
        if "\n" in v or "\r" in v or "\x00" in v:
            raise SkillError(f"marker 字段值含非法控制字符：{k}")
        lines.append(f"{k}={v}")
    atomic_write_text(directory / MARKER_FILE, "\n".join(lines) + "\n")


def update_marker_fields(directory: Path, updates: dict[str, str], remove: tuple[str, ...] = ()) -> dict[str, str]:
    fields = read_marker_fields(directory) or {"marker": MARKER_KEY}
    fields["marker"] = MARKER_KEY
    for k in remove:
        fields.pop(k, None)
    for k, v in updates.items():
        fields[k] = v
    write_marker(directory, fields)
    return fields


def dir_size_bytes(directory: Path) -> int:
    total = 0
    for p in directory.rglob("*"):
        try:
            if p.is_symlink():
                continue
            if p.is_file():
                total += p.stat().st_size
        except OSError:
            continue
    return total


def fmt_mb(nbytes: int) -> str:
    return f"{nbytes / (1024 * 1024):.1f} MB"


def _rmtree_handler(func, path, _exc) -> None:
    os.chmod(path, stat.S_IRWXU)
    func(path)


def rmtree_robust(path: Path) -> None:
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_rmtree_handler)
    else:
        shutil.rmtree(path, onerror=_rmtree_handler)


def iter_root_children(root: Path, include_trash: bool = False) -> list[Path]:
    if not root.is_dir():
        return []
    out = []
    for p in sorted(root.iterdir()):
        if not include_trash and p.name == TRASH_DIR:
            continue
        if p.name.startswith(".") or is_reparse_point(p) or not p.is_dir():
            continue
        out.append(p)
    return out


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def is_tty() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def cmd_list(args) -> int:
    root = canonical_root(args.root)
    rows = []
    unmanaged_count = 0
    unmanaged_bytes = 0

    for d in iter_root_children(root):
        fields = read_marker_fields(d)
        if fields is None or fields.get("marker") != MARKER_KEY:
            unmanaged_count += 1
            unmanaged_bytes += dir_size_bytes(d)
            continue
        skill_name = fields.get("skill_name", "")
        if args.skill and skill_name != args.skill:
            continue
        size_b = dir_size_bytes(d)
        rows.append({
            "name": d.name,
            "status": fields.get("status") or "in-use",
            "bytes": size_b,
            "size": fmt_mb(size_b),
            "skill_name": skill_name or "-",
            "source_url": fields.get("source_url", "-"),
            "purpose": fields.get("purpose", "-"),
            "managed": True,
        })

    trash = root / TRASH_DIR
    trash_items = []
    if trash.is_dir() and not is_reparse_point(trash):
        for p in sorted(trash.iterdir()):
            if p.is_dir() and not is_reparse_point(p) and not p.name.startswith("."):
                trash_items.append(p)
    trash_bytes = sum(dir_size_bytes(p) for p in trash_items)
    total_bytes = sum(r["bytes"] for r in rows)

    summary = {
        "root": str(root),
        "managed_count": len(rows),
        "managed_bytes": total_bytes,
        "managed_size": fmt_mb(total_bytes),
        "unmanaged_count": unmanaged_count,
        "unmanaged_size": fmt_mb(unmanaged_bytes),
        "trash_count": len(trash_items),
        "trash_size": fmt_mb(trash_bytes),
        "items": rows,
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if not root.is_dir():
        print(f"[INFO] 源码根目录不存在：{root}（尚无受管源码，无需清理）")
        return 0
    if not rows:
        print("[INFO] 当前过滤条件下无受管工作区。")
    for r in rows:
        print(f"  {r['name']} | status={r['status']} | {r['size']} | skill={r['skill_name']} | url={r['source_url']}")
    print(f"[INFO] 受管工作区（当前过滤后）：{len(rows)} 个，合计 {fmt_mb(total_bytes)}")
    if unmanaged_count:
        print(f"[WARN] 另有 {unmanaged_count} 个无有效标记目录（约 {fmt_mb(unmanaged_bytes)}），非本工具受管，绝不自动清理")
    print(f"[INFO] 回收暂存区 .trash：{len(trash_items)} 个，占用 {fmt_mb(trash_bytes)}（purge 默认仅预览，--yes 才真删）")
    return 0


def default_ws_name(url: str) -> str:
    base = url.rstrip("/").split("/")[-1] or "repo"
    if base.endswith(".git"):
        base = base[:-4]
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", base).strip(".-") or "repo"
    stamp = time.strftime("%Y%m%d-%H%M%S")
    return f"{stamp}-{safe}"


def cmd_clone(args) -> int:
    root = canonical_root(args.root)
    name = args.name or default_ws_name(args.url)
    assert_safe_name(name)
    if args.purpose not in ("search", "dev", "review", "merge"):
        raise SkillError(f"非法 purpose：{args.purpose}")
    dest = root / name
    if os.path.lexists(str(dest)):
        raise SkillError(f"目标工作区已存在，拒绝覆盖：{dest}")
    root.mkdir(parents=True, exist_ok=True)
    git_bin = shutil.which("git")
    if not git_bin:
        raise SkillError("未找到 git 命令，无法 clone（可先安装 git，或改用 register 登记已下载目录）")

    print(f"[INFO] 克隆到受管目录：{dest}（--depth 1）")
    proc = subprocess.run(
        [git_bin, "clone", "--depth", "1", "--", args.url, str(dest)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=args.timeout,
    )
    if proc.returncode != 0:
        print(f"[ERROR] git clone 失败：{(proc.stderr or proc.stdout)[-500:]}", file=sys.stderr)
        return 1
    fields = {
        "marker": MARKER_KEY,
        "source_url": args.url,
        "skill_name": args.skill or "",
        "purpose": args.purpose,
        "cloned_at": now_iso(),
        "status": "in-use",
    }
    write_marker(dest, fields)
    print(f"[OK] 已克隆并写入受管标记：{dest}（状态 in-use；用完后执行 release {name} 标记可释放）")
    return 0


def cmd_register(args) -> int:
    root = canonical_root(args.root)
    name = assert_safe_name(args.name)
    directory = resolve_direct_child(root, name)
    if require_marker_safe(directory):
        raise SkillError(f"该目录已经是带有效标记的受管工作区，无需重复登记：{directory}")
    if args.purpose not in ("search", "dev", "review", "merge"):
        raise SkillError(f"非法 purpose：{args.purpose}")
    fields = {
        "marker": MARKER_KEY,
        "source_url": args.url,
        "skill_name": args.skill or "",
        "purpose": args.purpose,
        "cloned_at": now_iso(),
        "status": "in-use",
    }
    if args.dry_run:
        print(f"[INFO] [dry-run] 将为 {directory} 写入受管标记")
        return 0
    write_marker(directory, fields)
    print(f"[OK] 已登记受管工作区：{directory}")
    return 0


def require_marker_safe(directory: Path) -> bool:
    fields = read_marker_fields(directory)
    return bool(fields and fields.get("marker") == MARKER_KEY)


def do_stage_one(root: Path, name: str, assume_yes: bool, dry_run: bool) -> tuple[bool, str, str]:
    """返回 (是否移入或计划移入, 原路径, 暂存路径)。错误抛 SkillError。"""
    directory = resolve_direct_child(root, name)
    fields = require_marker(directory)
    status = fields.get("status") or "in-use"
    if status not in VALID_STATUS:
        raise SkillError(f"标记 status 非法（{status}），拒绝自动处理：{name}")

    if status == "in-use" and not assume_yes:
        if not is_tty():
            raise SkillError(f"工作区状态为 in-use 且处于非交互环境，未加 --yes 拒绝移动：{name}（先 release 或加 --yes）")
        ans = input(f"工作区 {name} 状态为 in-use，确认移入回收暂存区？[y/N] ").strip()
        if ans not in ("y", "Y", "yes"):
            return False, str(directory), ""

    trash = root / TRASH_DIR
    stamp = time.strftime("%Y%m%d-%H%M%S")
    base_name = f"{name}-{stamp}"
    dest = trash / base_name
    n = 1
    while os.path.lexists(str(dest)):
        dest = trash / f"{base_name}-{n}"
        n += 1

    if dry_run:
        return True, str(directory), str(dest)

    trash.mkdir(parents=True, exist_ok=True)
    staged_epoch = int(time.time())
    updates = {
        "status": "staged",
        "staged_at": now_iso(),
        "staged_epoch": str(staged_epoch),
        "staged_from": name,
    }
    update_marker_fields(directory, updates)
    try:
        os.rename(str(directory), str(dest))
    except Exception as exc:
        # 移回之前的标记状态
        update_marker_fields(
            directory,
            {"status": status},
            remove=("staged_at", "staged_epoch", "staged_from"),
        )
        raise SkillError(f"移动失败（可能文件被占用），已还原标记状态：{name}（{exc}）") from exc
    return True, str(directory), str(dest)


def _do_stage_common(root: Path, target: str | None, skill: str | None, assume_yes: bool, dry_run: bool) -> tuple[int, list[dict]]:
    results = []
    ok_count = 0
    if target and target != "all":
        moved, src, dst = do_stage_one(root, target, assume_yes, dry_run)
        results.append({"ok": moved, "from": src, "to": dst})
        return (1 if moved else 0), results

    if not root.is_dir():
        raise SkillError(f"源码根目录不存在：{root}")
    for d in iter_root_children(root):
        fields = read_marker_fields(d)
        if fields is None or fields.get("marker") != MARKER_KEY:
            continue
        if skill and fields.get("skill_name", "") != skill:
            continue
        status = fields.get("status") or "in-use"
        # 批量模式不交互逐个追问：只收 releasable，除非用户显式 --yes
        if status != "releasable" and not assume_yes:
            results.append({"ok": False, "skipped": True, "from": str(d), "reason": f"status={status}（未加 --yes 批量不移动）"})
            continue
        moved, src, dst = do_stage_one(root, d.name, True, dry_run)
        if moved:
            ok_count += 1
        results.append({"ok": moved, "from": src, "to": dst})
    return ok_count, results


def cmd_stage(args, mode: str) -> int:
    root = canonical_root(args.root)
    if mode == "auto":
        # auto 仅处理 releasable，绝不移动 in-use
        args.yes = False
        count, items = _do_stage_common(root, None, args.skill, False, args.dry_run)
    elif mode == "release":
        if not args.target or args.target == "all":
            # release 支持批量把 in-use 标为 releasable，但不移动文件
            if not args.skill:
                raise SkillError("批量 release（不指定具体目录名）必须同时用 --skill 限定范围，避免误标全部源码")
            root_nonexist = not root.is_dir()
            if root_nonexist:
                raise SkillError(f"源码根目录不存在：{root}")
            changed = 0
            for d in iter_root_children(root):
                fields = read_marker_fields(d)
                if not fields or fields.get("marker") != MARKER_KEY or fields.get("skill_name") != args.skill:
                    continue
                if not args.dry_run:
                    update_marker_fields(d, {"status": "releasable", "releasable_at": now_iso()})
                changed += 1
            print(f"[OK] 已标记 releasable 工作区 {changed} 个（dry_run={args.dry_run}，文件未移动）")
            return 0
        directory = resolve_direct_child(root, assert_safe_name(args.target))
        require_marker(directory)
        if not args.dry_run:
            update_marker_fields(directory, {"status": "releasable", "releasable_at": now_iso()})
        print(f"[{'INFO' if args.dry_run else 'OK'}] 已标记 releasable：{directory}（下次 auto 或 stage all 将移入暂存区）")
        return 0
    else:
        count, items = _do_stage_common(root, args.target, args.skill, args.yes, args.dry_run)

    label = "dry-run 预览" if args.dry_run else "执行完成"
    for it in items:
        if it.get("skipped"):
            print(f"  [SKIP] {Path(it['from']).name} -> {it['reason']}")
        elif it["ok"]:
            print(f"  {it['from']} -> {it['to']}")
    verb = "计划移入" if args.dry_run else "已移入"
    print(f"[INFO] {label}：{verb}暂存 {count} 个（冷静期默认 {args.retention_hint} 天，期间可用 restore 恢复；purge --yes 才永久删除）")
    return 0


def cmd_restore(args) -> int:
    root = canonical_root(args.root)
    staged_name = assert_safe_name(args.target or "")
    trash = root / TRASH_DIR
    src = resolve_direct_child(root, staged_name, base_dir=trash) if trash.is_dir() else None
    if src is None:
        raise SkillError(f"暂存区中不存在：{trash / staged_name}")
    fields = require_marker(src)
    orig = fields.get("staged_from") or STAMP_SUFFIX_RE.sub("", staged_name)
    assert_safe_name(orig)
    dest = root / orig
    if os.path.lexists(str(dest)):
        raise SkillError(f"目标位置已存在同名条目，拒绝覆盖恢复：{dest}")

    if args.dry_run:
        print(f"[INFO] [dry-run] 将恢复：{src} -> {dest}")
        return 0
    os.rename(str(src), str(dest))
    update_marker_fields(dest, {"status": "in-use"}, remove=("staged_at", "staged_epoch", "staged_from"))
    print(f"[OK] 已恢复：{dest}（状态重置为 in-use）")
    return 0


def _staged_epoch_of(directory: Path, fields: dict[str, str]) -> tuple[int | None, str]:
    raw = fields.get("staged_epoch", "").strip()
    if raw.isdigit():
        return int(raw), "staged_epoch"
    # 兼容历史标记：用 marker 文件自身的 mtime（标记在 stage 时被重写，文件 mtime 必然刷新）
    marker = directory / MARKER_FILE
    try:
        return int(marker.stat().st_mtime), "marker_mtime_fallback"
    except OSError:
        return None, "missing"


def cmd_purge(args) -> int:
    root = canonical_root(args.root)
    trash = root / TRASH_DIR
    if not trash.is_dir():
        if args.json:
            empty_summary = {
                "dry_run": not (args.yes and not args.dry_run),
                "retention_days": args.older_than,
                "candidate_count": 0,
                "candidate_bytes": 0,
                "skipped_count": 0,
                "deleted": 0,
                "freed_bytes": 0,
                "candidates": [],
                "skipped": [],
            }
            print(json.dumps(empty_summary, ensure_ascii=False, indent=2))
        else:
            print("[INFO] 暂存区为空，无需清理。")
        return 0
    if is_reparse_point(trash):
        raise SkillError(f"安全拒绝：暂存区本身是链接/重解析点：{trash}")

    now_epoch = int(time.time())
    retention = args.older_than
    candidates = []
    skipped = []
    for p in sorted(trash.iterdir()):
        if p.name.startswith(".") or is_reparse_point(p) or not p.is_dir():
            if not p.name.startswith("."):
                skipped.append((p.name, "链接/非目录"))
            continue
        real = p.resolve()
        if real.parent != trash.resolve():
            skipped.append((p.name, "路径逃逸"))
            continue
        fields = read_marker_fields(real)
        if not fields or fields.get("marker") != MARKER_KEY or fields.get("status") != "staged":
            skipped.append((p.name, "非受管 staged 项（缺合法标记或 status 非 staged）"))
            continue
        epoch, source_kind = _staged_epoch_of(real, fields)
        if epoch is None:
            skipped.append((p.name, "无法确定暂存时间"))
            continue
        age_secs = now_epoch - epoch
        if age_secs >= retention * 86400:
            candidates.append((real, age_secs, source_kind, dir_size_bytes(real)))
        else:
            skipped.append((p.name, f"冷静期未满（已暂存 {age_secs // 3600} 小时 { (age_secs % 3600) // 60 } 分，阈值 {retention} 天）"))

    total_bytes = sum(c[3] for c in candidates)
    will_delete = args.yes and not args.dry_run

    summary = {
        "dry_run": not will_delete,
        "retention_days": retention,
        "candidate_count": len(candidates),
        "candidate_bytes": total_bytes,
        "skipped_count": len(skipped),
        "deleted": 0,
        "freed_bytes": 0,
    }

    if args.json and not will_delete:
        summary["candidates"] = [str(c[0]) for c in candidates]
        summary["skipped"] = [{"name": n, "reason": r} for n, r in skipped]
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if not args.json:
        if candidates:
            print(f"[INFO] 超过冷静期（{retention} 天）的候选暂存项 {len(candidates)} 个，合计 {fmt_mb(total_bytes)}：")
            for path, age_s, kind, sz in candidates:
                print(f"  {path.name} | {fmt_mb(sz)} | 已暂存 {age_s // 86400} 天 | 时间依据={kind}")
        else:
            print(f"[INFO] 暂存区中没有达到 {retention} 天冷静期的受管条目。")
        for name, reason in skipped:
            print(f"  [SKIP] {name} -> {reason}")
        if not will_delete:
            print("[INFO] 当前为默认 dry-run 预览，未删除任何内容。确认永久删除请加 --yes（如需跳过冷静期立即清空，显式加 --older-than 0 --yes）。")
    if not will_delete:
        return 0

    deleted = 0
    freed = 0
    for path, _age, _kind, sz in candidates:
        # 删除前再次核对真实父目录与标记状态，防止竞态
        if path.resolve().parent != trash.resolve() or is_reparse_point(path):
            print(f"[WARN] 删除前路径校验未通过，跳过：{path}", file=sys.stderr)
            continue
        fields_now = read_marker_fields(path)
        if not fields_now or fields_now.get("status") != "staged":
            print(f"[WARN] 删除前状态已变化，跳过：{path.name}", file=sys.stderr)
            continue
        try:
            rmtree_robust(path)
            deleted += 1
            freed += sz  # 先算好大小再删，绝不在删完后 du 已消失目录
        except Exception as exc:
            print(f"[WARN] 永久删除失败（可能被占用）：{path}（{exc}）", file=sys.stderr)

    summary["deleted"] = deleted
    summary["freed_bytes"] = freed
    if args.json:
        summary["skipped"] = [{"name": n, "reason": r} for n, r in skipped]
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"[OK] 已永久删除 {deleted} 个条目，实际释放 {fmt_mb(freed)}（{freed} 字节）")
    return 0


def main(argv: list[str] | None = None) -> int:
    _configure_utf8()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", "-Root", default=".cache/sources", help="受管源码根目录（默认 .cache/sources）")
    common.add_argument("--dry-run", "-DryRun", action="store_true", help="只预览不修改")

    ap = argparse.ArgumentParser(description="受管源码工作区安全两段式回收（纯标准库）")
    sub = ap.add_subparsers(dest="cmd")

    p_list = sub.add_parser("list", parents=[common], help="列出受管与未受管目录占用")
    p_list.add_argument("--skill", "-Skill", default=None, help="按关联 skill 名过滤")
    p_list.add_argument("--json", action="store_true", help="JSON 输出")

    p_clone = sub.add_parser("clone", parents=[common], help="浅克隆仓库到受管目录并立即写标记")
    p_clone.add_argument("--url", required=True, help="git 仓库 URL")
    p_clone.add_argument("--name", default=None, help="自定义工作区目录名（默认 时间戳-仓库名）")
    p_clone.add_argument("--repo-name", dest="repo_name_alias", default=None, help="--name 的别名")
    p_clone.add_argument("--skill", "-Skill", default="", help="关联的 skill 名")
    p_clone.add_argument("--purpose", default="dev", help="search / dev / review / merge")
    p_clone.add_argument("--timeout", type=int, default=180, help="clone 超时秒数")

    p_reg = sub.add_parser("register", parents=[common], help="把已存在于受管根下的目录登记为受管工作区")
    p_reg.add_argument("--name", "-Target", required=True, help="受管根下的目录名")
    p_reg.add_argument("--url", required=True, help="来源 URL")
    p_reg.add_argument("--skill", "-Skill", default="", help="关联的 skill 名")
    p_reg.add_argument("--purpose", default="dev", help="search / dev / review / merge")

    p_rel = sub.add_parser("release", parents=[common], help="标记 status=releasable（不移动文件）")
    p_rel.add_argument("target", nargs="?", default=None, help="工作区名；配合 --skill 省略可批量标记")
    p_rel.add_argument("--skill", "-Skill", default=None, help="限定关联 skill 名")

    for name in ("stage", "auto", "restore", "purge"):
        p = sub.add_parser(name, parents=[common], help=f"{name} 命令")
        p.add_argument("target", nargs="?", default=None, help="目标工作区名（stage 可用 all）")
        p.add_argument("--skill", "-Skill", default=None, help="按关联 skill 名过滤")
        p.add_argument("--yes", "-Yes", "-y", dest="yes", action="store_true", help="跳过 in-use 确认 / 确认执行 purge 永久删除")
        p.add_argument("--older-than", "-OlderThan", dest="older_than", type=int, default=7, help="purge 冷静期天数（默认 7；0 表示不受冷静期限制）")
        if name == "purge":
            p.add_argument("--json", action="store_true", help="JSON 输出")

    args = ap.parse_args(argv)
    if not args.cmd:
        ap.print_help()
        return 0

    # 透传一个展示用冷静期提示（不影响判断）
    args.retention_hint = getattr(args, "older_than", 7) if getattr(args, "older_than", None) is not None else 7
    if args.cmd == "clone" and getattr(args, "repo_name_alias", None):
        args.name = args.repo_name_alias
    if args.cmd == "stage" and not args.target:
        print("[ERROR] stage 需要目标名称或 all（如确需全部请加 --yes）", file=sys.stderr)
        return 2

    try:
        if args.cmd == "list":
            return cmd_list(args)
        if args.cmd == "clone":
            return cmd_clone(args)
        if args.cmd == "register":
            return cmd_register(args)
        if args.cmd == "restore":
            return cmd_restore(args)
        if args.cmd == "purge":
            if args.older_than < 0:
                raise SkillError("--older-than 必须是非负整数")
            return cmd_purge(args)
        return cmd_stage(args, args.cmd)
    except SkillError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("[WARN] 用户中断操作。", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"[ERROR] 未预期异常：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
