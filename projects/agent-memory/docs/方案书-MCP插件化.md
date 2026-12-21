# 方案书 · MCP 插件化（记忆系统作为插件并入 agent）

> 版本 v1.0（2026-11-12） · 决策依据：用户 2026-11-12 明确核心目的——"搭建一个 agent 的记忆系统，**可以作为插件并入其中**" · 触发条件核对（ROADMAP 次线）：主线 M1–M3 全完成 ✅ + 用户插件化诉求确认 ✅ + MCP 生态主流确认（2026-11-12 复核：13 个记忆 MCP server 在活跃比较，MCP 是宿主接入事实标准）✅
> 一句话：`mcp/` 目录 = 插件化外壳——把 core 九模块包成 7 个 MCP 工具，任何宿主 CLI / 自研 agent 经 stdio 接入即获得完整记忆生命周期。**core 不动一行**。

---

## 一、定位与红线

1. **mcp/ 是 opt-in 层**：官方 mcp SDK 是第三方依赖（方案书铁律 2："任何第三方依赖进 opt-in 层"）——依赖只出现在 `mcp/`，core/ 纯标准库不变；
2. **core 是唯一权威读写器**：MCP server 只是"core 的远程调用层"——每个工具一行式转发到 core 函数，不含业务逻辑；
3. **Markdown 唯一权威不变**：接入 MCP 不改变任何文件格式与存储位置（寻址仍走 A04）；
4. **失败不静默**：core 的 ValidationError/SnapshotError 原样透传给 agent（fail-closed 语义经 MCP 完整保留）。

## 二、生态调研结论（2026-11-12，联网核实）

| 项 | 结论 |
|---|---|
| MCP 协议地位 | 宿主接入事实标准；记忆类 server 13 个在活跃比较（mnemoverse 分类：知识图谱/向量/Markdown/SQL 四类） |
| 官方 SDK | `pip install mcp` v2.0.0（2026-10 发布，协议 2026-07-28 修订），**Python 3.11+**，内置 FastMCP API（decorator 式工具定义） |
| 本机兼容 | Python 3.13.5（Miniconda3）✓ |
| 最近对标 | **Basic Memory**（Markdown 路线）：本地 Markdown + observations/relations 语义图 + FastEmbed 向量检索 + 双向同步；工具面 bm_search/read_note/write_note |
| 官方 memory server | knowledge-graph JSON 本地存储（entity/relation），非 Markdown |

### 为什么不是 Basic Memory / 官方 memory server（差异化声明）

| 维度 | Basic Memory / 官方 | agent-memory MCP |
|---|---|---|
| 场景 | 通用知识管理（自由笔记+语义图） | **编码 agent 垂直**：learnings/knowledge/handoff/hostlib 四格式契约 |
| 格式纪律 | 自由 Markdown + 图关系 | **fail-closed schema 校验**（置信度五码、失效三要素、§0 七槽位） |
| 记忆演化 | 自由写、无版本语义 | **四操作巩固**（SUPERSEDE 降级留痕、NOOP 复发计数）——从不删除 |
| 接入起点 | 自建一个新存储位（~/basic-memory） | **宿主无关寻址**（8 类宿主实测、ZCode/Qoder 哈希精算）——先找到宿主已有记忆再工作，**内置提取共存**（P04 分工纪律） |
| 交接模型 | 无 | §0 快照 + 编年双层（A03） |
| 依赖 | 向量索引/FastEmbed | core 纯标准库，检索召回已实测 90.2%（M4a） |

## 三、工具集设计（7 个正交工具，覆盖记忆生命周期）

| # | 工具 | 转发到 core | 生命周期动作 |
|---|---|---|---|
| 1 | `memory_intro(workspace?)` | addressing.locate + memory_block.build_core_block + snapshot.read_file + doctor.check_all | **开场接手**：核心块+§0 快照+体检一段式返回（session_intro 的 MCP 化） |
| 2 | `memory_search(query, workspace?)` | retrieval.expand + retrieval.search（换词三连内置） | 检索：跨记忆位排序检索（多查询×多库合并） |
| 3 | `memory_capture(title, summary, kind, workspace?)` | consolidate.next_id + store.write_strict | 写入：kind=learnings（暂存）/knowledge（长期，全字段）——fail-closed |
| 4 | `memory_supersede(old_id, new_entry_text, reason, workspace?)` | consolidate.supersede | 演化：旧条目失效留痕+新条目建档（从不删除） |
| 5 | `memory_snapshot(state?, workspace?)` | snapshot.refresh_file / read_file | 交接：state 提供则刷新 §0（fail-closed 七槽位），省略则读当前快照 |
| 6 | `memory_doctor(workspace?)` | doctor.check_all | 体检：六项机械检查 findings |
| 7 | `memory_scene(tag?, workspace?)` | scene.scene / scene_list | 场景包：tag 给出则聚合视图，省略则全场景清单 |

**workspace 参数缺省语义**：省略时用 server 启动时注册的默认工作区（接入配置里指定），显式传入则覆盖（跨项目查询场景）。

**不进工具面的**：atomize（is_atomic 是 capture 的措辞自检——写进 capture 工具的描述文本引导 agent 自检，不做独立工具）；T4 decay（数据未熟）。

## 四、架构与依赖

```
mcp/
├── server.py        # FastMCP server：7 工具定义，每个 = 参数解析 + core 转发 + 错误透传
├── requirements.txt # mcp>=2.0（唯一第三方依赖）
└── README.md        # 接入指南（ZCode/Claude Code/自研 agent 三种形态）
```

- 传输：**stdio**（宿主 CLI 标准接法，零网络面）；
- core 导入：`sys.path` 指向项目根（server.py 单文件即可跑，不要求安装 agent-memory 包）；
- 错误透传：ValidationError / SnapshotError / ConsolidateError → 工具返回 `[X]` 前缀的结构化错误文本（含 fmt 与 errors 列表）——agent 可读可自纠。

## 五、接入方式

1. **Claude Code**：`claude mcp add agent-memory -- python <项目根>/mcp/server.py`
2. **ZCode / 其他 MCP 宿主**：stdio server 通用配置——`{"command": "python", "args": ["<项目根>/mcp/server.py"]}`（各宿主配置文件位置按其文档）
3. **自研 agent（不走 MCP）**：直接 `from core import ...`（九模块原生 Python API），或抄 server.py 的工具转发逻辑注册进自有工具集

## 六、实施与验证

1. `pip install mcp`（v2.0，Python 3.13 实测）→ 2. server.py 七工具实现 → 3. 冒烟：SDK client 内进程连 server 逐工具调用（临时目录沙箱）→ 4. 真实冒烟：对本项目真实记忆位跑 memory_intro/memory_search/memory_doctor → 5. 接入文档 → 6. 提交（M4a 之后的新里程碑 **M-PLUGIN**）。

## 七、风险与克制

- **不过度工具化**：7 个封顶——每个必须对应生命周期动作，"查询类参数堆积"一律拒绝；
- **不改 core**：发现 core 缺能力时先记 ROADMAP 再议，server 里不写业务补丁；
- **协议版本风险**：MCP 协议还在演进（2026-07-28 修订）——锁 `mcp>=2.0` 上限小版本，升级前跑冒烟；
- **单人隐私**：stdio 本地传输、无遥测——与铁律 3 一致；hostlib 敏感词校验经工具面同样生效。
