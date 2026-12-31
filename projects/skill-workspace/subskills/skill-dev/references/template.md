# 目录与模板参考

所有模板中的 `{...}` 占位符都是给用户/Agent 替换的位置标记。替换完成后运行严格门禁检查，确认没有残留 `{` 占位路径导致的断链或空字段。

## 一、最小目录骨架

### 纯指令型 skill（最简单，优先从这个起步）

```text
my-skill/
└── SKILL.md
```

只要提示词步骤足够清晰、不需要确定性代码执行就能做好，不要硬塞脚本。

### 带参考文档与脚本的标准 skill

```text
my-skill/
├── SKILL.md
├── scripts/
│   └── process_input.py
├── references/
│   └── field-rules.md
└── evals/
    ├── evals.json
    ├── trigger_evals.json
    └── fixtures/
        └── sample_input.txt
```

注意 `evals/` 是开发期资产：官方打包脚本和本工作台的归档/部署工具默认排除包根 `evals/`。`files` 字段若引用 `evals/fixtures/...`，在开发目录中必须真实存在（门禁会检查）；归档发布时这些测试文件随 `evals/` 一起不带入运行包。

## 二、开放规范模板（跨宿主默认，6 字段白名单内）

````markdown
---
name: my-skill
description: 一句话说明具体能力，并写清触发场景关键词（中文与英文触发短语自然结合）。当用户提到具体场景A、场景B或需要完成动作C时使用。Use when doing specific action C or working with domain object A.
metadata:
  version: "1.0.0"
---

# 技能标题

## 输入与前置条件

- 接受：`{输入类型与格式}`。
- 若用户未提供 `{关键信息}`：先从当前上下文与已给文件查找；仍缺失再向用户提问确认，不自行编造。

## 执行步骤

1. **解析输入**：读取 `{输入来源}`，提取 `{关键字段}`。
2. **执行核心处理**：
   - 若 `{条件 A}`：运行脚本处理（见下方命令）。
   - 若 `{条件 B}`：阅读 `references/field-rules.md` 中对应小节手工处理。
3. **自检与修正**：对照下方验收标准检查输出；不合格项先修正再交付。

## 脚本调用

先确定本 SKILL.md 所在包根目录绝对路径（记为包根），运行：

```bash
python -B <包根绝对路径>/scripts/process_input.py --input <输入文件路径> --json
```

脚本退出码非 0 时读取 stderr 中的 `[ERROR]` 信息，按提示处理输入问题或向用户报告，不忽略错误继续伪造结果。

## 输出格式

按以下结构输出（用户指定了其他格式时以用户为准）：

- `{字段 1}`：`{说明}`
- `{字段 2}`：`{说明}`（无依据时留空，标注“未提供”）

## 验收标准

- `{客观可核验标准 1}`
- `{客观可核验标准 2}`
````

## 三、Claude Code 本地专用模板（`--profile claude-code` 档位）

仅在明确只给 Claude Code 本地使用、不跨宿主分发、不上传 Skills API 时使用。专有字段会被其他宿主或官方 6 字段校验拒绝：

```markdown
---
name: my-local-skill
description: 处理本地特定项目的任务说明与触发条件。Use when working on local project tasks.
argument-hint: "[文件路径或参数]"
disable-model-invocation: false
user-invocable: true
---

# 本地技能标题

接收参数：`$ARGUMENTS`（按宿主实际参数变量规则使用；查官方文档确认变量名后使用）。

## 步骤

1. 解析参数指向的文件。
2. 执行处理并输出结果。
```

注意：

- 除非任务确实是“一次性给定参数就能独立完成、不需要向用户追问”的批处理，否则**不要**加 `context: fork`。如果确实加 `context: fork` 且希望前台等待结果，需了解 `background` 默认 `true` 的行为并显式配置。
- 不要预授权 `allowed-tools: Bash` 之类的宽泛 Shell 权限；只列实际需要的具体只读工具或限定命令模式。

## 四、Python 脚本骨架模板（纯标准库、原子写、无 emoji）

将下面内容保存为 `scripts/<name>.py`（不要留模板里的占位字面文字到最终版）：

```python
#!/usr/bin/env python3
"""一句话说明脚本用途（纯标准库）。"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def _configure_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def atomic_write_text(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.tmp.{os.getpid()}")
    try:
        tmp.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))
        os.replace(tmp, p)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def run(input_path: Path) -> dict:
    text = input_path.read_text(encoding="utf-8")
    return {"lines": len(text.splitlines()), "chars": len(text)}


def main(argv: list[str] | None = None) -> int:
    _configure_utf8()
    ap = argparse.ArgumentParser(description="示例输入统计工具")
    ap.add_argument("--input", required=True, help="输入文本文件路径")
    ap.add_argument("--json", action="store_true", help="输出纯 JSON")
    args = ap.parse_args(argv)

    p = Path(args.input).expanduser().resolve()
    if not p.is_file():
        print(f"[ERROR] 输入文件不存在：{p}", file=sys.stderr)
        return 2
    try:
        result = run(p)
    except Exception as exc:
        print(f"[ERROR] 处理失败：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(f"[OK] 行数={result['lines']} 字符数={result['chars']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

## 五、`trigger_evals.json` 模板

```json
[
  { "query": "用户会说的正例 1（口语化、具体场景）", "should_trigger": true },
  { "query": "正例 2（换一种表达方式或英文混合）", "should_trigger": true },
  { "query": "近邻反例 1（对象相似但任务目标不同）", "should_trigger": false },
  { "query": "近邻反例 2（同领域但属于另一个工具范畴）", "should_trigger": false }
]
```

建议每个 skill 准备至少 16–24 条触发样本，正负例各半或接近各半，并且负例里至少 70% 是**有迷惑性的近邻反例**而不是完全无关的寒暄。
