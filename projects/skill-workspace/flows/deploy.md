# 部署与同步：原子交换、外部备份、可回滚

同步 skill 到宿主 skills 目录是一个“先发布干净暂存包，再整目录替换”的过程。**严禁**对已存在的目录执行递归覆盖复制。

## 一、为什么不用递归复制

实测在目标目录已存在时执行旧式命令（`Copy-Item -Path projects\demo -Destination .agents\skills\demo -Recurse -Force` 或 `cp -r` 到已存在目录）会：

1. 生成 `demo\demo\SKILL.md` 双层嵌套，真正的根 `SKILL.md` 根本没更新；
2. 目标目录里已被删除的旧文件永久残留，产生新旧逻辑混杂与断链。

因此所有同步统一走 `scripts/deploy_skill.py`（或委托它的 `tools/export.py`）。

## 二、标准使用方式

```bash
# 1. 默认 dry-run：构建干净暂存包并过严格门禁，只输出差异预览，不碰目标目录
python -B scripts/deploy_skill.py --target-dir .agents/skills

# 2. 用户确认后实际部署（支持重复 --target-dir 一次同步多个父目录）
python -B scripts/deploy_skill.py --target-dir .agents/skills --apply

# 3. 使用已核实官方路径的宿主预设（--host claude-code|codex|agents，配合 --scope user|project）
python -B scripts/deploy_skill.py --host claude-code --scope user
python -B scripts/deploy_skill.py --host codex --scope user --apply

# 4. 独立部署某个子技能（自动闭包打包其引用的包根资源）
python -B scripts/deploy_skill.py --subskill skill-review --target-dir ~/.agents/skills --apply

# 5. 兼容旧工具入口（默认 dry-run；--apply 时必须显式目标或显式 --legacy-defaults）
python -B tools/export.py --target-dir .agents/skills
python -B tools/export.py --target-dir .agents/skills --apply
```

注意 `--target-dir` 传的是 **skills 父目录**（如 `.agents/skills`），不是单个 skill 目录；工具会自动拼接 `<skills父目录>/<name>`，其中 `name` 取自源 `SKILL.md`。

## 三、内部安全保证（代码级已实现）

1. **干净清单**：默认排除 `__pycache__`、`.pytest_cache`、`.research`、`.git`、`node_modules`、`.dev-memory.md`、备份与临时文件，以及根目录 `evals/`（对齐官方打包脚本，防测试答案泄漏给执行 agent；`--include-evals` 可显式保留）。
2. **门禁前置**：在目标父目录下的临时工作目录里创建名为 `<name>` 的子目录（保证目录名与 frontmatter `name` 相等），先基于**完整清单（含 `evals/`）**过 `--level strict` 门禁（策略默认 `auto`：源包是工作台类结构时用 `workbench`，普通技能用 `universal`）；门禁通过后再按默认规则从交付暂存包中剔除 `evals/`（除非 `--include-evals`）。门禁不过绝不写目标。
3. **防链接覆盖**：若目标 `<skills父目录>/<name>` 本身是符号链接或 Windows Junction，拒绝覆盖链接条目并报告物理父目录，防止误写穿到共享目录。
4. **包外备份 + 原子交换 + 核验回滚**：旧目录先改名移动到 `<skills父目录的父目录>/.skill-workspace-backup/<name>-<时间戳>`（不在 skills 扫描目录内），随后将暂存目录原子 rename 为正式目录，再做逐文件清单与内容核验；任何失败自动恢复旧目录。
5. **路径关系保护**：拒绝部署到源目录内部、源目录自身或源目录祖先；跨多个目录参数按物理 `resolve()` 去重。

## 四、从备份恢复

```bash
python -B scripts/deploy_skill.py --target-dir .agents/skills --restore-backup .skill-workspace-backup/skill-workspace-20261231-120000
python -B scripts/deploy_skill.py --target-dir .agents/skills --restore-backup .skill-workspace-backup/skill-workspace-20261231-120000 --apply
```

## 五、工作区规范提醒

- 在本仓库开发时，`projects/skill-workspace/` 是唯一真值源，安装位副本不是源码；修改必须先落在 `projects/` 下。
- 未经用户明确授权，不要主动覆盖 `.agents/skills/`、`~/.agents/skills/` 等已安装目录。先给 dry-run 预览与差异，用户点头后再加 `--apply`。
