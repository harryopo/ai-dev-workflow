"""core.memory_block — 用户轴核心块构建（双轴方案 T1，opt-in）。

核心块 = 从用户级宿主记忆库精选条目的 description 行，拼成的 always-in-context
摘要（双轴方案书 §2.4）：开场注入用，供 hook / MCP / CLI 调用。

规则（方案书契约）：
  - 优先读 CORE_FILES 三类文件（user-profile / 协作偏好 / 当前项目），
    不足 max_lines 时按文件名序用库内其他 hostlib 文件补足；
  - 每条取 description 前 80 字；整块 ≤ 500 字；
  - 解析失败/缺 frontmatter 的文件宽容跳过（核心块是读侧产物，不做 fail-closed）。

自测: `python -m core.memory_block`
"""
from __future__ import annotations

from pathlib import Path

from . import store

CORE_FILES = ("user-profile.md", "协作偏好.md", "当前项目.md")
MAX_LINES = 5          # 精选 3-5 条（不足有多少放多少）
MAX_LINE_CHARS = 80    # 每条 description 截断
MAX_BLOCK_CHARS = 500  # 整块字符上限


def _hostlib_files(root: Path) -> list[Path]:
    """CORE_FILES 优先、其余 .md 按名序补后的候选文件清单。"""
    ordered: list[Path] = []
    seen: set[Path] = set()
    for name in CORE_FILES:
        p = root / name
        if p.is_file():
            ordered.append(p)
            seen.add(p)
    for p in sorted(root.glob("*.md")):
        if p not in seen:
            ordered.append(p)
    return ordered


def build_core_block(user_memory_root: str | Path, max_lines: int = MAX_LINES) -> str:
    """拼装核心块：每条一行 `- 名称：描述`，整块 ≤ 500 字。

    供 hook_session_intro（开场注入）/ MCP / CLI 调用。目录不存在或库空返回 ""。
    """
    root = Path(user_memory_root)
    if not root.is_dir():
        return ""
    lines: list[str] = []
    total = 0
    for p in _hostlib_files(root):
        if len(lines) >= max_lines:
            break
        entries = store.parse("hostlib", p.read_text(encoding="utf-8", errors="ignore"),
                              path_hint=p.name)
        e = entries[0]
        desc = (e.title or "").strip()          # hostlib 的 title 即 frontmatter description
        if not desc or e.issues:                # 缺 frontmatter（issues 标记）跳过
            continue
        name = (e.id or p.stem).strip()
        line = f"- {name}：{desc[:MAX_LINE_CHARS]}"
        if total + len(line) > MAX_BLOCK_CHARS:  # 整块截断：放下就放，放不下停
            break
        lines.append(line)
        total += len(line)
    return "\n".join(lines)


def selftest():
    import tempfile
    ok = True
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        # 1. 三类文件齐全 → 三条全出
        (base / "user-profile.md").write_text(
            "---\nname: 用户画像\ndescription: 单人开发者，偏好先调研后行动\n---\n正文\n",
            encoding="utf-8")
        (base / "协作偏好.md").write_text(
            "---\nname: 协作偏好\ndescription: 中文交流，方案先行，勿擅自降配\n---\n正文\n",
            encoding="utf-8")
        (base / "当前项目.md").write_text(
            "---\nname: 当前项目\ndescription: agent-memory 记忆模块参考资产\n---\n正文\n",
            encoding="utf-8")
        block = build_core_block(base)
        ok &= block.count("\n") == 2 and "用户画像" in block and "当前项目" in block
        # 2. 长描述截 80
        (base / "当前项目.md").write_text(
            "---\nname: 当前项目\ndescription: " + "长" * 100 + "\n---\n正文\n",
            encoding="utf-8")
        line = [ln for ln in build_core_block(base).splitlines() if "当前项目" in ln][0]
        ok &= ("长" * 80) in line and ("长" * 81) not in line  # 恰好截到 80 字
        # 3. 非 hostlib 文件跳过；其他 hostlib 文件补足
        (base / "notlib.md").write_text("# 纯 Markdown，无 frontmatter\n", encoding="utf-8")
        (base / "extra.md").write_text(
            "---\nname: 补充条目\ndescription: 第四条\n---\n正文\n", encoding="utf-8")
        block = build_core_block(base)
        ok &= "补充条目" in block and "纯 Markdown" not in block
        # 4. 整块 500 截断：默认参数下 5 行×(7+80)=435 触不到上限，
        #    用 max_lines=10 + 每条 90 字描述构造必超场景（补足文件按名序先于 bulkN）
        for i in range(6):
            (base / f"bulk{i}.md").write_text(
                f"---\nname: b{i}\ndescription: {'x' * 90}\n---\n正文\n", encoding="utf-8")
        big = build_core_block(base, max_lines=10)
        ok &= len(big) <= 500 and big.count("\n") >= 4    # 截断生效且未空
        # 5. 空目录 → ""
        empty = base / "empty"
        empty.mkdir()
        ok &= build_core_block(empty) == "" and build_core_block(base / "nope") == ""
    print("memory_block selftest:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    import sys
    sys.exit(selftest())
