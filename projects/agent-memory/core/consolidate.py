"""core.consolidate — 巩固四操作的机械执行（决策由调用方/agent 判定）。

分工（与 super-memory 一致）：四操作的**判定**是 LLM 职责（grep 相似条目后四选一），
本模块负责判定的**机械落地**——编号计算、SUPERSEDE 留痕、UPDATE 追加记录、
NOOP 递增、ADD 建档 + 索引登记，全部走 store 的 fail-closed 校验。

判定防误判否决清单（M-HARDEN，借鉴 Graphiti 三层裁决与 Mem0 判定细则；判定者必读）：
  1. 数字/日期/限定词差异 ≠ 重复——"支持 3 个" 与 "支持 5 个" 是版本演进，不是同义；
  2. 进度/活动更新 ≠ 归属矛盾——"正在做 X" 之后的 "做完 X" 是推进，不推翻旧条目；
  3. 同义复述 → NOOP，不更新（防 churn：'喜欢披萨' vs '热爱披萨' 不改库）；
  4. UPDATE 沿用原 ID（所有既有引用不断链）；
  5. 新旧传达同一内容 → 保留信息量最大的一条；
  6. 只有新事实**明确使旧事实为假**才 SUPERSEDE——拿不准就 NOOP + Recurrence 递增。

P1 批新增（借鉴 Mem0/OpenMemory/Basic Memory）：
  - find_exact：内容级去重（capture 前查完全相同条目 → NOOP 递增，防同义复述入库）；
  - supersede(by=)：changed_by 来源审计（多客户端写同一库时可追溯谁改的）；
  - edit_entry：条目级结构化编辑（append/prepend/find_replace/set_metadata，
    Basic Memory 式——防"整文件重写丢内容"）。

自测: `python -m core.consolidate`
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path

from . import store


class ConsolidateError(Exception):
    pass


def next_id(root: Path, kind: str = "K", today: str | None = None) -> str:
    """当天同 kind 条目数 + 1（与 capture/K-NNN 规则同源，不许随机）。"""
    d = today or date.today().strftime("%Y%m%d")
    n = 0
    for p in Path(root).rglob("*.md"):
        try:
            t = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        n += len(re.findall(rf"^## \[{kind}-{d}-\d+\]", t, re.M))
    return f"{kind}-{d}-{n + 1:03d}"


def _norm_summary(s: str) -> str:
    return re.sub(r"\s+", "", s or "").lower()


def find_exact(root: Path, summary: str) -> list[str]:
    """内容级去重：返回与 summary 规范化后完全相同的条目 ID 列表（capture 前查重）。

    命中即 NOOP 语义（等价不写、Recurrence 递增）——防同义复述反复入库（Mem0 细则 3 的执行面）。
    """
    h = hashlib.sha256(_norm_summary(summary).encode()).hexdigest()
    out = []
    for p in Path(root).rglob("*.md"):
        try:
            t = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for e in store.parse("learnings", t) + store.parse("knowledge", t):
            s = e.fields.get("Summary") or e.fields.get("结论") or ""
            if _norm_summary(s) and hashlib.sha256(_norm_summary(s).encode()).hexdigest() == h:
                out.append(e.id)
    return out


def _file_containing(root: Path, entry_id: str) -> Path | None:
    for p in Path(root).rglob("*.md"):
        try:
            t = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if f"## [{entry_id}]" in t:
            return p
    return None


def _replace_entry_text(text: str, entry_id: str, new_block: str) -> str:
    pat = re.compile(rf"^## \[{re.escape(entry_id)}\].*?(?=^## \[|\Z)", re.M | re.S)
    if not pat.search(text):
        raise ConsolidateError(f"条目 {entry_id} 不在该文件中")
    return pat.sub(new_block.rstrip() + "\n", text, count=1)


def supersede(root: Path, old_id: str, new_entry_text: str,
              reason: str, today: str | None = None, by: str = "") -> dict:
    """SUPERSEDE：旧条目标 [已失效]（日期+取代者+原因三要素），新条目另存并 Related 回指。

    新条目文本须已是规范化 K 条目（含 Related 回指旧 ID）。
    by：来源审计（P1，借鉴 OpenMemory changed_by）——哪个客户端/工具执行的操作。
    返回 {old_file, new_file, new_id}。
    """
    d = today or date.today().strftime("%Y-%m-%d")
    new_id = re.search(r"^## \[(K-[^\]]+)\]", new_entry_text, re.M)
    if not new_id:
        raise ConsolidateError("新条目缺 K-ID 标题")
    new_id = new_id.group(1)
    old_file = _file_containing(root, old_id)
    if not old_file:
        raise ConsolidateError(f"旧条目 {old_id} 未找到")
    text = old_file.read_text(encoding="utf-8", errors="ignore")
    entries = store.parse("knowledge", text)
    old = next((e for e in entries if e.id == old_id), None)
    if not old:
        raise ConsolidateError(f"旧条目 {old_id} 解析失败")
    audit = f"［经 {by}］" if by else ""
    inv = f"{d} 起由 {new_id} 取代（原因：{reason}）{audit}。本条原地保留归档，不再推荐复用。"
    old.fields["已失效"] = inv
    if "Related" not in old.fields:
        old.fields["Related"] = f"{new_id}（取代者，{d} 登记）"
    # 只替换旧条目块，其余原样（不改写历史）
    new_block = store.render("knowledge", old)
    text = _replace_entry_text(text, old_id, new_block)
    store.atomic_write(old_file, text)
    new_file = Path(root) / "problem-solutions"
    new_file.mkdir(parents=True, exist_ok=True)
    nid = next_id(root)
    body = re.sub(r"^## \[K-[^\]]+\]", f"## [{nid}]", new_entry_text, count=1, flags=re.M)
    out = Path(root) / "problem-solutions" / f"{nid}.md"
    store.atomic_write(out, body)
    return {"old_file": str(old_file), "new_file": str(out), "new_id": nid}


def noop_bump(learnings_path: Path, entry_id: str) -> int:
    """NOOP：Recurrence-Count 递增（learnings 条目）。返回新计数。"""
    text = Path(learnings_path).read_text(encoding="utf-8", errors="ignore")
    pat = re.compile(rf"(## \[{re.escape(entry_id)}\].*?Recurrence-Count\s*[：:]\s*)(\d+)",
                     re.M | re.S)
    m = pat.search(text)
    if not m:
        raise ConsolidateError(f"{entry_id} 无 Recurrence-Count")
    n = int(m.group(2)) + 1
    store.atomic_write(learnings_path, pat.sub(lambda mm: mm.group(1) + str(n), text, count=1))
    return n


def edit_entry(root: Path, entry_id: str, op: str, content: str = "",
               new_text: str = "", expected_count: int = 1) -> str:
    """条目级结构化编辑（P1，借鉴 Basic Memory 七命令集——防"整文件重写丢内容"）。

    op ∈ append（块尾加行，content=行）/ prepend（标题行后插入，content=行）/
    find_replace（块内替换：content=旧串、new_text=新串，须恰好命中 expected_count 次，
    次数不符即拒绝——杜绝误伤）/ set_metadata（content 为 JSON {"键": "值"}，
    替换或追加 **键**：值 行）。其余文件内容一个字符不动，store.atomic_write 落盘。
    返回编辑后的条目块文本。
    """
    if op not in ("append", "prepend", "find_replace", "set_metadata"):
        raise ConsolidateError(f"op 仅支持 append/prepend/find_replace/set_metadata，收到: {op}")
    f = _file_containing(root, entry_id)
    if not f:
        raise ConsolidateError(f"条目 {entry_id} 未找到")
    text = f.read_text(encoding="utf-8", errors="ignore")
    pat = re.compile(rf"(^## \[{re.escape(entry_id)}\].*?)(?=^## |\Z)", re.M | re.S)
    m = pat.search(text)
    if not m:
        raise ConsolidateError(f"条目 {entry_id} 块定位失败")
    block = m.group(1)

    if op == "find_replace":
        n = block.count(content)
        if not content or n != expected_count:
            raise ConsolidateError(
                f"find_replace 命中 {n} 次 ≠ expected_count {expected_count}"
                "——拒绝模糊替换（Basic Memory expected_replacements 语义）")
        block = block.replace(content, new_text, 1)
    elif op == "set_metadata":
        try:
            kv = json.loads(content)
        except ValueError as e:
            raise ConsolidateError(f"set_metadata 的 content 不是合法 JSON: {e}")
        if not isinstance(kv, dict) or not kv:
            raise ConsolidateError("set_metadata 的 JSON 须为非空对象")
        for k, v in kv.items():
            row = re.compile(rf"\*\*{re.escape(k)}\*\*[：:][^\n]*$", re.M)
            line = f"**{k}**：{v}"
            if row.search(block):
                block = row.sub(line, block, count=1)
            else:
                block = block.rstrip("\n") + "\n" + line + "\n"
    elif op == "append":
        block = block.rstrip("\n") + "\n" + content.rstrip("\n") + "\n"
    elif op == "prepend":
        lines = block.splitlines(keepends=True)
        insert_at = 0
        while insert_at < len(lines) and lines[insert_at].startswith("## "):
            insert_at += 1
        block = "".join(lines[:insert_at]) + content.rstrip("\n") + "\n\n" + "".join(lines[insert_at:])

    new_full = pat.sub(lambda _: block, text, count=1)
    store.atomic_write(f, new_full)
    return block


def selftest():
    import tempfile
    ok = True
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "knowledge"
        (root / "problem-solutions").mkdir(parents=True)
        f = root / "problem-solutions" / "old.md"
        f.write_text(
            "# PS\n\n## [K-20261024-001] 旧方案\n\n"
            "**置信度**：[V]　　**生效**：2026-10-01　　**记录**：2026-10-01　　"
            "**最后验证**：2026-10-01　　**适用版本**：main\n"
            "**结论**：自建分发层放行 OPTIONS。\n**Related**：无\n", encoding="utf-8")
        new_text = (
            "## [K-20261024-999] 新方案\n\n"
            "**置信度**：[V]　　**生效**：2026-10-24　　**记录**：2026-10-24　　"
            "**最后验证**：2026-10-24　　**适用版本**：main\n"
            "**结论**：框架中间件统一处理。\n"
            "**Related**：K-20261024-001（前代已失效留档）\n")
        r = supersede(root, "K-20261024-001", new_text, "方案演进", today="2026-10-24", by="selftest")
        old_t = f.read_text(encoding="utf-8")
        new_t = Path(r["new_file"]).read_text(encoding="utf-8")
        ok &= "已失效" in old_t and "K-" in old_t and "原因" in old_t
        ok &= "自建分发层放行 OPTIONS" in old_t          # 原结论保留（留痕）
        ok &= "K-20261024-001" in new_t                 # 新条目 Related 回指
        ok &= re.match(r"K-\d{8}-\d{3}", r["new_id"]) is not None  # 编号规则（当天计数）
        # NOOP 递增
        lp = Path(td) / "LEARNINGS.md"
        lp.write_text("## [LRN-20261024-001] t\n\n**Logged**: 2026-10-24\n"
                      "**Priority**: low\n**Status**: pending\n**Summary**: 部署脚本写入 /usr/local/bin\n"
                      "**Metadata**\n- Recurrence-Count: 2\n", encoding="utf-8")
        ok &= noop_bump(lp, "LRN-20261024-001") == 3
        # P1 批：find_exact 去重 + edit_entry 结构化编辑
        ok &= find_exact(lp.parent, "部署脚本写入 /usr/local/bin") == ["LRN-20261024-001"]
        ok &= find_exact(root, "完全不同的内容摘要") == []
        ok &= "Tags**：mcp harden" in edit_entry(root, r["new_id"], "set_metadata",
                                                 '{"Tags": "mcp harden"}')
        ok &= "**验证**：P1 批自测" in edit_entry(root, r["new_id"], "append",
                                                  "**验证**：P1 批自测")
        ok &= "Tags**：mcp harden" in (root / "problem-solutions" / f"{r['new_id']}.md"
                                       ).read_text(encoding="utf-8")
        try:
            edit_entry(root, r["new_id"], "find_replace", "不存在的串", "x")
            ok = False                                    # 零命中必须拒绝
        except ConsolidateError:
            pass
        ok &= "［经 selftest］" in f.read_text(encoding="utf-8")   # changed_by 审计留痕
    print("consolidate selftest:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    import sys
    sys.exit(selftest())
