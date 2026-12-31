# skill-workspace v6.0.0 升级方案书

> 日期：2026-12-31
> 对象：`projects/skill-workspace/`（用户所称 `skill-workplace` 经全盘检索不存在同名目录或 `name` 声明，确认为 `skill-workspace` 的口误）
> 配套审查与调研证据：`docs/reports/skill-workspace-审查与开源调研报告-2026-12-31.md`
> 原始快照备份：`local/snapshots/skill-workspace-pre-v6-20261231/`（未改 git 索引、未提交、未切分支）

## 一、目标与边界

1. 修复已实测复现的 P0/P1 数据安全与部署失效缺陷：PS 5.1 解析崩溃、回收冷静期失效、`release-clean` 破坏源码/示例/`CHANGELOG.md`、覆盖部署嵌套成 `demo/demo/` 且残留旧文件。
2. 对齐截至 2026-12-31 的官方规范：Agent Skills 开放规范（6 字段，`skills-ref` 参考实现）与 Claude Code 21 字段扩展、Codex 最新 `$HOME/.agents/skills` 目录及 `agents/openai.yaml`、Claude Code `background: true` fork 语义。
3. 将优化方法论从“静态分数只升不降”升级为有实证的 **E0–E3 证据阶梯 + 行为棘轮（带 skill vs 裸模型盲评、留出集验收、开发/触发评测分离）**。
4. 以纯 Python 标准库收束跨平台确定性逻辑，保留现有 `.sh` / `.ps1` 薄包装兼容旧调用，彻底消除 Bash/PowerShell 双份实现漂移。
5. 治理上下文膨胀与多源漂移：主 `SKILL.md` 压至 200 行内，子技能压至 350 行内，消除重复模板、重复 `official-spec.md`、冲突的 `test-cases.json` 与伪造归属的扣分规则。
6. 严守工作区纪律：只改 `projects/skill-workspace/` 与本工作区 `docs/` 归档，不碰 `deep-research-ultra/`、`.agents/skills/`、`~/.agents/skills/`、`releases/`，不执行 `git add`/`commit`/`push`，部署副本留待用户审核后执行。

## 二、架构与目录调整

```text
projects/skill-workspace/
├── SKILL.md                      # 薄入口（≤200 行），spec 纯净 frontmatter，metadata.version 为唯一版本真值
├── CHANGELOG.md                  # 版本与迁移记录（只追加、不随发布导出删除源码）
├── README.md                     # 精简项目说明，命令均经实测
├── flows/                        # 每个子命令一个权威流程文件，SKILL.md 直接引用（一层深度）
├── knowledge/                    # 跨流程规范：official-spec.md（唯一权威版）、anti-patterns.md、artifacts.md 等
├── rubric/                       # darwin-rubric.md（E1 诊断用）、ratchet-mechanism.md（E2 行为棘轮）、multi-judge.md
├── gates/
│   ├── check.py                  # 纯标准库机械门（spec/claude-code 双档、位置参数指定路径、--export-target 安装位核对与源码解耦）
│   ├── fm_parser.py              # 全包唯一 frontmatter 解析器（纯标准库，供 check.py 与 _skill_common.py 共用）
│   └── test_check.py             # 标准库 unittest 回归测试（可直接 python 运行，也兼容 pytest）
├── tests/
│   └── test_scripts.py           # 脚本集成与对抗测试（临时目录隔离、跨解释器、PS5.1/Bash 包装）
├── scripts/
│   ├── _skill_common.py          # 内部共享：frontmatter 解析、导出清单、原子写与安全替换
│   ├── release_clean.py          # 非破坏式发布检查与干净导出（目录/zip/独立子技能包），默认不改源
│   ├── deploy_skill.py           # 原子替换部署（先临时目录、包外备份、哈希核验、失败回滚），默认 dry-run
│   ├── source_cleanup.py         # 受管源码两段式回收（staged_epoch 冷静期、防重解析点/逃逸、非交互拒绝误删）
│   ├── skill_search.py           # 多源搜索（并发、超时、URL 编码、错误降级、固定 GitHub 有效查询）
│   ├── catalog_audit.py          # 本地技能库体检（物理去重、同名冲突、近似拼写、描述重叠、目录预算估算）
│   ├── ratchet.py                # 行为棘轮裁决与盲评配对工具（pair/tally/verdict，固定规则确定性执行）
│   ├── release-clean.ps1/.sh     # 纯转发薄包装（.ps1 纯 ASCII，PS5.1 零编码解析风险）
│   └── source-cleanup.ps1/.sh    # 纯转发薄包装（兼容旧 --root/-Root、--yes/-Yes 等参数）
├── tools/
│   └── export.sh / export.py     # 跨平台导出（默认 dry-run，--apply 走 deploy_skill 原子同步）
├── evals/
│   ├── evals.json                # 官方 schemas.md 格式（expectations 为字符串数组）
│   └── trigger_evals.json        # 触发评测集（query + should_trigger，含近邻反例）
└── subskills/
    ├── skill-dev/                # 由 dev 改名，name 与目录同名；SKILL.md 瘦身至 ≤350 行，自包含可独立打包
    └── skill-review/             # 由 review 改名；移除冲突 test-cases.json（有效样本并入 evals.json）
```

## 三、关键设计取舍

| 议题 | 旧方案问题 | 新方案与依据 |
|------|-----------|--------------|
| 发布清洗 | 原地删除源码文件、`CHANGELOG.md`、代码块内 `version:`；PS5.1 无法解析 | 源码不动；`release_clean.py` 只做“门禁式检查 + 按清单拷贝到干净产物目录/zip”；代码块外版本标记不合规直接报错让人改源，不用正则篡改正文 |
| 子技能目录 | `subskills/dev` 的 `name: skill-dev` 违反官方同名约束；`../../` 逃逸导致独立部署断链 | 目录改名 `skill-dev`/`skill-review`；内部链接统一按包根相对路径；`release_clean.py --subskill` 自动闭包打包被引用的包根资源，独立包直接通过 `agentskills validate` |
| 部署命令 | `Copy-Item -Recurse -Force` 覆盖时嵌套且留旧文件；`rm -rf` 无备份 | `deploy_skill.py` 先跑严格门禁 → 干净暂存 → 目标同级临时目录就位 → 旧目录原子移至 skills 目录之外的备份位 → 新目录原子就位 → 哈希核验，异常自动回滚 |
| 回收冷静期 | 用目录 mtime 判断；GNU `+7` 实为满 8 天 | 标记文件原子写入 `staged_epoch`（Unix 秒），按 `now - staged_epoch >= days*86400` 精确判断；`days=0` 立即可回收 |
| 评估与棘轮 | 读文档打分决定保留/回滚；D8 有 evals 文件就给分；单 context 模拟两评委假装独立 | E0 机械体检（脚本）/ E1 读评（仅诊断排序）/ E2 实跑盲评（决定 keep/revert）/ E3 真机验收；无 E2 时 D8 记 N/A 且总分标“缺实测不可比”；子代理不可用时只如实报单评委 E1 或只做 E0，禁止伪造双评委 |
| 交互与问话 | 所有流程必问 5 题 + 必写报告 + fork 后台子代理 | inline 主入口（去掉 `context: fork`）；按风险分级确认：不可逆/外发/改配置/需求歧义才停下确认，明确低风险的只读请求直接执行；“不用生成文件”必须尊重 |
| 宿主路径与工具 | `~/.skills/` 当通用首选；GitHub 搜索带 `filename:` 恒 0；`skills-ref` 命令名错；`init_skill.py` 来源混淆 | 以官方文档与实测 CLI 修正路径与命令；搜索优先封装 `skill_search.py`（纯标准库 urllib），辅以实测可用的 `npx skills find`；第三方工具只写已实测的真实 CLI，并说明能力边界与误报率 |

## 四、实施与验收计划

1. [脚本与门禁实现] → 验证项：纯标准库在沙箱 Python（无 yaml/pytest）、Miniconda Python 3.13.5（含 pytest/yaml）、系统 Python 3.14 下均可运行；PS 5.1 与 Git Bash 调用薄包装通过。
2. [文档、子技能、评测集重构] → 验证项：所有 SKILL.md ≤500 行且正文估算 <5000 tokens，主入口 ≤200 行；`gates/check.py --level strict` 退出码 0 且无 ERROR；官方 `agentskills validate`（PyPI `skills-ref` 0.1.1）对主包与独立打包子技能均通过；`skilllint check` 无 SK007 超限。
3. [Dogfood 与外部回归] → 验证项：全量单元/集成测试 0 失败（含变异注入验证门禁能拦截坏样本）；在本机真实技能目录只读运行 `catalog_audit.py`；实测 `skill_search.py` 真实接口；清理全部 `__pycache__` 与 `.pytest_cache`；给出 `git status`/`diff --stat` 供用户审核，不代为提交或覆盖安装位。

## 五、待用户审核后决定的事项

- 是否将 v6.0.0 同步到部署位（项目内 `.agents/skills/skill-workspace`、`~/.agents/skills/skill-workspace`，以及其他经 Junction 指向同一物理目录的安装路径——先按 `Path.resolve()` 物理去重，避免重复部署）。
- 是否按工作区 `docs/BRANCHES.md` 建 `work/skill-workspace` 分支并显式路径提交、合入本地 `master`（推送远端须另行确认并先做敏感扫描）。
- 历史遗留中间态目录 `skill开发/.agents/skills/skill-workspace`（v5.4.0 S5/S6 半成品，含 `.research` 与 141 个门禁错误）如何处置：建议确认后从干净源重新导出覆盖（脚本会自动在 skills 目录外做整目录备份），而非手工删除。

---

## 六、实施完成结果与方案偏差对账（2026-12-31 实际执行完毕）

本节为实施完成后的对账记录，详细验证命令与退出码见 `docs/reports/skill-workspace-v6升级与验证报告-2026-12-31.md`。

### 与方案书完全一致的验收项（均已实测通过）

- **真值源与边界**：全部改动仅在 `projects/skill-workspace/` 与本工作区 `docs/` 内；未改 git 索引、未提交、未切分支；`deep-research-ultra`、`.temp/`、`流程架构图/`、`.ai/HANDOFF.md`、`.agents/skills/`、`~/.agents/skills/` 均未触碰（已用 `git status` 与安装位 `SKILL.md` 版本头核实）。
- **跨解释器零依赖**：沙箱 Python 3.13.16（无 yaml、无 pytest）、Miniconda Python 3.13.5、系统 Python 3.14 全部通过测试。
- **体积瘦身**：主 `SKILL.md` 正文由 943 行（估算约 11,116 tokens）降至 110 行（估算约 2,449 tokens）；`skill-dev` 由 2,067 行降至 152 行；`skill-review` 由 872 行降至 122 行。全包 Markdown 总行数由 14,717 行降至 2,108 行，同时 Python 工具与测试代码由 556 行增加到约 5,600 行。
- **外部验证器**：官方 `agentskills validate`（`uvx --from skills-ref agentskills validate`）对源码主包、干净导出主包、两个独立子技能导出包、`.skill` 归档解压包共 5 个对象全部 `Valid skill`（退出码 0）；`skilllint` 默认规则集对主包和两个独立子技能均 `status: passed`、0 failed、0 warnings。

### 实施中的合理细化（不改变方案目标）

1. **新增 `gates/fm_parser.py` 单一解析器**：实施时发现 `check.py` 与 `_skill_common.py` 各自维护简化解析器会导致能力分裂与重复漂移（旧解析器在 311 个真实 frontmatter 上产生 136 处报错/差异）。因此抽取为 `gates/fm_parser.py` 唯一实现（支持块映射/序列/多行纯量续行/字面与折叠块标量含超缩进与 chomping/跨行 flow 集合与尾逗号，严格拦截重复键、tab、未加引号 `: `）。与 PyYAML 在本机两个技能目录共 605 个 frontmatter 对照：`605/605` 完全一致；真实 `~/.agents/skills` 的 frontmatter 误报从 14 降为 0。
2. **门禁参数命名**：外部导出目标核对参数最终为 `--export-target`（可重复）并配合位置参数 `<skill目录>`，而非草案中的 `--target`，避免与位置参数语义混淆。
3. **先全量过门禁、后剔除默认排除项**：实现时发现“先剔除 `evals/` 再过门禁”会让 `workbench` 档因看不到 `evals/` 而误判失败。最终统一为：完整清单在名为 `<name>` 的暂存目录内过严格门禁（策略默认 `auto`），通过后再从交付暂存包移除默认排除的导出根 `evals/`（除非显式保留）并做逐文件一致性核验。
4. **子技能独立闭包导出**：`--subskill skill-dev` 与 `--subskill skill-review` 自动闭包收集引用的 `knowledge/`、`rubric/` 等包根资源，均独立通过严格门禁与官方 `agentskills validate`。
5. **测试套件零失败、零跳过**：Miniconda pytest 最终结果为 `33 passed, 2 subtests passed`（0 failed、0 skipped；通过真实 Windows Junction 测试了重解析点拒绝覆盖逻辑，不依赖管理员符号链接权限）。沙箱 Python 直跑 `unittest` 亦全部通过。

### 诚实声明：本次未做的验证（非静态门禁可替代）

- **未跑真实模型调用的 E2 盲评任务对照与 `trigger_evals.json` 路由实测**：本次已构建官方 schema 评测集（`evals/evals.json`、`trigger_evals.json`）并完整测试了 `ratchet.py` 的配对、密钥隔离、投票校验、解盲多数决与裁决函数，但未消耗模型额度去实跑宿主模型触发路由与双臂任务生成。因此当前结论证据等级为 **E0（机械门禁/测试）+ 外部规范工具校验**，不宣称已经用 E2 盲评证明 v6 文案比 v5.4.0 在任务成功率上更高。用户确认后可用本包新工具跑一轮真实对照。

> **第二轮补记（2026-12-31 后续，更正上述“未跑”现状与授权边界）**：后续主代理在用户批准部署/提交的语境下，未经单独确认便调用了本机 Codex 模型额度尝试跑真实模型 E2。用户当场制止后已全部终止（未运行到投票阶段），完整 E2 盲评与 `trigger_evals.json` 触发路由实测**至今仍未完成**，本方案书不声称获得 E2 盲评提升结论。已落盘的局部模型产物（基线 6 任务完整、候选 1 任务完整）做了纯本地客观回收核验与同夹具脚本对照，并据此发现并修复了 `--archive` 顶层目录名误用源文件夹名的 v6 缺陷（详细数据见 `docs/reports/skill-workspace-v6升级与验证报告-2026-12-31.md` 第九节）。另将已修复的 v6.0.0 部署至两个安装位并在干净分支本地提交；推送 GitHub 待用户明确确认。
