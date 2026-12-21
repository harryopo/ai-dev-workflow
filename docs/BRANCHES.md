# 分支与提交流程

> 本文件是 `<工作区>` 仓库的**分支事实账**。日期锚点：2026-12-09。
> 与代码冲突时以 `git log` / `git branch -vv` 的实测为准，本文件只解释"为什么这样分"和"下一步怎么走"。

## 一、三条线

| 线 | 分支 / 位置 | 用途 | 允许直接提交吗 |
|----|------------|------|----------------|
| 稳定线 | `master` | 已验收的成果，永远可交付 | 只接受 `work/*` 的合并（`--no-ff`）与 `docs/repo` 类整理提交 |
| 工作线 | `work/sfd`、`work/memory` | 分支线并行开发，互不阻塞 | 是，日常提交都落这里 |
| 发布线 | `releases/sfd-release/super-frontend-design`（独立仓库，分支 `main`，origin = 专仓 `harryopo/super-frontend-design`） | 对外发布副本 | 只从稳定线的版本点同步过去，不在发布仓库里改源码 |

历史线 `agent-memory` 已随 2026-12-21 隐私重写移除：分叉开发过程记录在 `projects/agent-memory/` 文档中，旧分支与旧历史对象已随压平清除。

## 二、现状（2026-12-21 隐私重写后）

**2026-12-21 隐私重写**：master 历史压平为干净单提交（含 44 处泄露修复），force push 覆盖远程——旧历史（含真实邮箱/本机路径）从分支历史移除。详见 §七。

本地分支：

| 分支 | 状态 |
|------|------|
| `master` | 干净单提交（`git log -1` 可查），与 origin 同步（force push 后）；tag `sfd-v2.29.0` 重打其上 |
| `agent-memory` / `work/sfd` / `work/memory` | 已删除（指向旧历史对象）；将来需要工作线时从新 master 重建起点 |

远程分支（`origin` = `git@github.com:harryopo/ai-dev-workflow.git`）：

| 远程分支 | 状态 |
|----------|------|
| `origin/master` | force push 覆盖为干净单提交（与本地一致） |
| `agent-memory` / `skill-workbench` / `skill-dev-workbench` / `super-frontend-design` | 已删除（前三个早已定性可删；sfd 分支已被专仓 `harryopo/super-frontend-design` 取代） |
| `origin/gh-pages` | **保留**，2026-12-21 泄露核查零命中 |

本地 tag：

| tag | 状态 |
|-----|------|
| `sfd-v2.19.0` / `sfd-v2.28.0` | 已删除（指向旧历史对象；版本史在 `dev-docs/CHANGELOG.md`） |
| `sfd-v2.29.0` | 重打于重写后的单提交（版本锚点） |

## 三、一次改动的标准动作

```powershell
# 0 先看自己在哪、有没有脏东西
git status --short
git branch --show-current

# 1 切到对应工作线（没有就建）
git switch work/sfd          # 或 work/memory

# 2 改完，显式路径暂存（禁止 git add -A，工作区多项目共存）
git add .agents/skills/super-frontend-design/README.md
git add -u .agents/skills/super-frontend-design/

# 3 单独一条命令提交（含 commit 的命令会被门禁整体拦，staging 不能和 commit 同条）
git commit -m "feat(sfd): ..." -m "正文：为什么改、影响面、验收方式"

# 4 验收
python .agents/skills/super-frontend-design/scripts/audit_integrity.py
python .agents/skills/super-frontend-design/scripts/gates_all.py <产物路径>

# 5 并回稳定线（先本地验证，再合并，合并后复跑门禁）
git switch master
git merge --no-ff work/sfd -m "merge: work/sfd 并入 master（<主题>）"
```

## 四、提交信息规范

`<type>(<scope>): <一句话结论>`

- `type`：`feat` 新增能力 / `fix` 修缺陷 / `docs` 纯文档 / `chore` 结构与配置 / `refactor` 不改行为 / `test` 测试 / `merge` 合并提交
- `scope`：`sfd`（super-frontend-design）、`memory`（super-memory 与 agent-memory）、`repo`（工作区级）、`docs`（文档）
- 正文写三件事：**为什么改**、**影响面（哪些文件/口径变了）**、**怎么验收（跑了什么、结果如何）**
- 一个提交只做一件事；结构性搬运（移动/改名）与内容改动分开提交，便于回滚

## 五、发布流程（2026-12-21 更新：发布仓已改指专仓）

1. 稳定线打 tag：`git tag -a sfd-v<version> <commit> -m "<一句说明>"`
2. 同步到发布仓库（分支 `main`）：

```powershell
# 发布仓库路径固定，改动它等于改对外产物
cd releases\sfd-release\super-frontend-design
git status                      # 必须干净
git log --oneline -3
# 从开发位同步内容（镜像时 /XD dev-docs .mimosa，务必含 .git；开源形态不带 version 字段），同步后单独提交
# 发布仓 remote：origin = git@github.com:harryopo/super-frontend-design.git（专仓）；ai-dev-workflow（旧 remote）仅备查
```

3. 三处部署位同步：`~/.zcode/skills/super-frontend-design`、`~/.agents/skills/super-frontend-design`（同一物理位，Junction），另含 TeleAgent 桌面端全局 skills 目录；同步后核对 frontmatter 形态（开发位 `version:` / TeleAgent 位 `metadata.version`）与文件哈希一致。
4. 发布仓对外 push（专仓 main / 旧仓分支）属对外动作，先经用户确认。

## 六、2026-12-21 已执行的远端动作（隐私重写批次，经用户两次明确确认）

```powershell
# 历史压平后 force push 覆盖远程 master（无共同祖先，必须 --force）
git push --force origin master
git push origin sfd-v2.29.0     # 重打后的版本锚点 tag

# 删除旧分支（旧历史引用）
git push origin --delete agent-memory
git push origin --delete skill-workbench
git push origin --delete skill-dev-workbench
git push origin --delete super-frontend-design
# gh-pages 保留（零泄露核查通过）
```

旧历史对象处置：本地 reflog expire + gc 物理清除；GitHub 侧旧提交对象短期可经 SHA 访问（dangling），彻底清除需联系 GitHub Support 申请 GC——如实登记，见记录文档。

## 七、事故记录（防重踏覆辙）

- **2026-12-21 发布仓历史丢失**：镜像命令 `/XD` 漏排 `.git`，`robocopy /MIR` 物理删除了发布仓的 `.git` 目录（该历史仅存本地，无法从远端恢复；工作树内容无损）。处置：`git init` 重建 + 干净单提交 `56376a5` 作为开源起点。**教训已写入 README 第六节第 2 条：镜像必须排 `.git`。**
- **2026-12-21 隐私重写（用户授权的破坏性动作，成功执行）**：修复已跟踪文件 44 处泄露（真实 Git 邮箱 4 处→`<你的邮箱>`；本机绝对路径/用户名→`~`/`<工作区>` 占位；update_nav.py 的硬编码路径改 `__file__` 相对推导，语法验证通过）→ master 历史压平为单提交（orphan 重建，树一致性 diff 验证）→ force push 覆盖远程 → 删旧分支与旧 tag → 本地 gc 物理清除。执行前建 `backup/pre-rewrite` 保险引用，验证远程成功后移除。GitHub 侧 dangling 残留如实登记（见记录文档）。

> AI生成
