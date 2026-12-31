# skill-workspace

`skill-workspace` 是一个面向 AI Agent Skill **搜索、审查、开发、评测、行为优化、非破坏式发布与多宿主部署**的全生命周期工作台。当前版本：`6.0.0`（唯一版本真值在根 `SKILL.md` 的 `metadata.version`，演进记录见 [CHANGELOG.md](CHANGELOG.md)）。

## 设计要点

- **零第三方依赖的核心工具链**：`gates/`、`scripts/`、`tools/` 下所有 `.py` 仅使用 Python 标准库（3.10+ 语法），无 PyYAML、无 pytest、无 API Key 也能跑门禁、部署、导出、体检与单元测试。
- **跨宿主规范优先**：默认按 Agent Skills 开放规范 6 字段校验（`name`、`description`、`license`、`compatibility`、`metadata`、`allowed-tools`），`name` 必须等于所在目录名；门禁也提供 `--profile claude-code` 支持 Claude Code 官方 21 字段。
- **非破坏式发布与原子部署**：绝不原地清洗源目录或删 `CHANGELOG.md`；部署默认 dry-run，确认后加 `--apply` 执行“暂存门禁 -> 包外备份 -> 原子交换 -> 哈希核验 -> 失败回滚”。
- **行为棘轮替代静态分棘轮**：9 维评分只用于诊断定位与排序；改动是否保留由对照实测（基线 vs 候选盲评 + 客观检查回退否决 + 平局取更短）决定。

## 目录结构

```text
skill-workspace/
├── SKILL.md                     # 主入口（规范字段，inline 运行，渐进披露导航）
├── CHANGELOG.md                 # 唯一版本历史记录（只追加）
├── README.md                    # 面向维护者的使用说明
├── flows/                       # 各场景流程文档（搜索、安装、部署、发布、优化等）
├── knowledge/                   # 规范事实核对、上下文预算、跨平台与反模式知识
├── rubric/                      # 9 维 E1 诊断尺、行为棘轮规则、多评委与证据阶梯
├── subskills/
│   ├── skill-dev/               # 开发子技能（SKILL.md + references/ + evals/）
│   └── skill-review/            # 审查子技能（含唯一安全规则 references/security.md）
├── scripts/                     # 纯标准库可执行工具与 ASCII 薄包装
├── gates/                       # 严格机械门禁、唯一 frontmatter 解析器与测试
├── tests/                       # 脚本级回归测试（unittest 兼容）
├── evals/                       # 官方 schema 任务评测集 + 独立触发评测集
└── tools/                       # 导出兼容入口（委托 deploy_skill.py）
```

## 快速上手

所有命令在包根目录执行；沙箱或 CI 中使用 `python -B`（避免生成 `__pycache__`）：

```bash
# 1. 运行严格门禁与全部测试
python -B gates/check.py --level strict
python -B gates/test_check.py
python -B tests/test_scripts.py

# 2. 搜索与本地技能库体检
python -B scripts/skill_search.py "pdf"
python -B scripts/catalog_audit.py --dir ~/.agents/skills

# 3. 非破坏式导出与打包（不碰源目录）
python -B scripts/release_clean.py --check
python -B scripts/release_clean.py --export /tmp/skill-workspace-clean
python -B scripts/release_clean.py --archive /tmp/skill-workspace.skill

# 4. 安全部署（默认只预览，确认后加 --apply）
python -B scripts/deploy_skill.py --target-dir ~/.agents/skills
python -B scripts/deploy_skill.py --target-dir ~/.agents/skills --apply
```

## 外部校验工具（可选，非运行依赖）

以下工具已实测命令名，仅在已安装 `uv`/`uvx` 或对应环境时使用；不会自动绑卡或付费：

| 工具 | 已验证命令 | 说明 |
| --- | --- | --- |
| 开放规范官方校验器 `skills-ref`（PyPI 0.1.1） | `uvx --from skills-ref agentskills validate <目录>` | 注意 PyPI 包可执行文件是 `agentskills`，不是 `skills-ref` |
| Anthropic `skill-creator` 打包脚本 | 在 anthropics/skills 仓库的 skill-creator 目录内运行 `python -B package_skill.py <目录>`（脚本文件名 `package_skill.py`） | 生成 `<name>.skill` zip，排除根目录 `evals/`；同目录的 `quick_validate.py` 校验 6 字段 |
| OpenAI `skill-creator` 初始化脚本 | `init_skill.py`（在 `openai/skills` 仓库 `skills/.system/skill-creator/scripts/` 下） | 注意 Anthropic 仓库当前无 `init_skill.py`，勿混淆来源 |
| `skilllint` | `uvx --from skilllint skilllint check <目录>` | 英文触发词规则（SK005）对纯中文描述有误报，适合作为辅助参考 |
| Cisco `skill-scanner` | `skill-scanner scan <目录>` | 上游自报纯规则单独召回约 8%，需结合 LLM 策略与人工研判，不能当作唯一防线 |

## 安装位置参考（已按官方文档核实）

- **Claude Code**：个人 `~/.claude/skills/<name>/`；项目 `.claude/skills/<name>/`。
- **Codex**：用户级 `$HOME/.agents/skills/<name>/`；仓库级从当前目录向上到仓库根的 `.agents/skills/<name>/`。
- **通用 agents 目录**：`~/.agents/skills/<name>/`（多个宿主共享；注意同名不同源会在部分宿主重复出现而非合并）。

> 不要手工用 `Copy-Item ... -Destination <已存在目录> -Recurse -Force` 覆盖部署：目标已存在时会在其内部生成 `<name>/<name>` 双层目录并残留旧文件。请使用 `scripts/deploy_skill.py`（自动先备份、原子交换整个目录）。

## 许可证与外部引用

本工作台代码遵循仓库整体许可约定。引用的外部项目（Agent Skills 规范、Anthropic skills、OpenAI skills、darwin-skill、SkillEvaluator、SkillOpt、SkillLens 等）权利归各自作者所有，具体链接与核实结论见 `knowledge/official-spec.md` 与 `rubric/` 文档。
