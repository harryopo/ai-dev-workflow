#!/usr/bin/env python3
"""机械门禁（纯 Python 标准库，零第三方依赖，单文件自包含）。

档位与策略：
- --profile spec        ：Agent Skills 开放规范 6 字段（默认，适用于跨宿主分发、package_skill 上传）
- --profile claude-code ：Claude Code 官方 21 字段（适用于仅在 Claude Code 使用的本地技能）
- --policy auto|workbench|universal：
    workbench 额外启用本工作台一致性约束（版本单一真值 + CHANGELOG 对账、评分/安全词表统一、evals 必需等）；
    universal 只跑通用规范/预算/引用/纯净度/卫生检查；auto 在存在 flows/ 与 subskills/ 时判定为 workbench。

退出码与输出：
- --level warn 恒退出 0（只报告）；--level strict 存在 ERROR 时退出 1。
- --json 时 stdout 只输出 JSON 数组，不夹杂任何人类可读文本；日志标记统一用纯文本，无 emoji。

用法：
  python check.py [SKILL_DIR] [--profile spec] [--level strict] [--policy auto] [--json]
  python check.py --level strict --export-target <导出目录>
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
DEFAULT_ROOT = Path(__file__).resolve().parent.parent
ROOT = DEFAULT_ROOT
PROFILE = "spec"
POLICY = "workbench"

SPEC_FIELDS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
CLAUDE_FIELDS = SPEC_FIELDS | {
    "when_to_use", "argument-hint", "arguments", "disable-model-invocation", "user-invocable",
    "disallowed-tools", "model", "effort", "context", "agent", "background", "hooks", "paths", "shell",
}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PLACEHOLDER_RE = re.compile(r"\$\{(SKILL_DIR|CLAUDE_SKILL_DIR|_CLAUDE_SKILL_DIR)\}")
VERSION_STR_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".research", "artifacts", "node_modules", ".venv"}
CODE_DIR_PREFIXES = ("flows", "knowledge", "rubric", "references", "scripts", "templates", "assets", "subskills", "gates", "tools")
CODE_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_:/.])((?:\.\.?/)?(?:" + "|".join(CODE_DIR_PREFIXES) + r")/[A-Za-z0-9_./-]+)")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+[^)]*)?\)")
TREE_CHARS = "│├└┌┐┘┤┬┴┼─"

NEG_WORDS = ("不要", "不得", "禁止", "不使用", "不用", "不", "拒绝", "废弃", "旧的", "而非", "混用", "避免", "误", "反例", "错误", "已淘汰", "历史", "曾")
DEPRECATED_RUBRIC_RE = re.compile(r"(120|10|12)\s*(?:个)?\s*(维度|分制)")
SAFETY_LETTER_RE = re.compile(r"((?:>=|<=|≥|≤)\s*[ABCD](?![A-Za-z])|评级\s*[:：为是]?\s*[ABCD](?![A-Za-z])|[ABC]\s*级)")
VERSION_ANNOT_RE = re.compile(r"v[0-9]+\.[0-9]+(?:\.[0-9]+)?\s*(?:新增|升级|更新|修改)")
CHANGELOG_HEADING_RE = re.compile(r"^#{1,4}\s*.*(?:更新日志|版本历史|更新记录|升级纪要|变更日志|迁移指南)")
TODO_RE = re.compile(r"\b(TODO|FIXME|HACK)\b")

BAD_CHAR_RANGES = [
    (0x200B, 0x200D), (0xFEFF, 0xFEFF),  # 零宽字符 / BOM
    (0x202A, 0x202E), (0x2066, 0x2069),  # 双向文本控制字符（官方打包拒绝）
    (0xE000, 0xF8FF),                    # 私用区字符
]


def findings():
    out: list[tuple[str, str, str, str]] = []

    def add(check: str, level: str, path, msg: str) -> None:
        p = Path(str(path)) if not isinstance(path, Path) else path
        try:
            rel = os.path.relpath(str(p), str(ROOT)).replace("\\", "/")
        except ValueError:
            rel = str(p).replace("\\", "/")
        out.append((check, level, rel, msg))

    return out, add


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig", errors="replace")


def walk_files(exts: set[str] | None = None) -> list[Path]:
    res = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        parts = p.relative_to(ROOT).parts
        if any(part in SKIP_DIRS for part in parts[:-1]):
            continue
        if exts is not None and p.suffix.lower() not in exts:
            continue
        res.append(p)
    return res


def skill_md_files() -> list[Path]:
    return [p for p in walk_files({".md"}) if p.name == "SKILL.md"]


sys.path.insert(0, str(Path(__file__).resolve().parent))
from fm_parser import parse_frontmatter as _fm_parse_frontmatter


def parse_frontmatter_text(text: str) -> dict:
    return _fm_parse_frontmatter(text)


def frontmatter(p: Path):
    """便捷接口：返回 (fields, order, closed)。"""
    try:
        parsed = parse_frontmatter_text(read(p))
        return parsed["fields"], parsed["order"], True
    except ValueError:
        return {}, [], False


# ---------- 1. frontmatter 规范与值约束 ----------

def _contains_bad_char(s: str) -> str | None:
    for ch in s:
        cp = ord(ch)
        for lo, hi in BAD_CHAR_RANGES:
            if lo <= cp <= hi:
                return f"U+{cp:04X}"
    return None


def check_frontmatter(add):
    allowed = SPEC_FIELDS if PROFILE == "spec" else CLAUDE_FIELDS
    for p in skill_md_files():
        if "gates" in p.relative_to(ROOT).parts[:1]:
            continue
        try:
            parsed = parse_frontmatter_text(read(p))
        except ValueError as exc:
            add("frontmatter", "ERROR", p, str(exc))
            continue
        fields, order = parsed["fields"], parsed["order"]
        for k in order:
            if k not in allowed:
                hint = "跨宿主规范只允许 6 个字段（自定义键放 metadata 字符串值）" if PROFILE == "spec" else "Claude Code 官方字段共 21 个，检查拼写"
                add("frontmatter", "ERROR", p, f"非规范字段：{k}（{hint}）")

        if "name" not in fields:
            add("frontmatter", "ERROR", p, "缺 name")
        else:
            name = fields["name"]
            if not isinstance(name, str) or not name.strip():
                add("frontmatter", "ERROR", p, "name 必须是非空字符串")
            else:
                if name != name.strip():
                    add("frontmatter", "ERROR", p, f"name 首尾含空白：{name!r}")
                if len(name) > 64 or not NAME_RE.match(name):
                    add("frontmatter", "ERROR", p, f"name 不符合 kebab-case（1-64 位小写字母/数字/单连字符，无首尾或连续连字符）：{name}")
                if name != p.parent.name:
                    add("frontmatter", "ERROR", p, f"name={name} 必须与所在目录名 {p.parent.name} 一致")
                low = name.lower()
                if low in ("synced", "anthropic-skills") or low.startswith("anthropic-skills:"):
                    add("frontmatter", "ERROR" if PROFILE == "claude-code" else "WARN", p,
                        f"name 命中 Claude Code 保留名（不会被加载）：{name}")

        if "description" not in fields:
            add("frontmatter", "ERROR", p, "缺 description")
        else:
            desc = fields["description"]
            if not isinstance(desc, str) or not desc.strip():
                add("frontmatter", "ERROR", p, "description 必须是非空字符串")
            else:
                if len(desc.strip()) > 1024:
                    add("frontmatter", "ERROR", p, f"description 超过 1024 字符（{len(desc.strip())}）")
                if "<" in desc or ">" in desc:
                    add("frontmatter", "ERROR", p, "description 含尖括号 < 或 >（官方 quick_validate / 打包上传硬拒绝）")
                bad = _contains_bad_char(desc)
                if bad:
                    add("frontmatter", "ERROR", p, f"description 含禁止字符 {bad}（零宽/双向控制/私用区，官方拒绝）")
                if "\u00a0" in desc:
                    add("frontmatter", "ERROR", p, "description 含不换行空格 NBSP（官方打包拒绝项）")
                if desc != desc.strip() or "  " in desc:
                    add("frontmatter", "WARN", p, "description 含首尾空白或连续双空格，打包/上传前建议清理")

        if "compatibility" in fields:
            comp = fields["compatibility"]
            if not isinstance(comp, str) or not comp.strip() or len(comp) > 500:
                add("frontmatter", "ERROR", p, "compatibility 必须是非空字符串且不超过 500 字符")

        if "metadata" in fields:
            meta = fields["metadata"]
            if not isinstance(meta, dict):
                add("frontmatter", "ERROR", p, "metadata 必须是 YAML map（键值映射），不是标量或列表")
            else:
                for mk, mv in meta.items():
                    if not isinstance(mk, str) or not mk:
                        add("frontmatter", "ERROR", p, "metadata 键必须是非空字符串")
                    if PROFILE == "spec" and not isinstance(mv, str):
                        add("frontmatter", "ERROR", p, f"metadata.{mk} 的值不是字符串（开放规范要求 string->string，数字/日期请加引号）：{mv!r}")
                    if mk in CLAUDE_FIELDS - {"license", "compatibility", "metadata"}:
                        add("frontmatter", "WARN", p, f"metadata 键名复用了 frontmatter 字段名 {mk}，官方建议避免（version 除外不冲突）")

        if "allowed-tools" in fields:
            at = fields["allowed-tools"]
            ok_type = isinstance(at, str) and bool(at.strip()) if PROFILE == "spec" else (
                (isinstance(at, str) and bool(at.strip())) or (isinstance(at, list) and all(isinstance(x, str) for x in at))
            )
            if not ok_type:
                add("frontmatter", "ERROR", p, f"allowed-tools 类型不符（spec 档要求非空空格分隔字符串；claude-code 档可为字符串或字符串列表）")
            else:
                joined = at if isinstance(at, str) else " ".join(at)
                if re.search(r"(^|\s)(Bash|PowerShell|Bash\(\*\)|PowerShell\(\*\))($|\s)", joined):
                    add("frontmatter", "WARN", p, "allowed-tools 预授权了宽泛 Shell 执行权限，扩大攻击面；无必要建议移除该字段走正常权限审批")

        if PROFILE == "claude-code":
            if "context" in fields and fields["context"] != "fork":
                add("frontmatter", "ERROR", p, "context 当前官方仅支持 fork")
            if "agent" in fields and fields.get("context") != "fork":
                add("frontmatter", "WARN", p, "agent 字段仅在 context: fork 时生效")
            if "background" in fields and fields.get("context") != "fork":
                add("frontmatter", "WARN", p, "background 字段仅在 context: fork 时生效")
            if "effort" in fields and fields["effort"] not in ("low", "medium", "high", "xhigh", "max"):
                add("frontmatter", "ERROR", p, "effort 必须是 low / medium / high / xhigh / max")
            if "shell" in fields and fields["shell"] not in ("bash", "powershell"):
                add("frontmatter", "ERROR", p, "shell 必须是 bash 或 powershell")
            for bfield in ("disable-model-invocation", "user-invocable", "background"):
                if bfield in fields:
                    bv = fields[bfield]
                    valid_b = isinstance(bv, bool) or (isinstance(bv, (int, str)) and str(bv).lower() in ("yes", "no", "on", "off", "1", "0", "true", "false"))
                    if not valid_b:
                        add("frontmatter", "ERROR", p, f"{bfield} 必须是布尔值（官方也接受 yes/no/on/off/1/0）")
            if isinstance(fields.get("description"), str) and isinstance(fields.get("when_to_use"), str):
                if len(fields["description"].strip()) + len(fields["when_to_use"].strip()) > 1536:
                    add("frontmatter", "WARN", p, "description + when_to_use 超过 1,536 字符，Claude Code 列表展示会截断")

            # fork 默认后台且不继承历史：与多轮问话需求冲突预警
            body = parsed["body"]
            if fields.get("context") == "fork" and str(fields.get("background", "true")).lower() != "false":
                if re.search(r"(必问|每轮.*问|多轮.*问|等待用户回答|暂停.*确认)", body):
                    add("frontmatter", "WARN", p, "context: fork 默认后台运行且不继承对话历史，与强制多轮问话冲突；交互流程建议 inline 或显式 background: false")


# ---------- 2. name 与目录名（保留独立函数便于单独调用/测试） ----------

def check_name_dir(add):
    for p in skill_md_files():
        try:
            fields = parse_frontmatter_text(read(p))["fields"]
        except ValueError:
            continue
        name = fields.get("name")
        if isinstance(name, str) and name.strip() and name != p.parent.name:
            # check_frontmatter 已报；避免重复，独立调用时仍保证输出
            add("name-dir", "ERROR", p, f"name={name} 与目录名 {p.parent.name} 不一致")


# ---------- 3. 正文预算（替代错误的 size-budget frontmatter） ----------

def check_budget(add):
    hard_lines = 500 if POLICY == "workbench" else 10**9
    soft_lines = 500
    for p in skill_md_files():
        try:
            parsed = parse_frontmatter_text(read(p))
        except ValueError:
            continue  # frontmatter 语法错误已由 check_frontmatter 报告，避免级联崩溃
        body = parsed["body"]
        n_lines = len(body.splitlines())
        est_tok = _estimate_tokens(body)
        if n_lines > hard_lines:
            add("budget", "ERROR", p, f"SKILL.md 正文 {n_lines} 行，超出工作台硬约束 500 行（请下沉到 references/flows）")
        elif n_lines > soft_lines:
            add("budget", "WARN", p, f"SKILL.md 正文 {n_lines} 行，超过官方建议 500 行")
        if est_tok > 5000:
            lvl = "ERROR" if POLICY == "workbench" else "WARN"
            add("budget", lvl, p, f"SKILL.md 正文估算约 {est_tok} tokens，超过官方建议 <5,000 tokens")


def _estimate_tokens(text: str) -> int:
    cjk, other = 0, 0
    for ch in text:
        cp = ord(ch)
        if (0x2E80 <= cp <= 0x9FFF) or (0xF900 <= cp <= 0xFAFF) or (0xFF00 <= cp <= 0xFFEF):
            cjk += 1
        elif not ch.isspace():
            other += 1
    return cjk + (other + 3) // 4


# ---------- 4. 路径变量与 SKILL.md 纯净度 ----------

def _fenced_set(text: str) -> set[int]:
    fenced, open_at, ch_open = set(), None, None
    lines = text.splitlines()
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        if s.startswith("```") or s.startswith("~~~"):
            ch = s[0]
            if open_at is None:
                open_at, ch_open = i, ch
            elif ch == ch_open:
                fenced.update(range(open_at, i + 1))
                open_at = None
    if open_at is not None:
        fenced.update(range(open_at, len(lines) + 1))
    return fenced


def check_placeholders(add):
    for p in walk_files({".md"}):
        for i, line in enumerate(read(p).splitlines(), 1):
            for m in PLACEHOLDER_RE.finditer(line):
                add("placeholder", "ERROR", p, f"L{i} 残留宿主私有路径变量 ${{{m.group(1)}}}（跨宿主请用包根相对路径或 {{技能目录}} 命令占位）")


def check_purity(add):
    for p in skill_md_files():
        raw = read(p)
        try:
            parsed = parse_frontmatter_text(raw)
            desc = parsed["fields"].get("description", "")
            if isinstance(desc, str) and re.search(r"(?<![A-Za-z0-9])v[0-9]+\.[0-9]+(?:\.[0-9]+)?", desc):
                add("purity", "ERROR", p, "description 含版本号标记（违反工作区 §10：description 只写能力与触发词）")
        except ValueError:
            pass
        fenced = _fenced_set(raw)
        for i, ln in enumerate(raw.splitlines(), 1):
            if i in fenced:
                continue
            if CHANGELOG_HEADING_RE.match(ln):
                add("purity", "ERROR", p, f"L{i} SKILL.md 含版本演进/迁移章节（应移入 CHANGELOG.md）：{ln.strip()[:60]}")
            for m in VERSION_ANNOT_RE.finditer(ln):
                # 反例教学文本（讲“不要写 vX.Y 新增”）在表格/引号里允许，给 NEG_WORDS 语境豁免
                before = ln[max(0, m.start() - 14): m.start()]
                if any(w in before for w in ("反模式", "反例", "禁止", "不要", "如", "示例", "教学", "清除", "剥离", "检测", "检查")):
                    continue
                add("purity", "ERROR", p, f"L{i} 含自身版本演进标注：{m.group(0)}（移入 CHANGELOG.md）")
            for tm in TODO_RE.finditer(ln):
                add("purity", "WARN" if POLICY != "workbench" else "ERROR", p, f"L{i} 未清理的 {tm.group(1)} 标记")


# ---------- 5. 引用路径存在性与不逃逸 ----------

def _nearest_skill_root(p: Path) -> Path:
    d = p.parent
    while True:
        if (d / "SKILL.md").is_file():
            return d
        if d == ROOT or d.parent == d:
            return ROOT
        d = d.parent


def _skip_ref(raw: str) -> bool:
    if not raw:
        return True
    low = raw.lower()
    if low.startswith(("http://", "https://", "mailto:", "tel:", "#", "file://", "javascript:")):
        return True
    if raw.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:[\\/]", raw):
        return True
    if raw.startswith("../"):
        return False  # 不跳过，交给逃逸检查判 ERROR
    if any(tok in raw for tok in ("{", "}", "<", ">", "...", "*")):
        return True
    if "xxx" in low or "path/to" in low or "yyyymmdd" in low:
        return True
    return False


def _clean_raw_link(raw: str) -> str:
    s = raw.strip().strip("<>").rstrip(",;，。；")
    if "#" in s:
        s = s.split("#", 1)[0]
    return s


def check_refs(add):
    watched = tuple(CODE_DIR_PREFIXES) + ("evals",)
    for p in walk_files({".md"}):
        rel_parts = p.relative_to(ROOT).parts
        if p.name == "CHANGELOG.md":
            continue  # 历史版本记录里的旧文件名允许失效
        text = read(p)
        fenced = _fenced_set(text)
        skill_root = _nearest_skill_root(p)

        for lineno, line in enumerate(text.splitlines(), 1):
            if lineno in fenced:
                continue  # 代码围栏与目录树示意图属于教学示例，不做包内链接硬判
            if any(c in line for c in TREE_CHARS):
                continue
            candidates: list[tuple[int, str]] = []
            for m in MD_LINK_RE.finditer(line):
                candidates.append((m.start(1), m.group(1)))
            for m in CODE_TOKEN_RE.finditer(line):
                tok = m.group(1)
                # 排除紧跟在反斜杠或命令变量后误拼出的片段
                candidates.append((m.start(1), tok))

            seen: set[tuple[int, str]] = set()
            for pos, raw0 in candidates:
                raw = _clean_raw_link(raw0)
                if not raw or (lineno, raw) in seen:
                    continue
                seen.add((lineno, raw))
                if _skip_ref(raw):
                    continue

                is_md_link = line[max(0, pos - 2):pos] == "]("
                # 正文裸提及可选目录类别（如 `references/`、`assets/`）不要求目录必须存在（按需创建目录原则）；
                # Markdown 显式链接到目录或文件仍必须存在。
                if not is_md_link and raw.endswith("/"):
                    continue
                looks_path = raw.startswith("../") or raw.startswith("./") or raw.startswith(watched) or (
                    is_md_link and "/" in raw and (raw.endswith(".md") or raw.endswith("/"))
                )
                if not looks_path:
                    continue

                if raw.startswith("../"):
                    target = (p.parent / raw.split("#")[0]).resolve()
                    try:
                        target.relative_to(ROOT.resolve())
                    except ValueError:
                        add("refs", "ERROR", p, f"L{lineno} 相对链接逃逸出包根：{raw}（请改用包根相对路径）")
                        continue

                sub_rel = raw[2:] if raw.startswith("./") else raw
                tried: list[Path] = []
                if raw.startswith("./") or raw.startswith("../"):
                    tried = [(p.parent / sub_rel).resolve()]
                else:
                    # 优先本技能根（子技能内 references/security.md），其次工作台包根（跨层共享资源）
                    tried = [(skill_root / sub_rel).resolve(), (ROOT / sub_rel).resolve()]

                ok = False
                escaped = False
                for t in tried:
                    try:
                        t.relative_to(ROOT.resolve())
                    except ValueError:
                        escaped = True
                        continue
                    if t.exists():
                        ok = True
                        break
                if escaped and not ok:
                    add("refs", "ERROR", p, f"L{lineno} 引用逃逸出包根：{raw}")
                elif not ok:
                    add("refs", "ERROR", p, f"L{lineno} 断链：{raw}（已按技能根与包根解析均未找到）")


# ---------- 6. 评分体系、安全词表与版本一致性（workbench 策略） ----------

def check_consistency(add):
    if POLICY != "workbench":
        return

    # 6.1 评分维度与分制唯一（按每个匹配项前的局部语境判断是否定/反例，兼容同行混合句）
    for p in walk_files({".md"}):
        if p.name == "CHANGELOG.md":
            continue
        text = read(p)
        for i, ln in enumerate(text.splitlines(), 1):
            for m in DEPRECATED_RUBRIC_RE.finditer(ln):
                before = ln[max(0, m.start() - 14): m.start()]
                if any(w in before for w in NEG_WORDS):
                    continue
                add("consistency", "ERROR", p, f"L{i} 出现非 Darwin 9 维/100 分制口径：{m.group(0)}（先改文档，不要靠注释豁免）")

    # 安全审查行严禁用 A/B/C/D 字母评级（ASCII >=/<= 与 Unicode ≥/≤ 一并覆盖）
    for p in walk_files({".md"}):
        if p.name == "CHANGELOG.md":
            continue
        for i, ln in enumerate(read(p).splitlines(), 1):
            if "安全" not in ln:
                continue
            for m in SAFETY_LETTER_RE.finditer(ln):
                before = ln[max(0, m.start() - 14): m.start()]
                if any(w in before for w in ("不得", "不要", "禁止", "严禁", "不用", "而非", "避免")):
                    continue
                add("consistency", "ERROR", p, f"L{i} 安全审查使用字母评级（应统一用 SAFE/WARNING/DANGER/BLOCK）：{ln.strip()[:60]}")
                break

    # 6.2 A/B 级区间口径唯一：A=90-100，B=75-89（E1 诊断评级，不决定改动保留）
    a_ranges: set[str] = set()
    b_ranges: set[str] = set()
    for p in walk_files({".md"}):
        if p.name == "CHANGELOG.md":
            continue
        for i, ln in enumerate(read(p).splitlines(), 1):
            # 形如 A（90-100）/ A：90-100 / A 级 90-100
            for m in re.finditer(r"(?<![A-Za-z])([AB])\s*(?:级)?\s*(?:[:：=]|（|\()?\s*(\d{2,3})\s*[-~–—]\s*(\d{2,3})", ln):
                val = f"{m.group(2)}-{m.group(3)}"
                if m.group(1) == "A":
                    a_ranges.add(val)
                    if val != "90-100":
                        add("consistency", "ERROR", p, f"L{i} A 级区间 {val} 与唯一口径 90-100 不一致")
                else:
                    b_ranges.add(val)
                    if val != "75-89":
                        add("consistency", "ERROR", p, f"L{i} B 级区间 {val} 与唯一口径 75-89 不一致")
    # 也检查表格行 `| 80-100 | A |`
    for p in walk_files({".md"}):
        if p.name == "CHANGELOG.md":
            continue
        for i, ln in enumerate(read(p).splitlines(), 1):
            for m in re.finditer(r"\|\s*(\d{2,3})\s*[-~–—]\s*(\d{2,3})\s*\|\s*([AB])\s*\|", ln):
                val = f"{m.group(1)}-{m.group(2)}"
                want = "90-100" if m.group(3) == "A" else "75-89"
                if val != want:
                    add("consistency", "ERROR", p, f"L{i} 表格评级区间 {m.group(3)}={val} 与唯一口径 {want} 不一致")

    # 6.3 安全评级词表唯一权威文件
    sec_owner = ROOT / "subskills" / "skill-review" / "references" / "security.md"
    if not sec_owner.is_file():
        add("consistency", "ERROR", ROOT, "缺少唯一安全审查规则文件 subskills/skill-review/references/security.md")
    else:
        defs = []
        for p in walk_files({".md"}):
            if p.name == "CHANGELOG.md":
                continue
            if re.search(r"(?m)^-\s*SAFE\s*[:：]\s*\S", read(p)):
                defs.append(p)
        if defs != [sec_owner]:
            add("consistency", "ERROR", sec_owner, f"SAFE 评级定义应只出现在 {sec_owner.relative_to(ROOT).as_posix()}，实际文件：{[str(d.relative_to(ROOT)) for d in defs]}")


def check_version(add):
    if POLICY != "workbench":
        return
    try:
        root_fm = parse_frontmatter_text(read(ROOT / "SKILL.md"))["fields"] if (ROOT / "SKILL.md").is_file() else {}
    except ValueError:
        root_fm = {}
    ver = (root_fm.get("metadata") or {}).get("version") if isinstance(root_fm.get("metadata"), dict) else None
    if not isinstance(ver, str) or not VERSION_STR_RE.match(ver):
        add("version", "ERROR", ROOT / "SKILL.md", "根 SKILL.md 必须在 metadata 中声明字符串版本号，如 metadata: {version: \"6.0.0\"}")
        ver = None

    for p in skill_md_files():
        if p.parent == ROOT:
            continue
        try:
            f = parse_frontmatter_text(read(p))["fields"]
        except ValueError:
            continue
        meta = f.get("metadata")
        if isinstance(meta, dict) and "version" in meta:
            add("version", "ERROR", p, "子技能 SKILL.md 不单独声明 version（全包唯一版本真值在根 SKILL.md 的 metadata.version）")

    changelog = ROOT / "CHANGELOG.md"
    if ver is not None:
        if not changelog.is_file():
            add("version", "ERROR", ROOT, "缺少 CHANGELOG.md（工作区 §10 要求版本记录归此且只追加）")
        else:
            ctext = read(changelog)
            heads = re.findall(r"(?m)^##\s+\[?v?([0-9]+\.[0-9]+\.[0-9]+)\]?", ctext)
            if not heads or heads[0] != ver:
                add("version", "ERROR", changelog, f"CHANGELOG.md 首个版本标题 {heads[0] if heads else '无'} 与根 metadata.version={ver} 不一致")


# ---------- 7. 官方 evals / trigger_evals schema 校验 ----------

def _validate_task_evals(p: Path, add, required: bool):
    if not p.is_file():
        if required:
            add("evals", "ERROR", p, "缺少 evals/evals.json")
        return
    try:
        data = json.loads(read(p))
    except Exception as exc:
        add("evals", "ERROR", p, f"evals JSON 解析失败：{exc}")
        return
    if not isinstance(data, dict):
        add("evals", "ERROR", p, "evals.json 顶层必须是对象")
        return
    extra_top = set(data.keys()) - {"skill_name", "evals"}
    if extra_top:
        add("evals", "ERROR", p, f"evals.json 含官方 schema 之外的顶层字段：{sorted(extra_top)}（对齐 schemas.md，仅保留 skill_name 与 evals）")
    skill_md = p.parent.parent / "SKILL.md"
    expected_skill = skill_md.parent.name
    if data.get("skill_name") != expected_skill:
        add("evals", "ERROR", p, f"skill_name={data.get('skill_name')!r} 与技能目录名 {expected_skill} 不一致")
    items = data.get("evals")
    if not isinstance(items, list) or not items:
        add("evals", "ERROR", p, "evals 必须是非空数组")
        return
    ids = []
    for idx, it in enumerate(items):
        if not isinstance(it, dict):
            add("evals", "ERROR", p, f"evals[{idx}] 不是对象")
            continue
        eid = it.get("id")
        if not isinstance(eid, int) or isinstance(eid, bool):
            add("evals", "ERROR", p, f"evals[{idx}].id 必须是整数")
        ids.append(eid)
        for f in ("prompt", "expected_output"):
            if not isinstance(it.get(f), str) or not it[f].strip():
                add("evals", "ERROR", p, f"evals[{idx}].{f} 必须是非空字符串")
        ex = it.get("expectations")
        if "assertions" in it and ex is None:
            add("evals", "ERROR", p, f"evals[{idx}] 使用了旧字段 assertions，官方 schemas.md 字段为 expectations（字符串数组）")
        if not isinstance(ex, list) or not ex or not all(isinstance(s, str) and s.strip() for s in ex):
            add("evals", "ERROR", p, f"evals[{idx}].expectations 必须是非空字符串数组（可客观核验的陈述）")
        files = it.get("files")
        if files is not None:
            if not isinstance(files, list):
                add("evals", "ERROR", p, f"evals[{idx}].files 必须是路径字符串数组")
            else:
                for fpath in files:
                    if not isinstance(fpath, str) or not (p.parent.parent / fpath).is_file():
                        add("evals", "ERROR", p, f"evals[{idx}].files 引用的测试输入文件不存在：{fpath}")
        # 防旧 10 维断言混入 expectations / expected_output
        for s in ([it.get("expected_output") or ""] + (ex if isinstance(ex, list) else [])):
            if not isinstance(s, str):
                continue
            for m in DEPRECATED_RUBRIC_RE.finditer(s):
                before = s[max(0, m.start() - 14): m.start()]
                if not any(w in before for w in NEG_WORDS):
                    add("evals", "ERROR", p, f"evals[{idx}] 期望/断言仍要求旧维度分制：{s[:60]}")
    if len(ids) != len(set(ids)):
        add("evals", "ERROR", p, f"evals[].id 存在重复：{sorted(str(x) for x in ids)}")


def _validate_trigger_evals(p: Path, add, required: bool):
    if not p.is_file():
        if required:
            add("evals", "ERROR", p, "缺少触发评测集 evals/trigger_evals.json（与任务执行 evals 分离）")
        return
    try:
        data = json.loads(read(p))
    except Exception as exc:
        add("evals", "ERROR", p, f"trigger_evals.json 解析失败：{exc}")
        return
    if not isinstance(data, list) or not data:
        add("evals", "ERROR", p, "trigger_evals.json 必须是非空数组：[{{\"query\": ..., \"should_trigger\": true/false}}]")
        return
    seen: dict[str, bool] = {}
    has_pos = has_neg = False
    for i, it in enumerate(data):
        if not isinstance(it, dict) or not isinstance(it.get("query"), str) or not it["query"].strip() or not isinstance(it.get("should_trigger"), bool):
            add("evals", "ERROR", p, f"trigger_evals[{i}] 必须形如 {{\"query\": \"非空字符串\", \"should_trigger\": 布尔值}}")
            continue
        q = " ".join(it["query"].split())
        st = it["should_trigger"]
        has_pos = has_pos or st
        has_neg = has_neg or (not st)
        if q in seen and seen[q] != st:
            add("evals", "ERROR", p, f"同一 query 同时标记触发与不触发：{it['query']}")
        seen[q] = st
    if POLICY == "workbench" and (not has_pos or not has_neg):
        add("evals", "ERROR", p, "触发评测集必须同时包含正例（should_trigger=true）与近邻反例（false）")


def check_evals(add):
    # workbench 开发态源码（含 evals/ 目录）强制两文件齐全；已整体剔除根 evals/ 的干净发布/部署成品允许无测试集目录
    root_req = POLICY == "workbench" and (ROOT / "evals").is_dir()
    _validate_task_evals(ROOT / "evals" / "evals.json", add, root_req)
    _validate_trigger_evals(ROOT / "evals" / "trigger_evals.json", add, root_req)
    for sub_skill in sorted((ROOT / "subskills").glob("*/SKILL.md")) if (ROOT / "subskills").is_dir() else []:
        ev_dir = sub_skill.parent / "evals"
        if ev_dir.is_dir() or root_req:
            _validate_task_evals(ev_dir / "evals.json", add, root_req)
    # 禁止遗留第二份冲突评测集 test-cases.json
    for legacy in (ROOT / "subskills").glob("*/evals/test-cases.json") if (ROOT / "subskills").is_dir() else []:
        add("evals", "ERROR", legacy, "发现遗留 test-cases.json（易与官方 evals.json 口径分裂；有效样本应合并入 evals.json）")


# ---------- 8. 包卫生、脚本纯 ASCII 与代码无 emoji ----------

def _has_emoji(s: str) -> str | None:
    for ch in s:
        cp = ord(ch)
        # 仅把 dingbats/emoji 区算作禁用符号；普通箭头不在代码日志里使用，统一归入检查提示
        for lo, hi in ((0x1F000, 0x1FAFF), (0x2600, 0x27BF), (0x2B00, 0x2BFF)):
            if lo <= cp <= hi:
                return ch
    return None


def check_hygiene(add):
    for p in sorted(ROOT.rglob("*")):
        parts = p.relative_to(ROOT).parts
        if ".git" in parts:
            continue
        if p.is_dir() and p.name in ("__pycache__", ".pytest_cache", ".mypy_cache"):
            add("hygiene", "ERROR" if POLICY == "workbench" else "WARN", p, f"存在缓存目录 {p.name}（用 PYTHONDONTWRITEBYTECODE=1 / python -B 运行并清理）")
        if p.is_file():
            if p.suffix == ".pyc" or p.name.endswith("~") or p.name.endswith(".bak") or ".bak-" in p.name:
                add("hygiene", "ERROR" if POLICY == "workbench" else "WARN", p, f"存在备份/字节码残留文件：{p.name}")
            if p.suffix.lower() == ".ps1":
                try:
                    raw_b = p.read_bytes()
                    non_ascii = any(b > 127 for b in raw_b)
                    if non_ascii:
                        add("hygiene", "ERROR", p, ".ps1 含非 ASCII 字节：Windows PowerShell 5.1 对无 BOM UTF-8 会按 ANSI 解码导致乱码甚至吞引号崩溃，请保持 .ps1 纯 ASCII 或改用 Python 核心脚本")
                except OSError:
                    pass

    for p in walk_files({".py", ".sh", ".ps1"}):
        if p.relative_to(ROOT).parts[0] not in ("gates", "scripts", "tools", "tests"):
            continue
        try:
            txt = read(p)
        except OSError:
            continue
        bad = _has_emoji(txt)
        if bad:
            add("code-emoji", "ERROR", p, f"代码/脚本中出现 emoji 或符号 {bad}（用户硬性偏好：代码、注释、日志、断言禁 emoji，用 [OK]/[WARN]/[ERROR]）")


CHECKS = [
    check_frontmatter,
    check_budget,
    check_placeholders,
    check_purity,
    check_refs,
    check_consistency,
    check_version,
    check_evals,
    check_hygiene,
]


def run_export_target_checks(targets: list[Path], args, add):
    if not targets:
        return
    sys.path.insert(0, str(DEFAULT_ROOT / "scripts"))
    try:
        from _skill_common import build_export_manifest
    except Exception as exc:
        add("export-target", "ERROR", DEFAULT_ROOT, f"无法加载导出清单模块 _skill_common：{exc}")
        return

    src_root = Path(args.path).resolve() if args.path else DEFAULT_ROOT
    manifest = build_export_manifest(src_root, subskill=None, include_changelog=not args.no_changelog)
    if args.exclude_evals:
        manifest = {rel: p for rel, p in manifest.items() if not rel.startswith("evals/")}

    for t in targets:
        t_abs = t.expanduser().resolve()
        if not t_abs.is_dir():
            add("export-target", "ERROR", t_abs, "导出目标目录不存在")
            continue
        expected = set(manifest.keys())
        actual = set()
        for p in t_abs.rglob("*"):
            if not p.is_file():
                continue
            rel_parts = p.relative_to(t_abs).parts
            if any(part in SKIP_DIRS for part in rel_parts[:-1]):
                continue
            if p.name == ".gitattributes":
                continue
            actual.add(p.relative_to(t_abs).as_posix())
        for rel in sorted(expected - actual):
            add("export-target", "ERROR", t_abs, f"导出位缺文件：{rel}")
        for rel in sorted(actual - expected):
            add("export-target", "ERROR", t_abs, f"导出位存在多余/陈旧文件：{rel}")
        text_ext = {".md", ".py", ".sh", ".ps1", ".json", ".yaml", ".yml", ".txt"}
        for rel in sorted(expected & actual):
            if rel.lower().endswith(tuple(text_ext)):
                same = read(manifest[rel]).replace("\r\n", "\n") == read(t_abs / rel).replace("\r\n", "\n")
            else:
                same = manifest[rel].read_bytes() == (t_abs / rel).read_bytes()
            if not same:
                add("export-target", "ERROR", t_abs, f"导出位内容漂移：{rel}")


def _configure_utf8():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    global ROOT, PROFILE, POLICY
    ap = argparse.ArgumentParser(description="门一 · 纯标准库机械校验门")
    ap.add_argument("path", nargs="?", default=None, help="待检查的 skill 目录（默认本门禁所属包根目录）")
    ap.add_argument("--level", choices=["warn", "strict"], default="warn", help="warn 恒退出 0；strict 有 ERROR 时退出 1")
    ap.add_argument("--profile", choices=["spec", "claude-code"], default="spec", help="frontmatter 规范档位")
    ap.add_argument("--policy", choices=["auto", "workbench", "universal"], default="auto", help="工作台附加策略档位")
    ap.add_argument("--json", action="store_true", help="stdout 仅输出 JSON 数组")
    ap.add_argument("--export-target", action="append", default=[], help="额外核对的干净导出目标目录（可重复；源码自检默认不耦合安装位）")
    ap.add_argument("--no-changelog", action="store_true", help="配合 --export-target：导出集不含 CHANGELOG.md")
    ap.add_argument("--exclude-evals", action="store_true", help="配合 --export-target：导出集不含根目录 evals/")
    args = ap.parse_args(argv)

    _configure_utf8()
    ROOT = Path(args.path).expanduser().resolve() if args.path else DEFAULT_ROOT
    PROFILE = args.profile
    policy = args.policy
    if policy == "auto":
        policy = "workbench" if ((ROOT / "flows").is_dir() and (ROOT / "subskills").is_dir()) else "universal"
    POLICY = policy

    out, add = findings()
    if not ROOT.is_dir() or not (ROOT / "SKILL.md").is_file():
        add("root", "ERROR", ROOT, "目标目录不存在或缺少 SKILL.md")
    else:
        for fn in CHECKS:
            fn(add)
        run_export_target_checks([Path(t) for t in args.export_target], args, add)

    items = [{"check": c, "level": l, "path": p, "msg": m} for c, l, p, m in out]
    errors = [x for x in items if x["level"] == "ERROR"]
    warns = [x for x in items if x["level"] == "WARN"]

    if args.json:
        print(json.dumps(items, ensure_ascii=False, indent=2))
    else:
        for x in items:
            tag = x["level"]
            print(f"[{tag}] {x['check']:14} | {x['path']} | {x['msg']}")
        print("-" * 72)
        print(f"合计 {len(items)} 条（ERROR {len(errors)} / WARN {len(warns)}）｜profile={args.profile} policy={policy} 档位={args.level}")

    return 1 if (args.level == "strict" and errors) else 0


if __name__ == "__main__":
    sys.exit(main())
