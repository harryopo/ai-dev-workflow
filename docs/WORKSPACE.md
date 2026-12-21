# 工作区目录架构

> 本文件规定"什么放哪里"。根 README 的目录地图是一页速查，这里是完整规则与 2026-12-09 那次重构的归档记录。

## 一、四区划分

```
skill开发/
├─ .agents/skills/super-frontend-design/   ① 源码区（入库）
├─ projects/<name>/                        ① 源码区（部分入库）
├─ docs/                                   ① 知识区（入库）
├─ local/                                  ② 本机产物区（不入库）
├─ workbench/                              ③ 一次性任务区（不入库）
├─ releases/                               ④ 发布区（不入库，含独立仓库）
├─ deep-research-ultra/                    外部活跃检出（不入库，禁动）
└─ archive/ shared/ research/ scripts/     历史与辅助区（按各自说明）
```

判据只有一条：**这个东西被谁消费、能重建吗**。

- 重建不了、别人要读 → ①入库
- 重建得了一半但只给自己这台机器用 → ②local
- 只为某一次任务存在 → ③workbench
- 要给外部用户装 → ④releases

## 二、各区命名与准入规则

| 区 | 准入 | 命名 | 生命周期 |
|----|------|------|----------|
| `docs/` | 交接文档、决策记录、版本账、复盘、调研报告 | 主题-类型-日期，如 `super-frontend-design-交接文档.md` | 长期，改稿即提交 |
| `docs/reports/` | 调研与审查报告（一次性产出但值得留档） | 同上 | 长期只读 |
| `docs/history/` | 已被取代的残片（保留可追溯性） | 原名 + 残片日期 | 只进不出 |
| `local/snapshots/` | bundle、status、diff 快照 | `<对象>-<日期>.<ext>` | 定期清旧，保留最近一次 |
| `local/temp/` `local/scratch/` | 临时试验、一次性脚本 | 随意 | 可随时删 |
| `local/research/` | 抓取的素材、下载的源码 | 按来源建子目录 | 项目结束即清 |
| `local/trash/` | 删除前的可恢复备份 | 原名 | 30 天后清空 |
| `workbench/<任务>/` | 一次任务的全部输入输出 | 任务名 + 日期 | 任务结束封存，不新增 |
| `workbench/legacy-root/` | 历史上误放在根目录的文件归档 | 保留原名（含无扩展名） | 只进不出，等确认后删 |
| `releases/<name>/` | 对外发布副本 | 与发布仓库同名 | 由发布流程维护 |

## 三、明确不动的路径

- `deep-research-ultra/`：其他 agent 会话的活跃开发检出，自带 `.git`，29 项未提交改动。移动或清理会打断别人的工作。
- `.agents/skills/` 下除 `super-frontend-design` 之外的 294 个第三方 skill：只读引用，不做本地化改造。
- `.sfd-tools/`：**保留在根目录**。它是 `structure_lint.mjs` 的文档化依赖位（`cp -r templates/sfd-tools <仓库根>/.sfd-tools`），移到 `local/` 会让文档里的安装命令失真。已 gitignore。
- `.mimosa/`：门禁运行时，同样保留原位。

## 四、2026-12-09 重构归档

从根目录移出的全部条目（原位置 → 新位置）：

| 原位置 | 新位置 | 理由 |
|--------|--------|------|
| `.temp/`（269 文件，12.8MB） | `local/temp/` | 运行产物 |
| `.research/`（48MB） | `local/research/` | 调研素材 |
| `.trash/` | `local/trash/` | 回收站 |
| `.scratch/` | `local/scratch/` | 草稿 |
| `.screenshots/`（空） | `local/screenshots/` | 截图位 |
| `.sfd-dogfood/` | `local/sfd-dogfood/` | 自测产物 |
| `.temp_context7/`（186 文件） | `local/legacy-temp-context7/` | 历史工具临时目录 |
| `.temp_mattpocock/`（120 文件） | `local/legacy-temp-mattpocock/` | 历史工具临时目录 |
| `.sfd-release/` | `releases/sfd-release/` | 发布区归位（仓库与 remote 不变） |
| `2026-11-02/` | `workbench/2026-11-02/` | 一次性任务 |
| `近红外灯落地页-测试任务-20261118/`（5.7MB） | `workbench/近红外灯落地页-测试任务-20261118/` | 一次性验收任务 |
| `TAskill/` | `workbench/TAskill/` | 一次性任务 |
| `super-frontend-design-发布包/`（193 文件） | `workbench/legacy-root/super-frontend-design-发布包/` | 与 `releases/` 内容重复，先归档不删 |
| `desktop` `mobile` `miniapp` `web`（4 个无扩展名、2026-06-18 遗留） | `workbench/legacy-root/` | 误提交的配置与构建缓存，归档待确认删除 |
| `全局skill清理报告v2-重复与落后专项.md` `视觉辅助方案调研报告.md` `luma-mcp优化方案.md` | `docs/reports/` | 报告归位 |
| `version-log.md`（12 行残片，仅 v2.23.3） | `docs/history/version-log-残片-20261118.md` | 版本账已迁至 `dev-docs/CHANGELOG.md`，残片留档 |
| `SKILL.md`（0 字节，根目录） | 已删除 | 空文件，零引用 |

`.gitignore` 同步重写为七段：通用 → 规范与工具运行时 → 本机产物 → 一次性任务与发布 → 不入库目录 → 局部排除 → **白名单（必须最后）**。其中 `docs/` 由"忽略"改为"入库"（此前 37 个文档全部游离于版本控制之外）。

## 五、新文件该放哪（决策顺序）

1. 是给外部安装的吗 → `releases/`
2. 是某个 skill 的源码吗 → 该 skill 的开发位（只有 `super-frontend-design` 入库）
3. 是给人读的结论吗 → `docs/`（报告类进 `docs/reports/`）
4. 只为这次任务存在吗 → `workbench/<任务名>/`
5. 只是本机缓存/试验吗 → `local/<分类>/`
6. 都不确定 → 先放 `local/scratch/`，任务结束再决定，不要放根目录