# Agent Skills 开放规范与宿主官方事实核对

本文件是全包唯一的规范事实基准，供创建、审查、发布、部署各流程共同引用（避免各子技能重复维护多份规范导致漂移）。以下结论均基于官方规范网页、官方文档与实测 CLI/脚本核对；外部网页可能更新，重大决策前可按文末官方链接复核。

## 一、Agent Skills 开放规范（跨宿主分发默认标准）

官方规范地址：`https://agentskills.io/specification`。

### 1. 目录与文件

- Skill 是一个目录，根下必须有 `SKILL.md`（区分大小写）。
- 可选目录常用 `scripts/`、`references/`、`assets/`。文件引用使用相对于 Skill 根目录的路径，避免多层深嵌套引用（一层可达最佳）。

### 2. frontmatter 6 个规范字段

| 字段 | 必填 | 约束（规范原文与实测） |
| --- | --- | --- |
| `name` | 是 | 1–64 字符；仅限小写字母、数字和单个连字符 `-`；不能以 `-` 开头或结尾，不能含连续 `--`；**必须与父目录名完全一致** |
| `description` | 是 | 非空，1–1024 字符；写清“做什么”与“什么时候用”；避免尖括号 `<` / `>`（Claude Code 打包上传硬校验会拒绝） |
| `license` | 否 | 许可证名称或说明字符串（如 `MIT`），也可指向附带许可文件 |
| `compatibility` | 否 | 非空字符串，最多 500 字符；说明环境依赖/限制 |
| `metadata` | 否 | 规范定义为键值字符串映射（string -> string）。注意 Claude Code 若收到非 map 值会整体丢弃 `metadata`；自定义键值都建议写成字符串，键名不要复用 frontmatter 顶层字段名（如不要叫 `paths`） |
| `allowed-tools` | 否 | 字符串（实验性），空格分隔工具名。预授权宽泛 Shell（如 `Bash` 或全量 Shell）会扩大攻击面，无必要不写 |

- 规范字段之外不要乱放自定义顶层键。跨宿主打包时，非规范顶层字段会被官方校验器拒绝。
- YAML frontmatter 若语法非法，部分宿主的行为是“仍加载 skill 但所有字段为空”——所以把 YAML 语法错误当作发布阻断项，不要指望宿主容错。

### 3. 官方参考校验器与打包脚本（实测命令）

- **PyPI 包 `skills-ref`（0.1.1 实测）**：
  - 安装后提供的可执行命令是 **`agentskills`**，不是 `skills-ref`（规范网页部分示例写 `skills-ref validate`，直接用 PyPI 默认脚本名会找不到命令）。
  - 正确调用：`uvx --from skills-ref agentskills validate <skill目录>`。
  - 实测严格拦截：空 `name` / `description`、`name` 与目录名不一致、非 6 规范字段。对 `metadata` 内非字符串值实测较宽容，但写文档与门禁仍按规范建议用字符串，避免不同实现行为分裂。
- **Anthropic 官方 `package_skill.py` 与 `quick_validate.py`**（位于 `https://github.com/anthropics/skills` 的 `skills/skill-creator/scripts/`）：
  - `quick_validate.py` 依赖 PyYAML，做 6 字段白名单、`name` 正则/长度/连字符规则、description 禁 `<`/`>` 与 ≤1024、compatibility ≤500。其小瑕疵是 `if name:` 对空字符串跳过校验，而 `agentskills validate` 能抓到。
  - `package_skill.py` 产出 `<skill_name>.skill`（zip 压缩包），内部路径以 `<skill_name>/<相对路径>` 开头；自动排除 `__pycache__`、`node_modules`、`.DS_Store`、`*.pyc` 以及**根目录 `evals/`**。
  - 本包 `scripts/release_clean.py --archive` 与 `scripts/deploy_skill.py` 默认排除导出根 `evals/` 正是对齐此行为。

## 二、Claude Code 官方补充规则

官方文档：`https://code.claude.com/docs/en/skills`。

- **frontmatter 字段全集（21 个）**：6 个开放字段加上 `when_to_use`、`argument-hint`、`arguments`、`disable-model-invocation`、`user-invocable`、`disallowed-tools`、`model`、`effort`、`context`、`agent`、`background`、`hooks`、`paths`、`shell`。本包门禁 `--profile claude-code` 按这 21 个字段白名单校验。
- **触发列表预算**：`description` 与 `when_to_use` 合起来在技能列表中展示预算约 **1,536 字符**，超出会被截断；把触发关键信息放前面。
- **加载机制与 `context: fork`**：`context: fork` 会在隔离子代理上下文运行，**不继承当前对话历史**；`background` 默认是 `true`（后台运行）。因此如果 skill 需要在流程中向用户多轮提问、澄清需求，用 `context: fork` 会造成上下文断裂与体验冲突，应使用默认 inline（主对话内）执行。
- **打包上传限制**：通过 Skills API 或 claude.ai 上传时只接受 6 个开放字段，并拒绝 description 中的 `<` / `>`、零宽字符（U+200B–U+200D、U+FEFF）、双向控制字符（U+202A–U+202E、U+2066–U+2069）、私用区字符（U+E000–U+F8FF）与 NBSP（U+00A0）。
- **安装与去重**：个人目录 `~/.claude/skills/<name>/`，项目目录 `<项目根>/.claude/skills/<name>/`，支持指向目录的符号链接并做去重。保留名 `synced`、`anthropic-skills`（含 `anthropic-skills:` 前缀）不可作为自建 skill 名。
- **布尔字段与变量**：`disable-model-invocation`、`user-invocable`、`background` 等布尔字段除 true/false 外官方也接受字符串 `yes/no/on/off/1/0`。内置变量名以官方文档为准（如 `${CLAUDE_SESSION_ID}`），不要臆造 `${SESSION_ID}` 之类的名称。

## 三、OpenAI Codex 官方补充规则

官方文档：`https://developers.openai.com/codex/skills`。

- **扫描目录**：
  - 仓库级：从当前工作目录向上到仓库根，扫描各级 `.agents/skills/<name>/`。
  - 用户级：`$HOME/.agents/skills/<name>/`（不是 `~/.codex/skills`，别写错）。
  - 管理员级：`/etc/codex/skills`；另有内置系统技能目录。
- **同名不合并**：如果不同位置存在两个相同 `name` 的技能，Codex 不会像合并去重那样只留一个，两个都可能出现在列表里——部署时避免用户级和项目级重复装同名不同源的技能。可在 `~/.codex/config.toml` 用 `[[skills.config]]` 配置禁用指定技能。
- **8,000 字符 / 2% 上下文预算的真实含义**：
  - Codex 官方说明初始技能列表预算为 **8,000 字符（或上下文窗口的约 2%）**：超出时先缩短 description，大库可能省略部分技能不进入初始列表。
  - 这个预算是针对**初始技能列表（metadata/description 展示）**，**不是 SKILL.md 正文有 8KB 截断**——正文是触发后才加载的。旧文档“正文超 8KB 会被截断”的说法有误，已更正。
- **`agents/openai.yaml`**：可选配置文件，包含界面展示信息以及 `policy.allow_implicit_invocation`（是否允许隐式触发）、`dependencies.tools` 等依赖声明。

## 四、官方初始化/评测工具的位置（避免张冠李戴）

- Anthropic `skill-creator`（`anthropics/skills` 仓库 `skills/skill-creator/scripts/`）当前脚本实测列表：`aggregate_benchmark.py`、`generate_report.py`、`improve_description.py`、`package_skill.py`、`quick_validate.py`、`run_eval.py`、`run_loop.py`、`utils.py`——**没有 `init_skill.py`**。
- `init_skill.py` 在 OpenAI `openai/skills` 仓库（`https://github.com/openai/skills`）的 `skills/.system/skill-creator/scripts/` 下（同目录还有 `generate_openai_yaml.py`、`quick_validate.py`）。
- 官方任务评测 schema（`skill-creator/references/schemas.md`）：
  - 文件 `evals/evals.json` 顶层只有 `{"skill_name": "<name>", "evals": [...]}`，不要放 `version` 等额外顶层字段。
  - 每项字段：`id`（整数）、`prompt`（字符串）、`expected_output`（字符串）、可选 `files`（相对该 skill 目录的路径字符串数组，引用的文件必须真实存在）、`expectations`（可核验陈述的字符串数组）。旧字段名 `assertions` 不是当前 schema 字段名。
  - 评分产物 `grading.json` 的期望项结构为 `{ "text": "...", "passed": true/false, "evidence": "..." }`。
  - **触发评测**是另一件事：独立 JSON 数组 `[{"query": "...", "should_trigger": true/false}]`（如本包 `evals/trigger_evals.json`），不要把“不应触发”的问题混进任务执行评测集里当作任务完成度评分项。

## 五、官方参考链接

- 开放规范：`https://agentskills.io/specification`
- 官方参考实现仓库（Apache-2.0）：`https://github.com/agentskills/agentskills`（注意旧文档写的 `https://github.com/anthropics/agent-skills` 实测返回 404，已更正）
- Anthropic Skills 官方仓库：`https://github.com/anthropics/skills`
- Claude Code Skills 文档：`https://code.claude.com/docs/en/skills`
- OpenAI Skills 仓库：`https://github.com/openai/skills`
- Codex Skills 官方文档：`https://developers.openai.com/codex/skills`
- Vercel `npx skills` 生态仓库（MIT）：`https://github.com/vercel-labs/skills`
