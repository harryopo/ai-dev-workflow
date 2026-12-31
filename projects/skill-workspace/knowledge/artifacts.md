# 产物归属与落点说明

本文件说明 `skill-workspace` 在执行各类任务时会**真实产生**哪些产物、放在哪里、哪些会进入最终发布包。不虚构任何“历史固定归档目录”——落点以用户指定路径、工作区约定文件或工具的明确默认参数为准。

## 一、产物总表

| 产物类型 | 产生工具 / 流程 | 默认或指定落点 | 是否进入发布包 | 可恢复性 |
| --- | --- | --- | --- | --- |
| 干净发布目录 | `scripts/release_clean.py --export DIR` | 用户显式指定的 `DIR`（拒绝位于源目录内部） | 本身就是干净导出集 | 覆盖加 `--force` 时旧目录先改名为 `.<name>.prev-*` 隐藏备份目录 |
| `.skill` / `.zip` 发布归档 | `scripts/release_clean.py --archive FILE` | 用户指定的 `FILE`，zip 内路径 `<name>/<rel>` | 本身是最终归档 | 覆盖前加 `--force` 确认，写入采用临时文件原子替换 |
| 已安装 skill 目录 | `scripts/deploy_skill.py --target-dir DIR --apply` | `<DIR>/<name>` | 本身是部署产物 | 旧版本完整备份在 `<DIR 的父目录>/.skill-workspace-backup/` |
| 部署失败自动回滚 | `deploy_skill.py` 内部核验 | 自动恢复原目标路径 | 不涉及 | 失败时自动恢复；结果日志打印恢复状态 |
| 部署前备份目录 | `deploy_skill.py` | `<skills父目录的父目录>/.skill-workspace-backup/<name>-<时间戳>` | 否（故意放在 skills 扫描目录之外） | 可用 `--restore-backup <路径>` 恢复 |
| 源码清洗暂存区 | `scripts/source_cleanup.py auto/stage` | `<root>/.trash/<原名>-<时间戳>` | 否 | `restore <暂存名>` 恢复；只有满冷静期且 `purge --yes` 才永久删除 |
| 盲评配对材料 | `scripts/ratchet.py pair --out DIR` | 用户指定 `--out DIR`（含 `blind/`、`votes/`、`keys/`） | 否，严禁放在 skill 发布目录内 | 重跑需显式 `--force`；密钥在 `keys/blind_key.json` |
| 本地技能库体检报告 | `scripts/catalog_audit.py --out FILE` | 仅当显式传 `--out` 才写 Markdown 报告，否则只输出 stdout | 否（除非用户自己写到包内——不推荐） | 纯只读生成，不改被扫描目录 |
| 机械门禁结果 | `gates/check.py` | 默认 stdout；`--json` 输出纯 JSON | 否 | 只读检查，不写被检查目录 |
| 升级方案书与审查报告 | 由 Agent 按用户要求编写 | 用户指定位置；或当前工作区规范指定目录（如本工作区的 `docs/`） | 否（放在 skill 包外） | 文本文件由用户审核后决定是否纳入 git |

## 二、关键落点安全约束

1. **不往 skills 父目录直接丢备份文件夹**：Codex 等宿主会扫描 `.agents/skills/` 的直接子目录找 `SKILL.md`。把备份放成 `.agents/skills/backup-xxx/` 虽然多数情况无 SKILL.md 根入口，但污染目录结构。本包统一放同级隐藏目录 `<skills父目录的父目录>/.skill-workspace-backup/`。
2. **导出目标不能与源重叠**：`release_clean.py` 和 `deploy_skill.py` 都会校验源目录与目标目录不互相包含、不相同，防止 `shutil.copytree` 把目录复制进自己造成无限递归。
3. **盲评密钥与测试答案物理隔离**：
   - `ratchet.py pair` 的密钥文件放在 `keys/` 而非 `blind/` 下，stdout 也不打印 A/B 对应关系；
   - `pair` 复制产出时自动排除隐藏文件/目录、`__pycache__`、`node_modules` 以及测试答案类文件名（如评测 JSON、评分 JSON 等文件名集合），并对文本中的本机绝对路径做 `<REDACTED>` 脱敏。

## 三、临时目录清理责任

- 工具在目标同级或系统临时目录创建带 `.skill-release-stage-*`、`.<name>.stage-*`、`deploy-preview-*` 前缀的临时工作目录；正常结束与异常捕获路径都会用 `shutil.rmtree` 清理整个外层工作目录（不只删内层）。
- 用户级探针/实验脚本应放在系统临时目录，测试结束后清理，不留在 skill 源码树内。
