# P15 · 工作区 .gitignore 全局 `docs/` 规则拦截文档入库

| 严重度 | 类别 | 首次事故 | 复发 |
|---|---|---|---|
| 中 | 门禁与流程 | 2026-10-24（潜伏） / 2026-11-06（暴露） | 结构性（新文档目录必踩） |

## 现象

往 `projects/<项目>/docs/` 下新增文档并 `git add` 时被拒：

```
The following paths are ignored by one of your .gitignore files:
projects/agent-memory/docs
hint: Use -f if you really want to add them.
```

更隐蔽的形态：`git add` 整个目录成功但静默跳过 docs 子目录，文档"写了但没入库"，而 README 的"相关文件"清单声称它存在——文档声称与仓库实际脱节。

## 根因

工作区根 `.gitignore` 第 41 行有全局规则 `docs/`（推测为防其他项目的构建产物 docs 进库），对**所有**项目的 docs 目录生效。两条历史线交叠成坑：

- **显式拒显**：`git add` 直接列出被忽略路径时能看见（本次 M2 提交时暴露）；
- **静默漏网**：`git add projects/agent-memory/` 这类父目录级添加会静默跳过 docs/——M0+ 提交 `2cc1c9a`（2026-10-24）声称完成"调研索引"，实际 `docs/research/README.md` 从未入库，潜伏 13 天。

已跟踪文件不受 .gitignore 影响（双轴方案书当年就是 `-f` 入库的），所以只有**新增**文档目录踩坑。

## 解法

1. 新增 `projects/<项目>/docs/` 下文档时**显式强制入库**：

   ```bash
   git add -f "projects/agent-memory/docs/pitfalls/"
   ```

2. **提交后核查跟踪状态**（防静默漏网，比"提交成功"更可信）：

   ```bash
   git ls-files "projects/<项目>/docs/"    # 列出实际入库文件，与磁盘对照
   ```

3. 提交信息里写明用了 `-f`，方便后人理解为何此目录绕过 ignore。

## 适用边界

- **适用**：工作区 monorepo 内一切 `projects/*/docs/` 新增文档入库；任何 README/交接文档声称"相关文件"的核查。
- **不适用**：独立仓库（无全局 `docs/` 规则）；已跟踪文件的修改（不受 ignore 影响）。
- 关联 P10：本坑是"文档声称与仓库实际脱节"的 gitignore 变体——P10 是双份文件各自漂移，本坑是"声称有、库里无"。

## 事故档案

- **2026-10-24**（M0+ 提交 `2cc1c9a`）：`docs/research/README.md` 被 add 父目录时静默跳过，未入库——潜伏。
- **2026-11-06**（M2 提交 `78a0ecd`）：pitfalls 目录 `git add` 被显式拒绝，暴露规则存在；同日发现 research 索引漏网并修复（`add -f` 补入）。
