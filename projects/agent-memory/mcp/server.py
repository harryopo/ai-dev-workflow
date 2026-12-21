#!/usr/bin/env python3
"""agent-memory MCP server — core 九模块的插件化外壳（M-PLUGIN，方案见 docs/方案书-MCP插件化.md）。

8 个正交工具覆盖记忆生命周期（每个 = 参数解析 + core 转发 + 错误透传，无业务逻辑）：
  memory_intro      开场接手（核心块+§0 快照+体检）
  memory_search     跨记忆位排序检索（换词三连内置）
  memory_capture    写入 learnings/knowledge（fail-closed）
  memory_supersede  旧条目失效留痕+新条目建档（从不删除）
  memory_edit       条目级结构化编辑（append/prepend/find_replace/set_metadata）
  memory_snapshot   读/刷新 §0 七槽位快照
  memory_doctor     记忆库六项体检
  memory_scene      Tags 场景包聚合/清单

运行（stdio，宿主标准接法）:
  python mcp/server.py
  # Claude Code: claude mcp add agent-memory -- python <项目根>/mcp/server.py
  # ZCode/其他:  {"command": "python", "args": ["<项目根>/mcp/server.py"]}

默认工作区: 环境变量 AGENT_MEMORY_WORKSPACE > server.py 所在项目根；工具的 workspace 参数可覆盖。
依赖（opt-in 层）: mcp>=2.0（core 仍纯标准库，本项目铁律）。
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import (  # noqa: E402
    addressing,
    consolidate,
    doctor,
    memory_block,
    retrieval,
    scene,
    snapshot,
    store,
)

from mcp.server import MCPServer  # noqa: E402

DEFAULT_WS = os.environ.get("AGENT_MEMORY_WORKSPACE") or str(ROOT)
mcp = MCPServer("agent-memory", version="0.1.0")


def _ws(workspace: str | None) -> Path:
    return Path(workspace).resolve() if workspace else Path(DEFAULT_WS).resolve()


def _err(e: Exception) -> str:
    """core 异常 → 结构化错误文本（fail-closed 语义透传，agent 可读可自纠）。"""
    if isinstance(e, store.ValidationError):
        return f"[X] 写入被拒（fail-closed）[{e.fmt}]: " + "; ".join(e.errors) + \
               "——按错误补全字段后重试，不许降字段绕过"
    if isinstance(e, (snapshot.SnapshotError, consolidate.ConsolidateError)):
        return f"[X] {e}"
    return f"[X] {type(e).__name__}: {e}"


def _memory_roots(ws: Path) -> list[Path]:
    """检索/场景的候选记忆面：宿主记忆位 + 项目 .learnings + 工作区 memory/ 兜底。"""
    roots = []
    try:
        lo = addressing.locate(str(ws))
        if lo.project_root:
            roots.append(Path(lo.project_root))
    except Exception:
        pass
    for cand in (ws / ".learnings", ws / "memory", ws / ".ai" / "knowledge"):
        if cand.exists():
            roots.append(cand)
    return roots or [ws]


# ── 1 开场接手 ───────────────────────────────────────────

@mcp.tool(annotations={"readOnlyHint": True})
def memory_intro(workspace: str = "") -> str:
    """接手第一步：返回开场简报——核心块（用户轴）+ §0 快照（项目轴）+ 记忆位体检。
    协议（借鉴 Claude Code MEMORY PROTOCOL）：ASSUME INTERRUPTION——上下文随时可能清零，
    接手先调本工具、收尾必调 memory_snapshot；未落盘即丢失。"""
    try:
        ws = _ws(workspace)
        lo = addressing.locate(str(ws))
        parts = ["── 核心记忆（用户轴）──"]
        block = memory_block.build_core_block(lo.project_root) if lo.project_root else ""
        parts.append(block or "（宿主记忆位空）")
        parts.append("\n── §0 快照（项目轴）──")
        readme = ws / "README.md"
        state = snapshot.read_file(readme) if readme.exists() else {}
        if state:
            parts += [f"- **{k}**：{v}" for k, v in state.items()]
        else:
            parts.append("（README 无 §0 快照）")
        parts.append("\n── 记忆位体检 ──")
        findings = doctor.check_all(Path(lo.project_root)) if lo.project_root else []
        parts.append("\n".join(f"[{f.severity}] {f.check}: {f.target} — {f.message}"
                               for f in findings) if findings else "健康（六项零 findings）")
        parts.append("\n详细上下文：读项目根 DEVELOPMENT.md（如存在）")
        return "\n".join(parts)
    except Exception as e:
        return _err(e)


# ── 2 检索 ───────────────────────────────────────────────

@mcp.tool(annotations={"readOnlyHint": True})
def memory_search(query: str, workspace: str = "") -> str:
    """跨记忆位排序检索（BM25 + 换词三连内置）。返回 top5 文件与命中行。
    渐进披露（借鉴 claude-mem 的 token 账）：先本工具拿 ID+命中行 → 需要脉络再 memory_scene /
    memory_intro → 确需全文才裸读——勿跳过检索直接翻文件。"""
    try:
        ws = _ws(workspace)
        variants = retrieval.expand(query)
        hits = retrieval.search(variants, _memory_roots(ws), top=5)
        if not hits:
            d = retrieval.diagnose([query], _memory_roots(ws))
            lines = ["（无命中——空结果诊断，借鉴 Cognee get_recall_state）"]
            lines += [f"  库 {Path(r).name}: {c} 文件" for r, c in d["roots"].items()]
            zero = sum(1 for c in d["term_hits"].values() if c == 0)
            lines.append(f"  零命中词 {zero}/{len(d['term_hits'])}；建议：{d['suggestions'][0]}")
            return chr(10).join(lines)
        lines = [f"检索 '{query}'（扩展为 {len(variants)} 个变体）top{len(hits)}:"]
        for h in hits:
            lines.append(f"  {h['score']:6.1f}  {h['file']}")
            lines += [f"      L{n}: {t}" for n, t in h["hits"][:2]]
        return "\n".join(lines)
    except Exception as e:
        return _err(e)


# ── 3 写入 ───────────────────────────────────────────────

@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False})
def memory_capture(title: str, summary: str, kind: str = "learnings",
                   workspace: str = "", confidence: str = "[V]",
                   related: str = "无", version: str = "current") -> str:
    """写入记忆条目（fail-closed）。kind=learnings 暂存教训（summary 应原子化：独立成立可单独检索）；kind=knowledge 长期知识（confidence=[V]已验证/[F]已固化，related 是相关条目 ID）。"""
    try:
        ws = _ws(workspace)
        today = date.today().isoformat()
        if kind == "learnings":
            root = ws / ".learnings"
            root.mkdir(parents=True, exist_ok=True)
            path = root / "LEARNINGS.md"
            dup = consolidate.find_exact(root, summary) if path.exists() else []
            if dup:   # P1 去重：等价不写，NOOP 递增（Mem0 同义复述细则的执行面）
                bumped = consolidate.noop_bump(path, dup[0])
                return (f"[SKIPPED-NOOP] 已存在完全相同条目 {dup[0]}（Recurrence 递增至 {bumped}）"
                        "——按防误判清单 3：同义复述不更新；若语义确有演进请走 memory_supersede")
            eid = consolidate.next_id(root, kind="LRN") if path.exists() else \
                f"LRN-{today.replace('-', '')}-001"
            entry = store.Entry("learnings", eid, title,
                                fields={"Logged": today, "Priority": "high",
                                        "Status": "pending", "Summary": summary},
                                meta={"Source": "mcp", "Recurrence-Count": "1"})
            text = store.write_strict("learnings", entry)
            header = "# Learnings\n" if not path.exists() else ""
            with path.open("a", encoding="utf-8", newline="\n") as f:
                if header:
                    f.write(header)
                f.write(text + "\n---\n\n")
            return f"[OK] {eid} → {path}（暂存层；通用结论经 promote 升档）"
        if kind == "knowledge":
            root = ws / ".ai" / "knowledge"
            root.mkdir(parents=True, exist_ok=True)
            eid = consolidate.next_id(root, kind="K")
            entry = store.Entry(
                "knowledge", eid, title,
                fields={"置信度": confidence, "生效": today, "记录": today,
                        "最后验证": today, "适用版本": version,
                        "结论": summary, "Related": related})
            text = store.write_strict("knowledge", entry)
            out = root / f"{eid}.md"
            out.write_text(text, encoding="utf-8", newline="\n")
            return f"[OK] {eid} → {out}（长期库；记得在索引登记）"
        return f"[X] kind 仅支持 learnings/knowledge，收到: {kind}"
    except Exception as e:
        return _err(e)


# ── 4 演化（从不删除）─────────────────────────────────────

@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False})
def memory_supersede(old_id: str, new_title: str, new_summary: str,
                     reason: str, workspace: str = "", by: str = "mcp") -> str:
    """SUPERSEDE：旧 K 条目标失效（日期+取代者+原因三要素，原地保留），新条目另存并 Related 回指。
    用于结论演进，从不删除。by=来源审计（哪个客户端/工具执行的）。判定前读防误判清单
    （core/consolidate.py docstring）：数字差异≠重复、同义复述→NOOP、明确为假才取代。"""
    try:
        ws = _ws(workspace)
        root = ws / ".ai" / "knowledge"
        if not root.exists():
            return f"[X] knowledge 库不存在: {root}"
        today = date.today().isoformat()
        nid0 = consolidate.next_id(root, kind="K")
        new_text = (
            f"## [{nid0}] {new_title}\n\n"
            f"**置信度**：[V]　　**生效**：{today}　　**记录**：{today}　　"
            f"**最后验证**：{today}　　**适用版本**：current\n"
            f"**结论**：{new_summary}\n"
            f"**Related**：{old_id}（前代已失效留档）\n")
        r = consolidate.supersede(root, old_id, new_text, reason, today=today, by=by)
        return (f"[OK] SUPERSEDE 完成\n  旧条目（原地归档）: {r['old_file']}\n"
                f"  新条目: {r['new_file']}\n  新 ID: {r['new_id']}")
    except Exception as e:
        return _err(e)


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False})
def memory_edit(entry_id: str, op: str, content: str = "",
                new_text: str = "", expected_count: int = 1, workspace: str = "") -> str:
    """条目级结构化编辑（防"整文件重写丢内容"，借鉴 Basic Memory）：op=append（块尾加行）/
    prepend（标题后插入）/ find_replace（content=旧串、new_text=新串，须恰好命中
    expected_count 次，次数不符拒绝）/ set_metadata（content 为 JSON {"键":"值"}）。
    其余内容一个字符不动。"""
    try:
        ws = _ws(workspace)
        block, last_err = None, None
        for root in _memory_roots(ws):   # 跨记忆面找条目（knowledge/.learnings/兜底）
            try:
                block = consolidate.edit_entry(root, entry_id, op, content, new_text, expected_count)
                break
            except consolidate.ConsolidateError as e:
                last_err = e
        if block is None:
            return _err(last_err or consolidate.ConsolidateError(f"条目 {entry_id} 在记忆面未找到"))
        return f"[OK] {entry_id} 已 {op}（条目级编辑，其余内容未动）\n--- 编辑后块 ---\n{block[:500]}"
    except Exception as e:
        return _err(e)


# ── 5 交接快照 ───────────────────────────────────────────

@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False})
def memory_snapshot(state: str = "", workspace: str = "") -> str:
    """读（state 省略）或刷新 README 的 §0 七槽位快照。刷新时 state 为 JSON：
    {"目标":…,"需求与约束":…,"关键决策":…,"状态":…,"下一步动作":…,"相关文件":…,"关键上下文":…}——七槽位缺一拒绝（fail-closed）。
    协议：会话收尾必调（先刷快照再追加编年）；用户说"更新记忆/收尾"时触发，触发后顺带跑 memory_doctor 全检。"""
    try:
        ws = _ws(workspace)
        readme = ws / "README.md"
        if not state:
            st = snapshot.read_file(readme) if readme.exists() else {}
            if not st:
                return "（README 无 §0 快照——首次请按七槽位建：目标/需求与约束/关键决策/状态/下一步动作/相关文件/关键上下文）"
            return "\n".join(f"- **{k}**：{v}" for k, v in st.items())
        missing_hint = "七槽位: 目标/需求与约束/关键决策/状态/下一步动作/相关文件/关键上下文"
        st = json.loads(state)
        r = snapshot.refresh_file(readme, st, strict=True)
        return (f"[OK] §0 已刷新（编年保留；缺失槽位: {r['missing'] or '无'}）" if r["missing"]
                else "[OK] §0 已刷新（编年保留，旧快照零残留）") + f"\n（{missing_hint}）"
    except json.JSONDecodeError as e:
        return f"[X] state 不是合法 JSON: {e}"
    except Exception as e:
        return _err(e)


# ── 6 体检 ───────────────────────────────────────────────

@mcp.tool(annotations={"readOnlyHint": True})
def memory_doctor(workspace: str = "") -> str:
    """记忆库体检：断链/重复/非法码/超龄/锚点/字段缺失六项机械检查。findings 只报告不改文件。"""
    try:
        ws = _ws(workspace)
        lo = addressing.locate(str(ws))
        targets = ([Path(lo.project_root)] if lo.project_root else []) + [ws / ".learnings"]
        findings = []
        for t in targets:
            if t.exists():
                findings += doctor.check_all(t)
        if not findings:
            return "健康（六项零 findings）"
        return "\n".join(f"[{f.severity}] {f.check}: {f.target} — {f.message}（{f.action}）"
                         for f in findings)
    except Exception as e:
        return _err(e)


# ── 7 场景包 ─────────────────────────────────────────────

@mcp.tool(annotations={"readOnlyHint": True})
def memory_scene(tag: str = "", workspace: str = "") -> str:
    """Tags 场景包：tag 给出=该 Tag 的条目聚合视图（含已失效留痕）；省略=全部场景清单 [(tag, count)]。"""
    try:
        ws = _ws(workspace)
        roots = [r for r in _memory_roots(ws)]
        if tag:
            out = []
            for r in roots:
                out += scene.scene(r, tag)
            if not out:
                return f"（Tag '{tag}' 无命中——跑 tag 省略版看现有场景词表）"
            return "\n".join(f"{e.id} {e.title}"
                             + ("　[已失效]" if "已失效" in e.fields else "")
                             for e in out[:20])
        merged: dict[str, int] = {}
        for r in roots:
            for t, c in scene.scene_list(r):
                merged[t] = merged.get(t, 0) + c
        lst = sorted(merged.items(), key=lambda kv: (-kv[1], kv[0]))[:20]
        return "场景清单: " + ("、".join(f"{t}({c})" for t, c in lst) or "（空——记忆条目尚无 Tags）")
    except Exception as e:
        return _err(e)


if __name__ == "__main__":
    mcp.run()
