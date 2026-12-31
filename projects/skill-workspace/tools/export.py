#!/usr/bin/env python3
"""跨平台导出工具（tools/export.sh 的等价 Python 实现，默认 dry-run）。

统一委托 scripts/deploy_skill.py 执行门禁、干净暂存、包外备份、原子替换与哈希核验，
不再维护单独的 Bash cp/sed 拷贝逻辑。

用法：
  python tools/export.py                                  # 预览到默认两个旧目标的差异（不写盘）
  python tools/export.py --legacy-defaults --apply        # 覆盖导出到两个旧默认目标（自动备份）
  python tools/export.py --target-dir <skills父目录> --apply
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ROOT = TOOLS_DIR.parent


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    passthrough: list[str] = []
    has_target = False
    legacy_defaults = False
    apply = False
    dry_run = False

    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--target-dir", "--host", "--scope"):
            has_target = True
            if i + 1 >= len(args):
                print(f"[ERROR] {a} 需要参数", file=sys.stderr)
                return 2
            passthrough.extend([a, args[i + 1]])
            i += 2
            continue
        if a in ("--apply", "-Apply"):
            apply = True
        elif a in ("--dry-run", "--dry_run"):
            dry_run = True
        elif a == "--legacy-defaults":
            legacy_defaults = True
        else:
            passthrough.append(a)
        i += 1

    if not has_target:
        if legacy_defaults or not apply:
            # 默认 dry-run 预览旧行为关注的两个位置；--apply 不带目标时必须显式 --legacy-defaults
            passthrough.extend(["--target-dir", str(ROOT.parent.parent / ".agents" / "skills")])
            passthrough.extend(["--target-dir", str(Path.home() / ".agents" / "skills")])
        else:
            print("[ERROR] --apply 必须显式给 --target-dir（或显式确认使用旧默认位 --legacy-defaults --apply）", file=sys.stderr)
            return 2

    if apply and not dry_run:
        passthrough.append("--apply")
    # deploy_skill.py 默认就是 dry-run，无需额外参数

    cmd = [sys.executable, "-B", str(ROOT / "scripts" / "deploy_skill.py")] + passthrough
    proc = subprocess.run(cmd)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
