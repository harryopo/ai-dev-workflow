#!/usr/bin/env python3
"""session_intro — agent-memory 自举接手入口（core 九模块驱动的开场简报）。

自举 dogfood 的落地点：接手"读记忆"不再是人肉纪律，而是跑一条命令：

    python scripts/session_intro.py            # 核心块 + §0 快照 + 记忆位体检
    python scripts/session_intro.py --query 关键词   # 追加跨记忆位检索

输出四段（薄层编排，全部逻辑在 core 九模块）：
  ① 核心块   build_core_block(真实记忆位)——用户轴：这个仓库怎么协作
  ② §0 快照  snapshot.read_file(README.md)——项目轴：项目现在什么状态
  ③ 体检     doctor.check_all(记忆位)——库健康度 findings（有才列）
  ④ 检索     retrieval.search 跨记忆位（--query 时）
  尾部给出接手指针（读 DEVELOPMENT.md 全量上下文）。

本脚本不写任何文件（只读编排）；退出码 0=健康/1=体检有 fix 级病灶。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import addressing, doctor, memory_block, retrieval, snapshot  # noqa: E402

WORKSPACE = Path(__file__).resolve().parent.parent
README = WORKSPACE / "README.md"


def main() -> int:
    ap = argparse.ArgumentParser(description="agent-memory 自举接手简报")
    ap.add_argument("--query", nargs="+", default=None, help="跨记忆位检索词")
    args = ap.parse_args()

    # ① 用户轴：核心块（宿主记忆位精选 description）
    lo = addressing.locate(str(WORKSPACE))
    print("── 核心记忆（来自宿主记忆位）──")
    block = memory_block.build_core_block(lo.project_root) if lo.project_root else ""
    print(block if block else "（记忆位空——尚无精选记忆）")

    # ② 项目轴：README §0 快照（七槽位）
    print("\n── 项目 §0 快照 ──")
    state = snapshot.read_file(README)
    if state:
        for k, v in state.items():
            print(f"- **{k}**：{v}")
    else:
        print("（README 无 §0 快照块）")

    # ③ 体检：记忆位六项机械检查
    findings = []
    if lo.project_root:
        findings = doctor.check_all(Path(lo.project_root))
    print("\n── 记忆位体检 ──")
    if findings:
        for f in findings:
            print(f"[{f.severity}] {f.check}: {f.target} — {f.message}")
    else:
        print("健康（六项检查零 findings）")

    # ④ 可选检索
    if args.query:
        roots = [Path(p) for p in (lo.project_root, WORKSPACE / ".learnings",
                                   WORKSPACE / "memory") if p and Path(p).exists()]
        hits = retrieval.search(args.query, roots, top=5)
        print("\n── 检索命中 ──")
        if hits:
            for h in hits:
                print(f"{h['score']:6.1f}  {h['file']}")
                for line_no, text in h["hits"][:2]:
                    print(f"        L{line_no}: {text}")
        else:
            print("（无命中——换词三连再试）")

    # 接手指针
    print("\n── 接手指针 ──")
    print("全量上下文：读 DEVELOPMENT.md（§2 架构 / §3 状态 / §8 下一步）")
    print("坑手册：docs/pitfalls/README.md（git 操作前必读 P08/P09/P15/P16）")
    fix_n = sum(1 for f in findings if f.severity == "fix")
    return 1 if fix_n else 0


if __name__ == "__main__":
    sys.exit(main())
