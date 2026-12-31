#!/usr/bin/env python3
"""内部共享模块（非独立 CLI）：导出清单、哈希核验、原子写与安全判断。

frontmatter 解析统一调用唯一实现 gates/fm_parser.py，不维护第二份解析逻辑。
只用 Python 标准库；文本一律 UTF-8 无 BOM、换行 LF。
"""

from __future__ import annotations

import ast
import importlib.util
import hashlib
import os
import re
import shutil
import stat
import sys
import time
from pathlib import Path

EXCLUDED_DIR_NAMES = {
    ".git", ".hg", ".svn", ".research", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "artifacts", "node_modules", ".venv",
}
EXCLUDED_FILE_NAMES = {
    ".dev-memory.md", ".DS_Store", "Thumbs.db", ".skill-workspace-source",
}
OPEN_SPEC_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ROOT_RESOURCE_DIRS = ("flows", "knowledge", "rubric", "references", "scripts", "templates", "assets")
TEXT_EXT = {".md", ".py", ".sh", ".ps1", ".json", ".yaml", ".yml", ".txt"}
CODE_PATH_IN_MD = re.compile(r"(?<![A-Za-z0-9_])((?:flows|knowledge|rubric|references|scripts|templates|assets|gates|tools)/[A-Za-z0-9_./{}-]+)")
PY_BASENAME_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_-]*)\.py\b")


class SkillError(Exception):
    """可向用户直接展示的受控错误。"""


def _load_fm_parser():
    p = Path(__file__).resolve().parent.parent / "gates" / "fm_parser.py"
    if not p.is_file():
        raise SkillError(f"找不到 frontmatter 解析器模块：{p}")
    spec = importlib.util.spec_from_file_location("skill_workspace_fm_parser", p)
    if spec is None or spec.loader is None:
        raise SkillError(f"无法加载 frontmatter 解析器模块：{p}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_FM = _load_fm_parser()


def parse_frontmatter(text: str) -> dict:
    try:
        return _FM.parse_frontmatter(text)
    except _FM.FrontmatterError as exc:
        raise SkillError(str(exc)) from exc


def split_markdown(text: str) -> tuple[str, str]:
    try:
        return _FM.split_markdown(text)
    except _FM.FrontmatterError as exc:
        raise SkillError(str(exc)) from exc


def read_text(p: Path) -> str:
    raw = p.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise SkillError(f"文件含 UTF-8 BOM，应为 UTF-8 无 BOM：{p}")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SkillError(f"文件不是合法 UTF-8：{p}（{exc}）") from exc


def read_text_lenient(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig", errors="replace")


def atomic_write_bytes(p: Path, data: bytes) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.tmp.{os.getpid()}.{time.time_ns()}")
    try:
        with open(tmp, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, p)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def atomic_write_text(p: Path, text: str) -> None:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    atomic_write_bytes(p, normalized.encode("utf-8"))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_reparse_point(p: Path) -> bool:
    """检测符号链接或 Windows Junction/挂载点等重解析点（不跟随）。"""
    try:
        st = os.lstat(str(p))
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", None)
    if flag is not None and getattr(st, "st_file_attributes", 0) & flag:
        return True
    return False


def fenced_line_numbers(text: str) -> set[int]:
    fenced: set[int] = set()
    open_at = None
    fence_char = None
    for idx, ln in enumerate(text.splitlines(), start=1):
        s = ln.strip()
        if s.startswith("```") or s.startswith("~~~"):
            ch = s[0]
            if open_at is None:
                open_at, fence_char = idx, ch
            elif ch == fence_char:
                fenced.update(range(open_at, idx + 1))
                open_at = None
    if open_at is not None:
        fenced.update(range(open_at, len(text.splitlines()) + 1))
    return fenced


def estimate_tokens(text: str) -> int:
    """无第三方分词器的保守估算：CJK/全角约 1 token/字，其余按约 4 非空白字符/token。"""
    cjk, other = 0, 0
    for ch in text:
        cp = ord(ch)
        if (0x2E80 <= cp <= 0x9FFF) or (0xF900 <= cp <= 0xFAFF) or (0xFF00 <= cp <= 0xFFEF):
            cjk += 1
        elif not ch.isspace():
            other += 1
    return cjk + (other + 3) // 4


def _is_excluded_file(name: str) -> bool:
    if name in EXCLUDED_FILE_NAMES:
        return True
    return name.endswith("~") or name.endswith(".bak") or ".bak-" in name or name.endswith(".tmp") or ".tmp." in name


def _rel_files_under(base: Path, skip_excluded: bool = True) -> list[Path]:
    out: list[Path] = []
    if not base.is_dir():
        return out
    for p in sorted(base.rglob("*")):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(base).parts
        if skip_excluded and any(part in EXCLUDED_DIR_NAMES for part in rel_parts[:-1]):
            continue
        if skip_excluded and _is_excluded_file(p.name):
            continue
        out.append(p)
    return out


def _find_pkg_script(source_root: Path, current_file: Path, mod_or_file: str) -> Path | None:
    """在包内查找脚本依赖文件（优先同级目录，再查 scripts/gates/tools），严格限制在源包内部且排除缓存目录。"""
    fname = mod_or_file if mod_or_file.endswith(".py") else f"{mod_or_file}.py"
    candidates = [
        current_file.parent / fname,
        source_root / "scripts" / fname,
        source_root / "gates" / fname,
        source_root / "tools" / fname,
    ]
    root_real = source_root.resolve()
    for cand in candidates:
        try:
            real = cand.resolve()
            rel_parts = real.relative_to(root_real).parts
        except (ValueError, OSError):
            continue
        if not real.is_file() or any(part in EXCLUDED_DIR_NAMES for part in rel_parts[:-1]) or _is_excluded_file(real.name):
            continue
        return real
    return None


def _expand_script_dependencies(source_root: Path, manifest: dict[str, Path]) -> None:
    """闭包收敛依赖：保证凡被收进清单的脚本在导出包里都能独立运行（含 import 模块与内部调用的脚本）。"""
    source_root = source_root.resolve()
    search_dirs = (source_root / "scripts", source_root / "gates", source_root / "tools")
    for _ in range(32):
        pending = False
        for _rel, abs_p in list(manifest.items()):
            suf = abs_p.suffix.lower()
            if suf not in (".py", ".sh", ".ps1"):
                continue
            try:
                text = read_text_lenient(abs_p)
            except Exception:
                continue
            found_names: set[str] = set()
            if suf == ".py":
                try:
                    tree = ast.parse(text)
                    for n in ast.walk(tree):
                        mods: list[str] = []
                        if isinstance(n, ast.Import):
                            mods.extend(a.name.split(".")[0] for a in n.names)
                        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                            mods.append(n.module.split(".")[0])
                        for m in mods:
                            if m and m != "__future__" and m not in sys.stdlib_module_names:
                                found_names.add(m)
                except SyntaxError:
                    pass
            found_names.update(m.group(1) for m in PY_BASENAME_RE.finditer(text))

            for mod in sorted(found_names):
                cand = _find_pkg_script(source_root, abs_p, mod)
                if cand is not None:
                    rel_key = cand.relative_to(source_root).as_posix()
                    if rel_key not in manifest:
                        manifest[rel_key] = cand
                        pending = True
        if not pending:
            break


def build_export_manifest(source_root: Path, subskill: str | None = None, include_changelog: bool = True) -> dict[str, Path]:
    """生成干净导出清单 {相对POSIX路径: 源绝对路径}，绝不修改源目录。

    subskill 指定时（如 skill-dev），把 subskills/<subskill>/ 提升到导出根，
    并按包根相对引用做闭包收集，保证提升后的独立包所有链接仍然有效。
    """
    source_root = source_root.resolve()
    manifest: dict[str, Path] = {}

    if subskill is None:
        for p in _rel_files_under(source_root):
            rel = p.relative_to(source_root).as_posix()
            if rel == "CHANGELOG.md" and not include_changelog:
                continue
            manifest[rel] = p
        return manifest

    sub_dir_name = subskill.replace("\\", "/").strip("/")
    sub_rel_dir = Path(sub_dir_name) if sub_dir_name.startswith("subskills/") else Path("subskills") / sub_dir_name
    sub_abs = (source_root / sub_rel_dir).resolve()
    try:
        sub_abs.relative_to(source_root)
    except ValueError as exc:
        raise SkillError(f"子技能路径逃逸出包根：{subskill}") from exc
    if not (sub_abs / "SKILL.md").is_file():
        raise SkillError(f"子技能不存在或缺少 SKILL.md：{sub_abs}")

    for p in _rel_files_under(sub_abs):
        rel = p.relative_to(sub_abs).as_posix()
        if rel != "CHANGELOG.md":
            manifest[rel] = p

    pending = True
    while pending:
        pending = False
        for _rel, abs_p in list(manifest.items()):
            if abs_p.suffix.lower() != ".md":
                continue
            text = read_text_lenient(abs_p)
            for m in CODE_PATH_IN_MD.finditer(text):
                cand = m.group(1).rstrip(".,;:)`'\"").rstrip("/")
                if "{" in cand or "}" in cand or not cand:
                    continue
                target = source_root / cand
                if not target.exists():
                    continue
                if target.is_dir():
                    for fp in _rel_files_under(target):
                        frel = fp.relative_to(source_root).as_posix()
                        if frel not in manifest:
                            manifest[frel] = fp
                            pending = True
                else:
                    frel = target.relative_to(source_root).as_posix()
                    if frel not in manifest and frel != "CHANGELOG.md":
                        manifest[frel] = target
                        pending = True
    _expand_script_dependencies(source_root, manifest)
    return dict(sorted(manifest.items()))


def populate_directory(manifest: dict[str, Path], dest_dir: Path) -> list[str]:
    """把清单复制进目标目录；文本统一 LF 与 UTF-8 无 BOM，二进制原样复制。"""
    written: list[str] = []
    for rel, src in sorted(manifest.items()):
        dst = dest_dir / Path(rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix.lower() in TEXT_EXT:
            data = read_text(src).replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
            dst.write_bytes(data)
        else:
            shutil.copyfile(src, dst)
        written.append(rel)
    return written


def verify_manifest(manifest: dict[str, Path], target_dir: Path) -> list[str]:
    """核对目标目录与清单一致（文本先统一 LF 比较）。返回差异描述列表。"""
    diffs: list[str] = []
    actual: set[str] = set()
    if target_dir.exists():
        for p in target_dir.rglob("*"):
            if p.is_file():
                actual.add(p.relative_to(target_dir).as_posix())
    expected = set(manifest.keys())
    for missing in sorted(expected - actual):
        diffs.append(f"缺文件：{missing}")
    for extra in sorted(actual - expected):
        diffs.append(f"多余文件：{extra}")
    for rel in sorted(expected & actual):
        dst = target_dir / Path(rel)
        try:
            if rel.lower().endswith(tuple(TEXT_EXT)):
                same = read_text(dst).replace("\r\n", "\n") == read_text(manifest[rel]).replace("\r\n", "\n")
            else:
                same = dst.read_bytes() == manifest[rel].read_bytes()
            if not same:
                diffs.append(f"内容不一致：{rel}")
        except Exception as exc:
            diffs.append(f"读取失败：{rel}（{exc}）")
    return diffs
