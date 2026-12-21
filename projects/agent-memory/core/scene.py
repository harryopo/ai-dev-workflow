"""core.scene — Tags 场景聚合（双轴方案 T3，opt-in）。

场景包 = 同 Tags 条目的聚合视图（方案书 §2.3，借鉴 A-Mem）：**不是新存储结构**，
是 Tags 的检索视图——同 Tag 条目天然构成一个场景包。

  scene(root, tag)       → 该 Tag 下全部条目（含已失效——留痕有价值，调用方按需过滤）
  scene_list(root)       → [(tag, count)] 全场景清单，按 count 降序

Tag 提取：knowledge 取 fields["Tags"]，learnings 取 meta["Tags"]；值按空格/顿号/逗号切分，
词级精确匹配（"deploy" 不命中 "deployment"）。

自测: `python -m core.scene`
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from . import store

_K = re.compile(r"^## \[K-\d{8}-\d+\]", re.M)
_TAG_SPLIT = re.compile(r"[\s、,，]+")
NOISE = ("/node_modules/", "/.git/", "/.mimosa/")


def _iter_md(root: Path):
    for p in sorted(Path(root).rglob("*.md")):
        s = p.as_posix()
        if any(n in f"/{s}" for n in NOISE):
            continue
        yield p


def _entry_tags(e: store.Entry) -> list[str]:
    """条目的 Tag 词表（knowledge 在 fields，learnings 在 meta；空格/顿号/逗号切分）。"""
    raw = e.fields.get("Tags") or e.meta.get("Tags") or ""
    return [t for t in _TAG_SPLIT.split(raw) if t]


def _all_entries(root: Path):
    """全库条目流：K- 前缀走 knowledge 解析，其余条目头走 learnings 解析。"""
    for p in _iter_md(root):
        text = p.read_text(encoding="utf-8", errors="ignore")
        if not _K.search(text):
            yield from store.parse("learnings", text)
            continue
        for e in store.parse("knowledge", text):
            yield e


def scene(root: str | Path, tag: str) -> list:
    """返回 Tag 命中的条目列表（词级精确匹配；含已失效条目，由调用方按需过滤）。"""
    return [e for e in _all_entries(root) if tag in _entry_tags(e)]


def scene_list(root: str | Path) -> list[tuple[str, int]]:
    """全场景清单 [(tag, count)]：count 降序，同数按 tag 字母序。"""
    counter: Counter = Counter()
    for e in _all_entries(root):
        counter.update(_entry_tags(e))
    return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))


def selftest():
    import tempfile
    ok = True
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "mem"
        (root / "knowledge").mkdir(parents=True)
        head = ("**置信度**：[V]　　**生效**：2026-11-10　　**记录**：2026-11-10　　"
                "**最后验证**：2026-11-10　　**适用版本**：main\n")
        # 两 K 条目（不同文件）共享 deploy
        (root / "knowledge" / "a.md").write_text(
            "## [K-20261110-001] 部署A\n\n" + head + "**结论**：rsync 直推\n"
            "**Tags**：deploy rsync\n**Related**：无\n", encoding="utf-8")
        (root / "knowledge" / "b.md").write_text(
            "## [K-20261110-002] 部署B\n\n" + head + "**已失效**：2026-11-10 起由 "
            "K-20261110-001 取代（原因：改用框架）。本条原地保留归档。\n"
            "**Related**：K-20261110-001\n**Tags**：deploy 旧方案\n", encoding="utf-8")
        # 一 LRN 条目同 tag
        (root / "LEARNINGS.md").write_text(
            "## [LRN-20261110-001] 部署教训\n\n**Logged**: 2026-11-10\n**Priority**: high\n"
            "**Status**: resolved\n**Summary**: 部署前先停服务\n"
            "**Metadata**\n- Source: error\n- Tags: deploy lesson\n", encoding="utf-8")
        # 一 K 条目不同 tag
        (root / "knowledge" / "c.md").write_text(
            "## [K-20261110-003] 前端\n\n" + head + "**结论**：样式走 Token\n"
            "**Tags**：frontend\n**Related**：无\n", encoding="utf-8")
        # 词级匹配：3 条命中 deploy（含 1 条已失效），"dep" 不命中，deployment 不存在
        hits = scene(root, "deploy")
        ok &= len(hits) == 3
        ok &= any("已失效" in e.fields for e in hits)          # 失效条目保留在视图内
        ok &= scene(root, "dep") == [] and scene(root, "deployment") == []
        ok &= len(scene(root, "frontend")) == 1
        # 场景清单：count 降序
        lst = scene_list(root)
        ok &= lst[0] == ("deploy", 3) and ("frontend", 1) in lst
        ok &= all(lst[i][1] >= lst[i + 1][1] for i in range(len(lst) - 1))
    print("scene selftest:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    import sys
    sys.exit(selftest())
