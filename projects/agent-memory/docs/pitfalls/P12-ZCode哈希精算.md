# P12 · ZCode 记忆目录哈希要精算，不许手算

| 严重度 | 类别 | 首次事故 | 复发 |
|---|---|---|---|
| 中 | 寻址定位 | 2026-10-31（M1 实现时验证） | 防复发（代码已固化） |

## 现象

找 ZCode 的项目记忆位 `~/.zcode/cli/memories/projects/<名>-<hash16>/memory/` 时，用肉眼匹配"名字长得像的目录"或手工推算哈希——找错目录、找到别的项目的记忆位、或者干脆找不到。

## 根因

ZCode 目录名的 hash 段是 `sha256(小写工作区根路径)[:16]` 的十六进制前缀，目录名 = `sanitize(basename)[:48]-{hash}`。哈希对路径的**每个字符**（大小写、分隔符）敏感，手算/目测必然失败；工作区有几十个形似目录（`project-xxx`、`skill-xxx`），目测匹配极易张冠李戴。

## 解法

**用 core/addressing.py 精算，勿手算**：

```python
from core.addressing import locate
layout = locate(workspace=r"<工作区>\projects\agent-memory")
# layout.project_root 即精算出的记忆位
```

等价公式（复核用）：

```python
import hashlib, re, pathlib
ws = pathlib.Path(r"<工作区>\projects\agent-memory")
h = hashlib.sha256(str(ws).lower().encode()).hexdigest()[:16]
name = re.sub(r"[^0-9A-Za-z-]", "-", ws.name)[:48]
print(f"{name}-{h}")
```

M1 期间以 8/8 真实样本验证通过（含本项目的 `agent-memory-9891fe741021b8cf`），真实环境寻址冒烟已跑通。

## 适用边界

- **适用**：ZCode 宿主一切记忆位定位（`~/.zcode/cli/memories/projects/<名>-<hash16>/memory/`）。
- **不适用**：其他宿主（Qoder 见 P11；Claude Code / 项目根 `memory/` 兜底走 addressing 的其他层）；"小写"是指路径字符串整体小写后再哈希——Windows 大小写不敏感但哈希敏感，别搞混。

## 事故档案

- **2026-10-31**（commit `aac85fe`，M1 完成）：addressing.py 实现哈希精算并以 8/8 真实样本验证；DEVELOPMENT.md §7 记为坑 12（"勿手算"）。
- **2026-11-06**（M2 开发期）：本会话定位 agent-memory 记忆位时直接命中 `agent-memory-9891fe741021b8cf`，纪律有效。
