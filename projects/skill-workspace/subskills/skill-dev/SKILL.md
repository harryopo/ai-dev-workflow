---
name: skill-dev
description: 设计、创建与迭代 AI Agent Skill（SKILL.md 及其脚本、参考文档与评测集资源）的开发子技能。负责需求边界收敛、开放规范 6 字段编写、触发描述与近邻反例设计、渐进披露结构拆分、可测试脚本编写、官方 schema 评测集构建与迭代验证。当用户要求新建 skill、写一个 SKILL.md、给现有 skill 加功能或重构目录结构、编写 skill 评测集时使用。Use when creating, writing, structuring, or iterating an Agent Skill and its SKILL.md, scripts, references, and evals.
---

# Skill 开发（skill-dev）

目标：交付**能触发、结构合规、内容不冗余、脚本真能用、效果可验证**的 skill，而不是一篇漂亮但无法执行的长提示词。

本文件由工作台主入口或用户直接加载执行。若你在独立部署的 `skill-dev` 包里工作，文中提到的 `knowledge/`、`rubric/` 路径均相对当前 skill 根目录。

## 一、先读哪些参考（按需 Read，不要一次全读）

- 不确定规范字段、`name` 规则、多宿主差异、官方评测 JSON 格式 -> 读 [开放规范与宿主事实](knowledge/official-spec.md)
- 不确定文件怎么组织、模板长什么样 -> 读 [目录与模板](references/template.md)
- 需要参考一个从零到测试通过的完整小例子 -> 读 [完整示例](references/example.md)
- 写触发描述、把握自由度、设计脚本边界卡壳 -> 读 [开发方法论](references/methodology.md)
- 上下文预算与渐进披露细节 -> 读 [上下文管理](knowledge/context-management.md)
- 改完想验证是否真的变好 -> 读 [优化与行为棘轮](rubric/ratchet-mechanism.md) 与 [多评委规则](rubric/multi-judge.md)
- 想避开常见翻车做法 -> 读 [反模式清单](knowledge/anti-patterns.md)

## 二、标准开发流程（6 步）

### 第 1 步：确定目标、落点与边界

1. **确认创建位置**：优先服从用户明确指定的目录；若在工作区内开发，遵循工作区约定（本仓库真值源放在工作区的 `projects/<skill-name>/` 下）。不要默认往宿主的安装目录里直接建开发草稿。
2. **起合法的 `name`**：
   - 1–64 字符，只含小写字母、数字和单个连字符 `-`（如 `meeting-action-items`）；
   - 不以 `-` 开头/结尾，不含连续 `--`；**所在目录名必须与 `name` 完全相同**；
   - 不要用宿主保留名（如 `synced`、`anthropic-skills` 及其前缀）。
3. **明确 5 个触发正例 + 5 个近邻反例**（先想清楚或问用户）：
   - 正例：用户真的会怎么开口说这个任务（含口语、英文混合、省略说法）。
   - 近邻反例：听起来沾边、但**不该**加载这个 skill 的任务（例如做“会议纪要转行动项”的 skill，反例是“把这篇会议新闻总结成 200 字摘要”）。
   - 如果用户一次性给了明确完整的开发要求并让你直接做，不必反复追问形式问题；只有关键目标模糊且选错会大返工时，按 [需求澄清原则](knowledge/requirements.md) 集中提 1–3 个带推荐选项的问题。

### 第 2 步：规划最小必要资源（简洁优先）

先问自己：这个任务用纯指令够不够？哪些部分值得写成脚本或参考文件？

| 内容类型 | 放在哪 | 判断标准 |
| --- | --- | --- |
| 触发条件、核心流程主干、分支路由 | `SKILL.md` 正文 | 每次触发都要知道的骨架；目标 150–200 行内，硬上限 500 行、估算低于 5,000 tokens |
| 长参考表、特定场景细则、字段说明、完整示例 | `references/<主题>.md`（或其他清晰命名目录） | 只在特定分支才需要读的内容；从 `SKILL.md` 直接给链接并写明何时读 |
| 重复执行、逻辑脆弱、格式严格的操作 | `scripts/<动作>.py` | 模型每次手写都容易错（如解析复杂格式、严格校验、原子文件操作）的逻辑固化成脚本 |
| 评测样本 | `evals/evals.json`（开发态）+ `evals/trigger_evals.json` | 任务完成质量评测与触发评测分开；发布时根 `evals/` 默认不进入运行包 |

**禁止事项**：
- 不为了凑目录结构创建空的 `scripts/`、`references/` 或示例占位文件；不需要的目录就不建。
- 不在 skill 包里塞无关的 README 教程副本、构建缓存、`.research/` 或调研克隆的第三方整仓库（若所在项目工作区规范明确要求根 `README.md` 与 `CHANGELOG.md`，遵循项目规范）。
- 不臆造“初始化脚本 `init_skill.py` 一定在某某包里”：Anthropic 与 OpenAI 的 `skill-creator` 脚本布局不同，已核实事实见 `knowledge/official-spec.md`。没有官方初始化脚本时直接按 `references/template.md` 手工创建目录和文件即可，干净可控。若你当前运行在完整的 `skill-workspace` 工作台包内，也可使用工作台脚本目录下的 `pipeline.py`（`init` 子命令）生成无占位骨架并立即自检；独立导出的 `skill-dev` 包不含该模块，直接按上述模板创建即可。

### 第 3 步：编写 `SKILL.md`

#### frontmatter（跨宿主默认规范 6 字段）

默认只写 `name` 和 `description` 两个字段（按需加 `license`、`compatibility` 或字符串值 `metadata`）：

```yaml
---
name: meeting-action-items
description: 把会议记录、访谈速记或语音转写稿整理为结构化行动项清单（负责人、截止时间、事项、原文依据），未提及的信息留空不编造。当用户提供会议转录文本并要求提取待办、行动项、TODO 分工或会议纪要表时使用。Use when extracting action items, owners, and deadlines from meeting transcripts or notes.
metadata:
  version: "1.0.0"
---
```

规则检查点：
- 用单行普通 YAML 字符串（或双引号包裹），不要用 `|` / `>` 块标量（部分 lint 工具提示且多行换行在部分列表里显示不佳）。
- `description` 里**不放**尖括号 `<` `>`、零宽/双向控制字符、不换行空格，长度 ≤1024 字符（建议 150–450 字符内说清事）。
- 不写版本演进史到 `description`（如不要在开头写某版本更新说明）。
- 不要顺手加 `context: fork`：交互式多轮问话在 fork 下拿不到历史且默认后台运行，极易坏体验。跨宿主默认也不加 `argument-hint` 等专有字段。
- `metadata` 必须是 map 且值写成字符串（给 `version` 加引号）。

#### 正文（面向另一个 Agent 实例写操作指令）

- 使用**祈使句 / 不定式**（“读取输入文件”、“核对负责人是否出现在原文中”），不要写“本技能旨在帮助您……”式的自我介绍。
- 触发条件已经在 `description` 里写过一遍，正文开头不要再写“何时使用本技能”长章节。
- 正文推荐骨架：
  1. **输入与前置条件**：接受什么输入；缺关键输入时如何获取（从上下文找 -> 读文件 -> 问用户）。
  2. **执行步骤**（编号列表，每步有动作和产出）：写清顺序、判断分支与失败兜底。
  3. **资源使用指引**：哪个分支读哪个参考文档、运行哪条 `python -B scripts/...` 命令（告诉 Agent 用包根绝对路径拼接脚本路径，不要写宿主私有变量占位符）。
  4. **输出格式与验收标准**：字段清单、格式示例、**禁止编造未提供的信息**、自检项。
- 不在 `SKILL.md` 写“更新日志/版本历史/迁移指南”标题，不写版本演进标记，不留未处理的占位标记（具体以门禁规则为准）。

### 第 4 步：编写脚本与评测集

#### 脚本编写规则（`scripts/`）

- 优先 Python 标准库（能在无第三方依赖环境直接跑），CLI 支持 `--help` 与清晰的非零退出码。
- 网络请求、子进程调用必须设超时；非交互脚本不在 stdin 阻塞等待输入。
- 文件写入用临时文件原子替换；Windows `.ps1` 若有必要才写，且保持纯 ASCII（或直接用 `.py` 避免编码坑）。
- 代码、注释、日志、测试断言一律不用 emoji，用 `[OK]` / `[WARN]` / `[ERROR]` / `[INFO]`。
- 写完**必须实际运行脚本测试**（覆盖正常路径 + 至少一个异常输入），不能写完就交付。

#### 官方评测集 `evals/evals.json`

严格按官方 schema（门禁会机械校验）：

```json
{
  "skill_name": "meeting-action-items",
  "evals": [
    {
      "id": 1,
      "prompt": "这是今天产品会的速记：小王负责周三前出原型，预算那块还没定谁跟。帮我提一下待办。",
      "expected_output": "输出包含负责人小王的行动项，截止时间为周三；预算跟进项的负责人留空或标待确认，不编造人名。",
      "expectations": [
        "输出中包含负责人为小王的条目",
        "预算跟进项没有被编造具体负责人姓名",
        "截止时间周三与小王的事项正确关联"
      ]
    }
  ]
}
```

- 顶层只放 `skill_name` 和 `evals`；`id` 为互不重复的整数；用 `expectations`（字符串数组），不用旧字段 `assertions`，不另建冲突的测试用例 JSON。
- `files` 若填，必须是相对该 skill 根目录的真实存在文件路径（例如测试输入放 `evals/fixtures/...` 并在 `files` 里引用）。
- 触发评测单独写 `evals/trigger_evals.json`，格式为数组 `[{"query": "...", "should_trigger": true}]`，正负例都要有近邻难度的样本（不能只拿明显无关的话当负例）。
### 第 5 步：跑门禁与测试闭环

开发目录不是工作台自身（无 `flows/`、`subskills/`）时，门禁自动使用 `universal` 通用策略（或者显式传 `--policy universal`）；如果目标就是本工作台包本身，用 `--policy workbench`（默认 auto 会自动识别）。

```bash
# 通用规范严格门禁（跨宿主打包前必跑）
python -B gates/check.py <目标skill目录> --profile spec --policy universal --level strict
# 若只在 Claude Code 使用专有字段，改用 claude-code 档位并在交付说明中告知用户不可跨宿主打包
python -B gates/check.py <目标skill目录> --profile claude-code --policy universal --level strict
# 有脚本单测时用标准库 unittest 或 pytest 运行
python -B -m unittest discover -s <目标skill目录>/tests -v
```

若当前环境安装了 uvx，可额外跑官方规范参考校验器（注意可执行文件名是 `agentskills`）：

```bash
uvx --from skills-ref agentskills validate <目标skill目录>
```

遇到门禁报错先修源文件，**不要靠放宽门禁或加豁免注释蒙混过关**。所有 SKILL.md 改动都应复核：UTF-8 无 BOM、`name` 与目录名一致、无尖括号非法字符。

若在完整工作台内开发，除上面门禁外还可运行工作台脚本目录下的 `pipeline.py`（`inspect` 子命令）一次完成门禁、静态安全初筛、纯编译语法检查与导出预览；所有检查都只读不执行你的目标脚本。

### 第 6 步：交付与后续迭代

1. 交付时向用户展示：目录结构树、关键设计取舍、实际跑过的验证命令与真实结果（明确哪些已验证、哪些未跑）。
2. **不要替用户执行部署覆盖安装位或 git 提交**：把文件交给用户审核，用户确认后再用工作台的部署工具安全部署。
3. 进入优化迭代阶段时，按 `rubric/ratchet-mechanism.md` 的对照盲评与客观回退规则验证改动效果——不要只凭静态读评分上涨就宣称优化成功。

## 三、交付前自检清单（逐项打勾）

- [ ] `SKILL.md` 所在目录名 == frontmatter `name`，`name` 符合小写连字符规则。
- [ ] frontmatter 只含目标 profile 允许的字段，`metadata` 值都是字符串。
- [ ] `description` 包含“做什么 + 何时用”，无 `<`/`>`，≤1024 字符，建议含自然英文触发短语以兼容英文 lint。
- [ ] 正文 ≤500 行且估算 tokens <5,000（理想在 200 行内），无版本演进史章节、无未清理的英文待办标记、无宿主私有变量占位符。
- [ ] 所有正文提到的 `scripts/...`、`references/...` 等路径真实存在且未逃逸出包根（非 fenced 示例路径都已核对）。
- [ ] `evals/evals.json` 和 `evals/trigger_evals.json` 符合官方 schema 且 ID 唯一。
- [ ] 所有附带脚本在目标 Python 环境真实运行过测试。
- [ ] 严格门禁与单元测试全部通过，退出码为 0。
