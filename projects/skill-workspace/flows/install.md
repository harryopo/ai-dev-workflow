# 安装流程：先审查、再原子落盘、可回滚

安装第三方 skill 会把它放进 Agent 未来会自动读取的指令与脚本目录，因此“先装上看看”是不安全的默认做法。

## 标准步骤

### 1. 确定目标宿主与安装位置

以下路径已按官方文档核实：

| 宿主 | 用户级（个人） | 项目/仓库级 |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/<name>/` | `<项目根>/.claude/skills/<name>/` |
| Codex | `$HOME/.agents/skills/<name>/` | 仓库根及其上级范围内 `.agents/skills/<name>/` |
| 多宿主共享 agents 目录 | `~/.agents/skills/<name>/` | `<项目根>/.agents/skills/<name>/` |

注意：

- 先检查目标目录是否已被占用、是否为符号链接或 Windows Junction：`catalog_audit.py` 与 `deploy_skill.py` dry-run 都会提示。
- 同名不同源的技能在部分宿主里不会合并，可能同时出现在列表中，造成误触发；用户级与项目级都装时要特别留意。
- 其他宿主（如 Cursor、Trae、CodeBuddy 等）目录约定差异较大，`deploy_skill.py` 不为未经官方核实的宿主写死路径——请让用户确认路径后通过 `--target-dir <skills父目录>` 显式传入。

### 2. 隔离获取与静态安全审查

1. 将第三方仓库浅克隆到临时目录或受管源码目录（`source_cleanup.py clone --url <url>`），不要直接克隆进正式 skills 目录。
2. 找到目标 `SKILL.md` 所在目录，核对 `name` 与目录名一致、许可证明确。
3. 做安全审查（参考 `subskills/skill-review/references/security.md`）与规范检查：

```bash
python -B gates/check.py <候选skill目录> --profile spec --policy universal --level strict
```

4. 若命中危险外联、凭据窃取、提示词注入、混淆脚本或未经请求的持久化修改，给出安全阻断结论并停止安装；不可仅凭高下载量或高星标放行。

### 3. 预览 -> 确认 -> 原子安装

```bash
# 第一步：dry-run 预览（不写任何目标目录）
python -B scripts/deploy_skill.py --source <候选skill目录> --target-dir <skills父目录>

# 第二步：向用户报告预览差异、备份位置与安全审查结论，取得同意后执行
python -B scripts/deploy_skill.py --source <候选skill目录> --target-dir <skills父目录> --apply
```

如果用户只要**单个独立子技能**（例如从多子技能包中只装 `skill-dev`），用 `--subskill <name>`，工具会自动闭包收集被引用的包根资源并做独立门禁：

```bash
python -B scripts/deploy_skill.py --source projects/skill-workspace --subskill skill-dev --target-dir <skills父目录>
```

### 4. 安装后验证与回滚

- 验证目标目录存在 `SKILL.md`，`name` 与目录名一致，且无 `demo/demo/SKILL.md` 式双层嵌套。
- 若安装后行为异常，从 `<skills父目录的父目录>/.skill-workspace-backup/` 找到对应备份恢复：

```bash
python -B scripts/deploy_skill.py --target-dir <skills父目录> --restore-backup <备份目录路径> --apply
```
