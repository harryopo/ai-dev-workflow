# 调研索引（docs/research）

> agent-memory 的外部知识入口。三条纪律：① 引用带链接与要点，禁"据说"；② 每次新增调研**追加**并注明日期；③ 与本项目设计的关系必须写明（借鉴点/差异点/竞品）。
> 最后更新：2026-11-13（三路竞品深调研：12 系统全景/借鉴矩阵 18 条/claude-mem 高威胁评估）

## 一、论文与综述

| 条目 | 链接 | 要点 | 与本项目关系 |
|---|---|---|---|
| Memory for Autonomous LLM Agents: Mechanisms（综述, 2026-03） | arxiv.org/html/2603.07670v1 | 记忆的设计/实现/评测结构化综述 | **M5 论文 related work 的骨架**；对照我们的五层模型找定位 |
| A-Mem: Agentic Memory（NeurIPS 2025 poster, Wujiang Xu et al., 引用 1400+） | 见 arXiv | Zettelkasten 式：新记忆入库自动链接+旧记忆演化更新 | **Related 互链机制的出处**（已移植进 super-memory）；对比点：我们是文件语义+K 条目格式 |
| Mem0 论文/系统 | mem0.ai | 两阶段管道（抽取原子事实→ADD/UPDATE/DELETE/NOOP 决策） | **巩固四操作的出处**；差异：SUPERSEDE 降级留痕替代 DELETE、零向量库 |
| MemGPT / Letta（含 "Is a Filesystem All You Need?" 基准帖） | letta.com | OS 式分层记忆；MemFS=git 化 Markdown 文件系统 | **doctor 体检与 memory-git.md 的参照**；其基准帖是 M4 对比素材 |
| Zep / Graphiti | getzep/graphiti | bi-temporal 时序知识图谱，冲突标失效不删除 | **双时间戳（生效/记录）与失效留档的出处** |
| LongMemEval | github.com/xiaowu0162/LongMemEval | 长期记忆多会话检索基准：500 题（S/M 两档），~53 会话/题，测信息抽取/多会话推理/时序推理/知识更新；Mem0 实测 49.0%；**S 档已被 FAISS 方案打到 98.2%（饱和），M 档仍有区分度** | **M4a 基准主选**——接入路径已核实（2026-11-12）：官方 repo + 现成 harness `memory_and_context_eval_harness`（对 Mem0/Zep 等同表跑 LongMemEval/LoCoMo），复现成本低；诚实预期：词法检索（BM25-lite）数字不会惊艳于 embedding 系，这正是验收要求的"诚实差距分析"素材 |
| LongMemEval-V2（ICML 2026） | arxiv.org/html/2605.12493v1 · github.com/xiaowu0162/LongMemEval-V2 | 451 题；方向从"多会话聊天记忆"转向"**web agent 交互环境中的体验记忆**"（knowledgeable colleague）；五项记忆能力含静态状态回溯/动态状态追踪 | **方向不对口暂不接入**：我们 core 是编码 agent 的项目/用户记忆（Markdown 文件库），V2 测 web agent 交互环境——跟踪其五能力分类法（论文 related work 素材），不跑数字 |
| MemoryPapers.org | memorypapers.org | 400+ 篇 LLM/agent 记忆论文策展 | M5 写 related work 时的检索库 |
| Awesome Agentic Memory | GitHub | 框架/论文/基准/分类法地图 | 同上 |

**2026-10-03 内部调研报告**（mem0/Letta/Zep/LangMem/claude-mem/OpenMemory/cognee/A-Mem/HippoRAG/Cline memory bank/官方 memory tool 全景 + 纯文件路线可行性结论）：存在于 super-memory 开发会话记录与 `references/semantic-search.md`、README"机制借鉴表"——M3 写算法文档时回溯这些出处补全引用。

## 二、产品与系统（竞品/环境）

| 条目 | 要点 | 关系 |
|---|---|---|
| OpenCode compaction（官方文档 opencode.ai/v2/docs/compaction） | 压缩摘要模板：Objective/Important Details/Work State(Completed/Active/Blocked)/Next Move/Relevant Files；4096 token 上限；迭代压缩会失真 | **§0 快照七槽位的对标**；论文差异点：它是状态快照（会丢历史），我们快照+编年双存 |
| Claude Code auto-memory + CLAUDE.md（code.claude.com/docs/en/memory） | 宿主内置自动积累 | 内置提取共存模式的参照系之一 |
| ZCode 内置记忆提取 | 进程内后台管道：自动写库+富化元数据；设置面板唯一用户面（`settings-memory-switch`）；无用户钩子 | **共存纪律（编辑前重读+分工定稿）的实证对象**；论文独有素材（详见宿主记忆 `zcode-builtin-memory-extraction`） |
| claude-mem 插件 / Recall / claude-recall | hook 自动压缩+向量库 / 轻量本地记忆 | 竞品参照；差异：无损 vs 有损压缩 |
| Cline memory bank | 6 文件指令式记忆 | 同为纯文件路线，验证路线合法性 |
| 【深调研 2026-11-13】四服务化记忆系统机制实现（Mem0/Graphiti/Letta/LangMem） | [本目录报告](./深调研-四服务化记忆系统机制实现.md)（四仓库源码级取证） | Mem0：两阶段判定细则+UUID→整数防幻觉+MD5 去重+v1.1 additive-only 演进；Graphiti：bi-temporal 四时间戳+三层冲突裁决（日期预裁决+LLM 防误判清单）+失效不删；Letta：blocks 压力元数据+self-edit 三代工具+90% 压缩触发线+sleeptime 读写分离（**当前版 letta-code 已转 git Markdown 文件系统=路线互证**）；LangMem：三分类=prompt 哲学+用户 schema+profile 单实例 upsert+surprising/persistent 准则 | **P0 借鉴清单（8 项低成本零服务兼容）已给出**：防误判清单/MD5 去重/压力元数据/时间锚定/单实例画像等 → consolidate/store/atomize/memory_block/doctor |
| 【竞品对比 2026-11-13】12 系统全景 + 借鉴矩阵 + 威胁评估 | [本目录报告](./竞品对比-2026-11.md)（三路并行源码级调研汇总） | 12 系统全景表；**唯一高威胁=claude-mem**（116,760 stars/15+ 宿主/外包 SQLite 路线——间接挤压寻址卖点）；四独占主张盘点（SUPERSEDE 留痕最硬/七槽位 fail-closed/原生寻址/Markdown 零依赖）；Letta 转 git Markdown 与 Mem0 additive-only = 两大行业信号 | **借鉴矩阵 18 条分 P0/P1/P2**：P0 七项（写入安全协议组/IDF 统计化/防误判清单/doctor 尺寸检查/modified 时间戳/空结果诊断/annotations）打包为 **M-HARDEN 里程碑**；明确不借鉴：向量/图库/云/外包库（克制论据） |

## 三、宿主实测数据（本项目独有资产）

8 类宿主记忆位实测（2026-10-10 调研，含路径/slug 规则/映射公式）：ZCode（sha256(小写路径)[:16] 可精算，源码级证据）、Qoder（CJK→`-`，jsonl cwd 反查）、QoderCN、Trae CN（`-p2-` 后缀不可算）、Codex（条目内 applies_to）、WorkBuddy、Claude Code、项目根兜底——完整数据在 super-memory `references/memory-addressing.md`（已知形态表）与本机调研报告。**addressing.py 与论文 §寻址的直接素材。**

## 四、竞赛与转化

> ⚠️ **2026-11-12 核实结果：M4b 原计划两条赛道均已落幕**——EverMind Memory Genesis 决赛已办（420+ 参与者，5 名获奖者各 $5000 + revenue share，OpenAI/AWS 支持）；Devpost「Memories That Last」两届均已 ended（winners 可查）。M4b 转入**下一届监测**状态，触发条件已改写进 ROADMAP。

| 赛事 | 规模/奖金 | 契合 | 状态 |
|---|---|---|---|
| EverMind Memory Genesis 2026（evermind.ai/activities） | $80k+ 总奖池 | ★★★ 直接对口 | **已落幕**（决赛 2026-Q4 办结）；待下一届 |
| Devpost「Memories That Last」 | hackathon | ★★ | **已 ended**（两个页面均结束）；待新届 |
| Berkeley RDI LLM Agents Hackathon（rdi.berkeley.edu） | $20k 现金 + 安全赛道 | ★★ | 关注下一届 |
| Creatio Agent Arena 等 | 各类 agent 赛 | ★ | 观察 |

**核实纪律**：赛前必须重新联网核实（奖池/时间/题面会变），本表 2026-11-12 更新——下一届开赛信号进 §五挂账监测。

## 五、待补调研（挂账）

- [x] LongMemEval 的具体接入方式与基线复现成本 → **已核实（2026-11-12）**：官方 repo xiaowu0162/LongMemEval + 现成 harness memory_and_context_eval_harness（对跑 Mem0/Zep），复现成本低；详见 §一 LongMemEval 行
- [x] LoCoMo 基准与 LongMemEval 的取舍 → **已定（2026-11-12）**：LongMemEval-V1 为主（形态对口：多会话聊天记忆；harness 同表支持 LoCoMo 作对照）；V2 方向不对口（web agent 体验记忆）暂不接入
- [ ] 下一届 memory 竞赛开赛信号监测：EverMind 下一届 / Devpost 新届 / Berkeley RDI 下一届——**M4b 新触发条件**（原两赛道已落幕，见 §四）
- [ ] NeurIPS/ACL/ICML 2027 的 agent memory 相关 workshop 的 CFP 时间线（M5b 前）——LongMemEval-V2 中稿 ICML 2026（icml.cc/virtual/2026/67423）说明该方向在主会站稳，workshop/主会双路径均可行
- [ ] A-Mem/Mem0/LongMemEval 论文全文精读笔记（M5 论文 related work 需精确引用；M3 算法文档已按调研索引要点完成，精读在 M5 前补）
- [ ] 新基准跟踪：MemEval & PropMem（token efficiency 口径）、MemBench、agentmemorybenchmark.ai 排行榜——M4a 跑数字前评估是否一并接入
