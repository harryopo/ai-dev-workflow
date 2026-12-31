# 受管源码生命周期：两段式回收，冷静期只认 `staged_epoch`

为解决“调研时临时克隆一堆开源仓库，事后占满磁盘又不敢删”的问题，工作台用 `scripts/source_cleanup.py`（及等价薄包装）管理**受管源码根目录**（默认 `.cache/sources`）。

## 一、安全模型与铁律

1. **状态机单向流转**：`in-use` ->（`release` 仅改标记）-> `releasable` ->（`auto` 或 `stage` 移动到 `.trash/`）-> `staged` ->（`purge --yes` 且满冷静期才永久删除）。
   - **没有跳过 `.trash` 直接永久删除的命令**。
2. **冷静期按入暂存时间计算**：进入 `.trash` 时写入整数秒 `staged_epoch`，`purge` 判定 `now_epoch - staged_epoch >= older_than * 86400`（`--older-than` 默认 7 天）。绝不用目录 `LastWriteTime`（旧版因此差点误删刚暂存 1 秒的目录；历史标记缺 `staged_epoch` 时回退标记文件自身 mtime）。
3. **只动合法受管目录**：
   - `auto` 只移动标记有效且 `status=releasable` 的目录，绝不移动 `in-use` 或无标记目录。
   - `purge` 只检查 `<root>/.trash/` 下带合法标记且 `status=staged` 的直接子目录；`.trash` 里无标记或状态非法的目录只提示不动。
   - 永久删除必须先 `purge --dry-run`（默认行为）预览确认，再加 `--yes` 执行；删除前先统计字节数再删除（修复旧脚本先删后统计导致释放恒 0 的问题）。
4. **路径护栏**：
   - `--root` 经过 `resolve()` 规范化后，拒绝为盘符/文件系统根、用户主目录、当前工作目录本身、git 仓库根（含 `.git`）或含 `SKILL.md` 的 skill 根。
   - 目标名拒绝 `.`、`..`、路径分隔符、隐藏目录、Windows 保留设备名（如 `CON`、`NUL`、`COM1`）与超长名称；不跟随符号链接/Junction。

## 二、日常使用命令

```bash
# 查看受管目录与暂存区占用（只读）
python -B scripts/source_cleanup.py list --root .cache/sources

# 克隆开源仓库到受管目录（浅克隆 --depth 1，自动写入受管标记，初始 status=in-use）
python -B scripts/source_cleanup.py clone --url https://github.com/example/repo.git --root .cache/sources --skill my-skill --purpose review

# 把手动下载放在受管根下的已有目录登记为受管工作区（需给目录名与来源 URL）
python -B scripts/source_cleanup.py register --name my-download --url https://example.com/src --root .cache/sources --skill my-skill

# 用完标记可释放：只把状态改为 releasable，不移动文件
python -B scripts/source_cleanup.py release <工作区名> --root .cache/sources
# 批量 release 必须带 --skill 限定范围，防止误标全部源码：
python -B scripts/source_cleanup.py release --skill my-skill --root .cache/sources

# 把 releasable 的工作区移入 .trash 暂存区（记录 staged_epoch，开始冷静期）
python -B scripts/source_cleanup.py auto --root .cache/sources
# 或者显式移动指定工作区（in-use 在非交互环境需显式 --yes；批量 stage all 默认只收 releasable）：
python -B scripts/source_cleanup.py stage <工作区名|all> --root .cache/sources

# 预览永久清理（默认 dry-run，不会真删）
python -B scripts/source_cleanup.py purge --root .cache/sources
python -B scripts/source_cleanup.py purge --root .cache/sources --older-than 7 --dry-run --json

# 恢复误移入暂存区的目录（原名恢复，若目标已存在同名则拒绝覆盖）
python -B scripts/source_cleanup.py restore <.trash内的暂存目录名> --root .cache/sources
```

### 薄包装脚本

- PowerShell（纯 ASCII，PS 5.1 / PS 7 均可直接跑，保留旧参数名）：
  `.\scripts\source-cleanup.ps1 -Command list -Root .cache/sources`
  `.\scripts\source-cleanup.ps1 -Command purge -Root .cache/sources -DryRun`
- Bash：`sh scripts/source-cleanup.sh list --root .cache/sources`

## 三、误删防护的边界说明

- 工具只管理 `--root` 指定的**专用源码暂存根**（如 `.cache/sources`）下的直接子目录；不要把用户的正式项目工作区、代码主目录或 skills 安装目录登记进来。
- 非交互环境（CI、管道、无 TTY 子进程）遇到 `status=in-use` 需要确认的移动请求时，不加 `--yes` 会直接报错退出，绝不阻塞在 `input()` 上。
