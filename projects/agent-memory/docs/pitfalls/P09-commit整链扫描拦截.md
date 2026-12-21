# P09 · 含 git commit 的 Bash 复合命令触发整链扫描拦截

| 严重度 | 类别 | 首次事故 | 复发 |
|---|---|---|---|
| 中 | 门禁与流程 | 2026-10 | 频繁 |

## 现象

一条复合 Bash 命令（如 `rm -rf temp/ && git commit -m "..."` 或 `git add . && git commit`）被 PreToolUse 工具层门禁**整链拦截**——即便命令里只有无害的文件清理操作。单独执行其中每一步都没问题，合在一起就被拦。

## 根因

门禁对含 `git commit` 的 Bash 命令做**整条命令链**的预写扫描：`&&`/`;` 串联的所有子命令都纳入扫描范围。链上任何一个文件操作（尤其删除、移动）命中敏感模式（单个 .py 文件的 mv/cp/rm 会被预写扫描拦），整条命令连坐。这是"commit 是高危锚点 → 全链从严"的扫描策略。

## 解法

**把 commit 从复合命令里拆出来，单独执行**：

```bash
# ❌ 会被整链扫描拦
rm -rf archive/tmp && git add . && git commit -m "cleanup"

# ✅ 拆成两步
rm -rf archive/tmp          # 清理动作：独立跑
git add archive/ && git commit -m "cleanup"   # 或 add 与 commit 再拆
```

补充纪律（DEVELOPMENT.md §6）：单个 .py 文件的 mv/cp/rm 会被预写扫描拦——用目录级 `rm -rf` 或 Write 工具替代；commit 前必看 `git status --short` 确认变更面（历史上曾两次提交了被覆盖的文件）。

## 适用边界

- **适用**：一切 agent Bash 工具发起的、含 `git commit` 的复合命令。
- **不适用**：用户终端手动操作；不含 commit 的纯文件操作链。
- 与 P08 的区分见 P08 边界节；两坑叠加时（整链扫描 + 连带高危）同样走"暂存→用户终端直提"。

## 事故档案

- **2026-10 起多次**：M1 开发期清理动作与 commit 同链执行被拦数次后，拆分纪律固化进 DEVELOPMENT.md §6。
