# agent-memory MCP server — 接入指南

> 记忆系统作为插件并入 agent（M-PLUGIN）。8 个工具 = core 九模块的远程调用层；**Markdown 唯一权威、fail-closed 语义完整透传、从不删除**。方案与差异化对标见 `docs/方案书-MCP插件化.md`。

## 一、接入（三种形态）

**1. Claude Code**

```bash
claude mcp add agent-memory -- python "<工作区>\projects\agent-memory\mcp\server.py"
```

**2. ZCode / 其他 MCP 宿主（stdio 通用配置）**

```json
{"mcpServers": {"agent-memory": {"command": "python", "args": ["<工作区>/projects/agent-memory/mcp/server.py"]}}}
```

**3. 自研 agent（不走 MCP 协议）**

```python
sys.path.insert(0, r"<项目根>")           # 或 pip install -e 后直接 import
from core import retrieval, snapshot, doctor   # 九模块原生 API
# 或抄 mcp/server.py 的工具转发逻辑注册进自有工具集
```

**默认工作区**：环境变量 `AGENT_MEMORY_WORKSPACE` → server.py 所在项目根。工具的 `workspace` 参数可覆盖（跨项目查询）。

## 二、8 个工具

| 工具 | 动作 | 关键参数 |
|---|---|---|
| `memory_intro` | 开场接手：核心块+§0 快照+体检 | `workspace?` |
| `memory_search` | 跨记忆位排序检索（换词三连内置；空结果带诊断） | `query`, `workspace?` |
| `memory_capture` | 写入（fail-closed；**同义复述自动 NOOP 递增**——去重内置） | `title`, `summary`, `kind=learnings/knowledge`, `confidence?`, `related?` |
| `memory_supersede` | 结论演进：旧条目留痕+新条目回指，**从不删除**（by 来源审计） | `old_id`, `new_title`, `new_summary`, `reason`, `by?` |
| `memory_edit` | 条目级结构化编辑（防整文件重写丢内容）：append/prepend/find_replace（精确计数）/set_metadata | `entry_id`, `op`, `content`, `new_text?`, `expected_count?` |
| `memory_snapshot` | 读/刷新 §0 七槽位（缺槽位拒绝写入） | `state?`（JSON，省略=读） |
| `memory_doctor` | 七项体检（含尺寸检查；只报告不改文件） | `workspace?` |
| `memory_scene` | Tags 场景包聚合/清单 | `tag?`（省略=清单） |

## 三、agent 使用纪律（工具描述里也写了）

1. **接手先 `memory_intro`**，检索用 `memory_search`——不要裸读文件猜记忆在哪；
2. **渐进披露**（claude-mem 式 token 账）：`memory_search` 拿 ID+命中行 → 需要脉络再 `memory_scene`/`memory_intro` → 确需全文才裸读；
3. **ASSUME INTERRUPTION 协议**：上下文随时可能清零——接手先 intro、**收尾必 `memory_snapshot`**（先刷快照再追加编年）；用户说"**更新记忆/收尾**"时触发 snapshot+doctor 全检；
4. **capture 写 summary 要原子化**（独立成立、可单独检索、可单独失效；相对时间锚定为绝对日期）；
5. **写入被拒（[X] fail-closed）或 [SKIPPED-NOOP]（同义复述去重）时按提示处理**，不许降字段绕过；
6. **改条目用 `memory_edit`**（结构化编辑），不许整文件重写；**结论演进用 `memory_supersede`**，永远不删除条目。

## 四、验证状态（2026-11-12；工具数已从 7 增至 8，冒烟未复跑）

- 7/7 工具进程内冒烟 PASS（真实记忆位：intro 三段完整 / 检索命中 4.0 分居首 / capture 正例建档+反例被拒 / supersede 留痕链 / snapshot 七槽位 / doctor 健康 / scene 如实报空）——**该轮不含 `memory_edit`，新增后未重跑冒烟**
- 冒烟痕迹已清理；core 9/9 PASS 不受影响（mcp/ 只 import 不修改）
- 依赖：`mcp>=2.0`（官方 SDK v2.0.0，Python 3.11+，本机 3.13.5 实测）——`pip install -r mcp/requirements.txt`
