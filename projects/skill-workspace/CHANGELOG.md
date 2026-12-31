# Changelog

本文件记录 `skill-workspace` 的版本演进历史。遵循工作区规范：版本记录只追加在此文件，`SKILL.md` 保持无版本史、无演进标记的纯净状态。根 `SKILL.md` 的 `metadata.version` 为全包唯一版本真值。

## [6.0.0] - 2026-12-31

基于 2026 年 Agent Skills 开放规范、Claude Code / Codex 官方文档、Anthropic `skill-creator`、OpenAI `skill-creator`、darwin-skill 3.x 行为棘轮以及 SkillLens / SkillsBench / ACES / Lost in Implicit Routing / SkillProbe / SkillTrustBench 等公开研究，对全包进行结构性升级。

### 破坏性变更与迁移

- **frontmatter 对齐开放规范**：根与两个子技能 `SKILL.md` 默认只保留规范字段（`name`、`description`，根额外用 `metadata.version` 字符串记录版本），移除 `argument-hint`、`context: fork`、`agent`、`allowed-tools` 等专有字段，避免跨宿主与官方 `package_skill.py` 校验失败。需要 Claude Code 专有字段的本地技能可在门禁加 `--profile claude-code`。
- **子技能目录改名**：`subskills/dev` -> `subskills/skill-dev`，`subskills/review` -> `subskills/skill-review`，使 `name` 与目录 basename 一致，符合官方硬性要求。
- **官方 `evals.json` schema**：评测集改为顶层仅 `skill_name` 与 `evals`，每条使用整数 `id`、`prompt`、`expected_output`、字符串数组 `expectations`；移除旧 `assertions` 字段、顶层 `version` 字段以及混入任务集的“不应触发”条目。原 `test-cases.json` 有效样本合并入 `evals.json` 后删除该重复文件。
- **触发评测独立**：新增 `evals/trigger_evals.json`（`query` + `should_trigger`），与任务执行 `evals/evals.json` 分开管理。
- **安全评级词表统一**：统一为四个安全标签（见 `subskills/skill-review/references/security.md` 唯一定义），修正把正常开发权限组合一律判高危的矩阵，区分恶意代码、可疑外联、不安全编码（非恶意但危险写法）与良性敏感操作；不再使用 A/B/C/D 字母做安全评级。
- **评分与保留机制解耦**：9 维 100 分制（等级 A/B/C/D 区间明确为 90–100 / 75–89 / 60–74 / 低于 60）仅作为 E1 读评诊断排序参考；去除“没有 E2 实测就低分否决”和“静态/混合分只升不降”的旧棘轮，改为行为棘轮（`scripts/ratchet.py`）。移除误归属给上游 `plugin-eval` 的自造指标编号与无截断扣分公式。
- **非破坏式发布**：`release_clean.py` 与 `release-clean.ps1/.sh` 不再原地修改或删除源目录文件，绝不删除 `CHANGELOG.md`，改为干净暂存构建 -> 严格门禁 -> 原子落盘并备份。
- **跨平台与 PowerShell 5.1 兼容**：核心逻辑全部收进纯 Python 标准库脚本；`.ps1` 包装改为纯 ASCII 无 BOM 薄转发，避免 Windows PowerShell 5.1 按 ANSI 误解码 UTF-8 中文导致引号吞没、语法崩溃；`.sh` 包装改为薄转发。

### 新增工具

- `gates/fm_parser.py`：纯标准库 YAML frontmatter 解析器（全包唯一实现，支持块映射/序列/多行纯量/字面与折叠块标量/跨行 flow 集合，严格拦截重复键与 tab 缩进）。经与 PyYAML 在本机 605 个真实 frontmatter 对照，605/605 结果完全一致；另对非法 YAML 提前报错防止宿主静默丢字段。
- `gates/check.py` 全面重写：spec / claude-code 双 profile，workbench / universal 策略，支持 `--json` 纯 JSON 输出与显式 `--export-target` 外部目标核对（源码自检默认不耦合安装位）。
- `scripts/deploy_skill.py` 与 `tools/export.py`：默认 dry-run，部署前严格门禁、目标名与 `name` 一致的暂存目录、skills 目录外备份、原子交换、SHA/清单核验与失败自动回滚；拒绝覆盖符号链接/Junction 条目；预设仅内置已核实的 Claude Code（`~/.claude/skills`）与 Codex（`~/.agents/skills`）路径。
- `scripts/skill_search.py`：并发搜索 SkillsMP、skills.sh（`npx skills find`）、GitHub、CocoLoop；URL 编码、超时、单源失败降级；修正 `filename:` 误用于仓库搜索 API 的 0 结果问题；GitHub 403/429 自动回退已登录 `gh`；明确标注 `stars` 为仓库星标。
- `scripts/catalog_audit.py`：只读体检本地技能库规模、同名冲突、物理重复、保留名、frontmatter 错误、描述总字符预算（Codex 8,000 字符初始列表预算预警）与近邻描述重叠对，跨目录按物理路径去重。
- `scripts/ratchet.py`：行为棘轮裁决（`verdict`）、A/B 盲评目录配对与密钥分离（`pair`）、投票严格校验与解盲汇总（`tally`）。
- `scripts/source_cleanup.py` 与包装脚本：统一两段式状态机 `in-use -> releasable -> staged -> purge`，冷静期只按 `staged_epoch`（秒）计算而非目录 mtime，永久删除默认关闭；新增根目录/主目录/git 根/skill 根拒绝保护和重解析点防护。
- `scripts/security_scan.py`：纯标准库确定性安全初筛器（Python AST 文件内跨函数污点追踪覆盖返回值与参数传递及编码包装，支持硬编码密钥自动打码、混淆执行、远程管道进 shell、不安全编码与提示词注入话术教学语境消歧、`allowed-tools` 能力一致性检查；严格沿用四档安全标签，默认排除并在报告中明示 `tests/`、`evals/` 夹具目录，绝不执行被检代码）。
- `scripts/pipeline.py` 与 `flows/pipeline.md`：开发到检查到发布部署一体化编排入口（`init` 无占位骨架生成即自检、`inspect` 六模块只读聚合体检、`release` 前置体检 fail-fast + 非破坏导出/归档 + 默认 dry-run 部署）；Python 语法用 `compile()` 编译而不执行目标脚本；离线官方校验不可用时如实标 `skipped`；配套 `tests/test_pipeline.py` 回归测试。
- **子技能闭包脚本自包含修复**：`_skill_common.build_export_manifest` 在文档引用闭包之上补齐脚本依赖闭包（`.py` 的 AST 本地 import 模块、脚本内字符串引用的 `.py` 目标与包装器对应核心脚本），并将 `gates`/`tools` 纳入路径识别前缀，保证独立子技能导出包内自带的 `release_clean`、`check.py`、`pipeline` 能在子包内部真正运行，而不仅是外层 `SKILL.md` 过校验。
- **安装位成品自检策略自洽**：`gates/check.py` 的 `workbench` 策略改为按根 `evals/` 目录是否存在判定测试集强制要求——源码开发树与不完整的 `evals/` 目录仍强制两文件齐全；已按发布规范整体剔除根 `evals/` 的干净安装/导出成品可直接以 `--policy auto` 自检通过，其余版本对账、卫生与预算约束不变。

### 修复的历史缺陷（升级前实测复现）

- 旧 `release-clean.ps1`（UTF-8 无 BOM 含中文）在 Windows PowerShell 5.1 下报 `TerminatorExpectedAtEndOfString` 无法运行；旧 `source-cleanup.ps1` 会把无 BOM 标记重写为带 BOM + CRLF。
- 旧 `source-cleanup.ps1` 用目录 `LastWriteTime` 判定冷静期，刚入暂存 1 秒的目录可被判“超过 7 天”而立即永久删除。
- 旧文档推荐 `Copy-Item -Path projects\demo -Destination .agents\skills\demo -Recurse -Force`，在目标已存在时生成 `demo\demo\SKILL.md` 双层嵌套并残留旧文件。
- 旧 Bash 清洗用正则直接删 `version:` 行，误删 SKILL.md 代码示例字段并把嵌套 YAML 删成孤儿行；Bash 清理脚本先删文件再 `du` 统计导致释放空间恒为 0。
- 旧主入口 `context: fork` 与强制多轮问话冲突（fork 默认后台且不继承对话历史）；旧 G3 规则甚至在用户明确说“不用生成文件”时仍强制生成。
- 旧规范链接指向 404 的 `anthropics/agent-skills`；旧文档误称 `skill-creator` 含 `init_skill.py`（实际在 OpenAI `openai/skills`）与 `skills-ref` 可执行文件（PyPI `skills-ref` 0.1.1 实际 CLI 为 `agentskills`）。

## 历史版本说明（v5.x 及以前）

本文件于 6.0.0 新建；5.4.0 及更早的版本演进说明原散落在 `README.md` 与各文件内嵌“更新日志”章节，自 6.0.0 起统一收敛到本文件维护，旧版原文可在仓库 git 历史与升级前快照中查阅。
