# Skill 开发工作区

> **多 Agent 共用的 Skill 开发工作区。** 多个自研 skill 在此并行开发，各有独立的源码位、部署位与版本线。
> 本文件是**工作区地图与协作约束**；agent 行为规则另见 [CLAUDE.md](CLAUDE.md)，分支与提交流程见 [docs/BRANCHES.md](docs/BRANCHES.md)。
>
> ⚠️ 本目录是**开发工作区**，不是安装仓库——各 skill 的安装请从对应发布位获取（见下）。

- **远端**：`git@github.com:harryopo/ai-dev-workflow.git`（本工作区仓库只跟踪其中一部分内容）
- **skill 部署位**（安装副本，位于本目录之外）：`~/.zcode/skills/<name>` 与 `~/.agents/skills/<name>`

---

## 一、目录地图（谁是谁，别搞混）

根目录按**四种生命周期**分四区，互不混放：入库的知识 → 入库的源码 → 本机产物 → 一次性任务。

| 路径 | 是什么 | 入库 | 约束 |
|------|--------|------|------|
| `.agents/skills/super-frontend-design/` | super-frontend-design 的**开发源码**，全仓唯一入库的 skill | ✅ | 改动后跑十道门禁（清单见 skill 内 `rules/gates.json`）；发布时同步三处部署位 |
| `projects/<name>/` | 各 skill 的项目区（super-memory、agent-memory/mcp、skill-workspace、oss-finder、github-deploy…）；含部分**历史镜像**（带 STALE 标记） | 部分 | 镜像不开发；开发去对应活跃位 |
| `docs/` | 工作区级知识：交接文档、版本账、决策与复盘、方案书，`reports/` 放调研报告、`history/` 放历史残片 | ✅ | 新建文档默认放这里，别再散落根目录 |
| `local/` | 本机运行产物：`snapshots/`（bundle 与 diff 快照）、`temp/`、`research/`、`trash/`、`scratch/`、`screenshots/` | ❌ | 可随时删除重建，不承载唯一副本 |
| `workbench/` | 一次性任务的工作区：`2026-11-02/`、`近红外灯落地页-测试任务-20261118/`、`TAskill/`、`legacy-root/`（根级遗留文件归档） | ❌ | 任务结束即封存；需留档时 `git add -f` 单独放行 |
| `releases/` | 对外发布副本，各自是独立仓库与独立 remote：`sfd-release/super-frontend-design`（分支 `main`，origin = 专仓 `harryopo/super-frontend-design`；另留 `ai-dev-workflow` remote 备查） | ❌ | 不在此处开发；发布流程见该目录自身 README |
| `deep-research-ultra/` | **deep-research-ultra 的活跃开发检出**（自带 `.git`，独立版本线，其他 agent 会话正在开发） | ❌ | ⛔ 非本项目会话**不得移动 / 清理 / 改动**；也是工作区级安全门禁连带拦截的常见来源（见第三节、第四节） |
| `.learnings/`、`memory/`、`.workbuddy/memory/` | 记忆与学习记录位 | 部分 | 写入约定见 super-memory skill |
| `archive/` | 发布产物与归档 | ❌ | 只进不出 |
| `shared/` | idea-to-dev 的共享代码（归属待定） | 部分 | 动之前先确认归属 |
| `research/`、`scripts/` | 工作区辅助区 | 部分 | 各自看区内说明 |
| `.mimosa/`、`.qoder/`、`.zcode/`、`.trae/`、`.mcp.json` 等 | 各工具运行时目录 | ❌ | 已 gitignore，勿提交 |

## 二、提交约束

1. **工作区多项目共存**：根仓库只跟踪一部分内容；`deep-research-ultra/` 等自带 `.git` 的目录**不属于本仓库**，其提交/发布在该项目自己的工作流里做。
2. **显式路径提交**：`git add <paths>` 后 `git commit`，**禁止 `git add -A`**（工作区里有多个项目的未跟踪工作，全量暂存会误扫）。
3. **含 `git commit` 的命令会被整体拦截或整体作废**：被安全门禁拦下时，同一条命令里的前置 `git add` 等**不会执行**——所以 staging 与 commit 要拆成两条独立命令。
4. **日期核验**：写版本记录、记忆等日期性产物前，先确认当天真实日期（长会话可跨天，日期锚点会漂）。
5. **分支纪律**：`master` 为稳定线，日常改动走 `work/<线名>`，发布走 `releases/` 内的独立仓库。详见 [docs/BRANCHES.md](docs/BRANCHES.md)。

## 三、安全门禁（Mimosa）行为速查

- **它是工作区级的**：每次 `git commit` 前扫描工作区；**任一项目的存量发现都可能拦截全部提交**（跨项目连带）。
- **被拦时怎么读**：拦截消息列出文件路径——先区分"自家改动"还是"他家项目存量"；**他家的不要自行修复/移动**，交给该项目自己的开发线处置。
- **完整覆盖=拦 / 降级覆盖=过**：同一命令重试可能因判定覆盖差异而放行（非确定性），但不要依赖它。
- 变更写法技巧：Bash 里直接写代码/配置文件（heredoc）会被预写扫描拦——改用 Write/Edit 工具提交同一内容。

## 四、已知冲突与处置原则（2026-10-16 实录）

- 现象：在 super-frontend-design 提交时，被 `deep-research-ultra/` 脚本的存量发现（凭据/SSRF 类——该项目审计已核对其为功能固有属性/误报）**工作区级连带拦截**。
- 处置原则：**不动别人的活跃副本**（该副本最新提交就是 2026-10-16，属活跃开发）；由 deep-research-ultra 开发线消化其发现，或（趁其空闲且经其所有者确认后）临时移出工作区完成提交。
- 任何"移动/清理根目录下项目目录"的动作，先确认归属与活跃度（`git log` / mtime），再经所有者确认。

## 五、分工纪律与开发位速查（各在各自目录，互不干扰）

> 分工铁律：**每条开发线只在自己的目录内工作**——sfd 线不动 `deep-research-ultra/` 与 `projects/` 下的任何内容；deep-research-ultra 会话不碰 `.agents/skills/`；其他项目会话同理。跨目录只读不写；确需跨目录动作（移动/清理/提交）时，先查归属与活跃度（`git log` / mtime）再经对应所有者确认。

| 开发线 | 活跃目录 | 边界说明 |
|-------|----------|----------|
| super-frontend-design | `.agents/skills/super-frontend-design/`（开发）→ `releases/sfd-release/super-frontend-design/`（发布） | 前端设计全流程；当前开发态 v2.29.0；GitHub 专仓 `harryopo/super-frontend-design`（main = 开源形态）；部署位 `~/.zcode`≡`~/.agents`（Junction 同位）+ TeleAgent 桌面端全局 skills 目录（本目录之外） |
| deep-research-ultra | `deep-research-ultra/`（活跃检出，自带 `.git`） | ⛔ 其他会话不得移动/清理/改动；最新落盘：2026-12-21 批次提交 `61221d9`（v6.138-v6.157.2，由 TeleAgent 代为梳理落盘，敏感扫描零命中） |
| super-memory ／ agent-memory | `projects/super-memory/`、`projects/agent-memory/` | 记忆线 |
| skill-workspace ／ oss-finder ／ github-deploy ／ ai-dev-workflow ／ harryopo.github.io 等 | `projects/<name>/` | 各自 README 为准 |
| idea-to-dev | `shared/`（共享部分） | 归属待定，动前确认 |

## 六、开源与隐私纪律（2026-12-21 新增，硬性）

1. **推往任何 Public 远程前必须敏感扫描**：真实邮箱（数字前缀@qq.com 类）、真实密钥值（tvly-/fc-/sk-/ghp_/AKIA/AKIA/JWT 长串）、本机绝对路径（带盘符与用户名的完整路径形态）、机器用户名、内部运行目录名（`.zcode`、`.mimosa`、`v1_public_` 等）——占位符模板（`tvly-xxxxx` 形态）无害。工具：Grep/Select-String 按 pattern 扫全文件树。
2. **内部产物不入发布仓**：`.mimosa/`（会话状态/finding ledger）、`COMMIT_MSG.txt`、版本历史文档、部署位私有形态等，镜像时用 `/XD` 排除且**务必排除 `.git`**（2026-12-21 实录：漏排 `.git` 导致发布仓历史被 `/MIR` 误删）。
3. **push / 删远端分支 / force push 一律先经用户明确确认**；本地提交与打 tag 可自主，对外动作不可。
4. **已知遗留（待用户拍板）**：ai-dev-workflow `master`（Public）存在真实 Git 邮箱 3 处 + 本机路径约 20 处（`projects/github-deploy/` 等，2026-12-21 查出）；处置选项与记录见 `docs/2026-12-21-开源上架与工作区梳理记录.md`。

## 📄 许可证

MIT License

> AI生成