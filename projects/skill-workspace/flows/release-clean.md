# 非破坏式发布：干净构建、门禁放行、源目录零改动

发布清洗的目标是让最终运行包只包含 Agent 需要的文件，**而不是把源码目录删干净**。旧版原地正则删 `version:` 行、删 `CHANGELOG.md`、移动 `.dev-memory.md` 的做法已被彻底废弃（曾实测破坏嵌套 YAML 示例并导致 PS 5.1 脚本崩溃）。

## 一、本工具做什么、不做什么

- **绝不修改源目录中的任何文件**：代码围栏里的示例字段、YAML 嵌套结构都不会被正则误删。
- **绝不删除或改写源 `CHANGELOG.md`**：它是项目版本记录的唯一归档。导出目录默认保留它（可显式 `--no-changelog` 不传）；打 `.skill` 发布归档时遵循最小运行集可不带，但源文件始终原样保留。
- **干净暂存构建 -> 完整集过严格门禁 -> 按需剔除默认排除项 -> 原子落盘**：在临时目录里组装完整暂存包（含评测集，让门禁能审查完整开发态结构）并过严格门禁（门禁策略默认 `auto`：本工作台自身用 `workbench`，普通 skill 自动用 `universal`）；门禁通过后再从暂存包移除默认不交付的根 `evals/`（归档/部署场景）并核对清单，只有完全一致才原子替换目标；目标已存在且指定 `--force` 时，旧目录先改名备份（`.<name>.prev-*`）。

## 二、标准命令

```bash
# 1. 仅做发布就绪检查（只读，退出码 0 表示 ERROR 为 0）
python -B scripts/release_clean.py --check
python -B scripts/release_clean.py /path/to/skill --check --profile spec

# 2. 导出干净目录（不覆盖已存在目标，除非加 --force）
# 注意：若要把导出目录直接交给官方 agentskills validate 校验或直接安装，目录名必须等于 name！
# 建议导出到形如 <输出父目录>/skill-workspace 的路径，而不是任意名（任意名会触发工具的 name 不一致 WARN）。
python -B scripts/release_clean.py --export /tmp/release-out/skill-workspace
python -B scripts/release_clean.py --export /tmp/release-out/skill-workspace --force --exclude-evals --no-changelog

# 3. 打发布归档（.skill 或 .zip，内部路径为 <skill_name>/<相对路径>，对齐官方 package_skill.py）
python -B scripts/release_clean.py --archive /tmp/my-skill.skill
python -B scripts/release_clean.py --archive /tmp/my-skill.skill --force --keep-evals

# 4. 独立子技能闭包打包（把 subskills/skill-dev 提升为包根并收集被引用的包根资源）
python -B scripts/release_clean.py --subskill skill-dev --export /tmp/skill-dev-standalone
python -B scripts/release_clean.py --subskill skill-review --archive /tmp/skill-review.skill --force
```

### PowerShell / Bash 薄包装

包装脚本只负责调用 `python` 并透传退出码，自身不含正则清洗逻辑：

- PowerShell（兼容 Windows PowerShell 5.1，文件纯 ASCII 无 BOM）：

```powershell
python -B scripts/release_clean.py --check
.\scripts\release-clean.ps1 -Path . -Export C:\Temp\skill-workspace-clean
.\scripts\release-clean.ps1 -Path . -Archive C:\Temp\skill-workspace.skill -Force
```

  说明：保留的 `-Apply` 参数仅为兼容旧命令行调用，脚本会明确打印提示——发布清洗**不会原地改源目录**，请用 `-Export` 或 `-Archive` 指定干净输出位置。

- Bash / Git Bash：

```bash
sh scripts/release-clean.sh --check
sh scripts/release-clean.sh --archive /tmp/skill-workspace.skill --force
```

## 三、导出排除规则（与官方对齐）

`release_clean.py` 通过 `build_export_manifest` 生成清单，默认排除：

- 目录：`.git`、`__pycache__`、`.pytest_cache`、`.mypy_cache`、`.ruff_cache`、`.research`、`artifacts`、`node_modules`、`.venv`。
- 文件：`.dev-memory.md`、`.DS_Store`、`Thumbs.db`、受管标记 `.skill-workspace-source`、`*~`、`*.bak`、含 `.bak-` 或 `.tmp` 的临时文件。
- 导出包根目录的 `evals/`：打归档（`--archive`）与部署时默认排除（主包与 `--subskill` 独立子技能包一致，子技能里的 `evals/` 提升到包根后也属于导出根 `evals/`），与 Anthropic 官方 `package_skill.py` 行为对齐——防止执行 agent 在运行时读到评测答案造成数据污染。归档用 `--keep-evals`、部署用 `--include-evals` 可显式保留；`--export` 目录默认保留清单内 `evals/`，加 `--exclude-evals` 可排除。

## 四、发布前人工复核清单

1. 根 `SKILL.md` 的 `metadata.version` 字符串与 `CHANGELOG.md` 首个 `## [x.y.z]` 标题一致（门禁 `check_version` 已机械校验）。
2. `SKILL.md` 正文与 frontmatter 中无版本演进史或 `vX.Y 新增` 标注，无 `TODO` 残留（门禁 `check_purity` 已校验）。
3. 官方外部校验（可选，有 uvx 时）：`uvx --from skills-ref agentskills validate <导出目录>`。
4. 如需打官方 `.skill` 包，也可在导出目录上使用官方 `skill-creator` 的 `package_skill.py` 复核。
