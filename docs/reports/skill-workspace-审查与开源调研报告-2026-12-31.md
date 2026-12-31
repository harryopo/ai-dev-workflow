# skill-workspace 代码审查与开源/前沿调研报告

> 日期：2026-12-31
> 审查对象：`projects/skill-workspace/`（git 跟踪的唯一真值源；审查基线工作树干净，42 个文件）
> 名称核实：全盘目录与 `SKILL.md` 的 `name:` 字段检索均无 `skill-workplace`，确认为 `skill-workspace`（口误 workplace/workspace）。
> 原始快照：`local/snapshots/skill-workspace-pre-v6-20261231/`
> 审查方法：静态通读 + 隔离临时目录最小复现 + 官方文档原文核验 + 外部官方工具（`skills-ref`、`skilllint`）实跑 + GitHub API/PyPI 实测。

---

## 一、结论先行

**Verdict：`blocked`（不可按现状发布或覆盖部署）。**

`skill-workspace` 选题有价值（覆盖 Skill 搜索、安装、安全审查、开发、优化、部署、回收全生命周期），且作者已经意识到“薄入口”“路径变量不可依赖”“评分不能混用”等关键问题；但截至本次审查，它处于 **“文档宣言先进、实现与口径严重分裂、核心脚本存在数据安全与部署失效缺陷”** 的状态：

1. **P0/P1 脚本缺陷（全部已在隔离环境实测复现）**：
   - `release-clean.ps1` 在 Windows PowerShell 5.1 下**语法解析直接崩溃**（退出码 1，零功能可用）。
   - `source-cleanup.ps1` 冷静期判断用错时间基准，**刚移入暂存区 1 秒的旧目录可被立即永久删除**。
   - `release-clean.sh` 全文正则删行，**破坏代码围栏内示例与 YAML 父子结构**；而 `.ps1` 的对应正则又**删不掉正常的 `version: 5.4.0`**。
   - 覆盖部署按文档执行 `Copy-Item -Recurse -Force` 会生成 **`demo/demo/SKILL.md` 双层嵌套**，旧 `SKILL.md` 和旧垃圾文件原样残留——**第一次部署成功，第二次升级部署即失效**。
2. **门禁不可信**：自带 `gates/check.py --level strict` 当前基线即报 **27 个 ERROR、19 个 WARN**（退出码 1）；同时存在多处假绿（ASCII `>= B` 绕过安全字母检查、JSON 版本漂移漏检、`10 维度` 混用漏检、正文伪造 `size-budget` 可通过）与结构性死结（开发态强制比对安装位，源码每改一行就报 `copies` 漂移）。`gates/test_check.py` 只覆盖 10 类检查中的极小子集辅助函数。
3. **规范与平台知识多处错误**：把 `.agents/skills` 写成 Claude Code 全局目录、把项目级 `.trae/skills` 写成全局、把非官方 `~/.skills/` 当通用首选安装位（装进去宿主根本扫不到）；Codex 官方用户目录已迁至 `$HOME/.agents/skills`；GitHub 搜索命令 `q=kw+filename:SKILL.md` 实测恒返回 `total_count=0`；引用的官方仓库 `anthropics/agent-skills` 实测 404；官方参考库可执行文件实为 `agentskills` 而非文档写的 `skills-ref`。
4. **评估与优化体系根基层面自相矛盾且落后于 2026 最新实证**：
   - D1 要求 `version` 字段，清洗规则和门禁又删掉 `version`；主流程强制“安全审查 6 步”，主评测集却断言“必须执行 4 步协议”。
   - 自带 `test-cases.json` 仍断言输出“10 维度评分表”，与 `evals.json` 的 D1-D9 冲突。
   - 当前棘轮核心是“读文档/综合打分只升不降”。但 NVIDIA ACES（arXiv:2608.20614 §6.7）实测静态结构分与实测 Skill Lift 的 Spearman ρ = **-0.0181**（95% CI [-0.2667, 0.2327]），LLM 读评分 ρ = **-0.0266**（95% CI [-0.2745, 0.2247]），均与零无统计差异。连本包借鉴的 `darwin-skill` 原作者也已升级到 **3.0.3 行为棘轮**（读评只用于诊断排序，去留由盲评实跑产出 + 留出集 + 裸模型基线决定）。
   - `multi-judge.md` 把“不同评委只评不同维度子集”的分数拿来求总分平均/中位数；子代理不可用时用**同一 context 模拟两个评委人设再算平均分 7.25** 并宣称“独立共识”，直接违反自己的 AP-01。

---

## 二、副本与真值源盘点（防改错目录）

| 路径 | 文件数 | 状态与关系 | 处置建议 |
|------|--------|-----------|----------|
| `projects/skill-workspace/` | 42 | **唯一真值源**（`.gitattributes` 首行声明）；被根仓库 git 跟踪；与 `~/.agents/skills/skill-workspace` 全部文件 SHA256 一致；无 `version` 字段（`evals.json` 仍写 `5.3.1`） | 本次升级只改这里 |
| `~/.agents/skills/skill-workspace/` | 42 | 与 `projects/` 当前内容哈希完全一致；经 Junction 指向同一物理位置的 `skills` 安装路径 亦指向同内容部署位（需按 `Path.resolve()` 物理去重） | 用户审核确认后再用新 `deploy_skill.py` 同步 |
| `<工作区>/.agents/skills/skill-workspace/` | 58 | **中途未导出的 S5/S6 重构残留**：`version: 5.4.0`，含 `.research/` 临时脚本与 commit 笔记、无 `release-clean.*`；自身门禁报 141 个 ERROR（历史 `gate-latest.txt` 即如此）；不在 git 跟踪内 | 不手工删；待用户确认后用新部署脚本覆盖（自动在 skills 目录外备份） |
| `<工作区>/.trae/skills/skill-workspace/` | 32 | 2026-06-26 旧版 `5.1.0` | 历史部署残留，留待用户决定是否清理 |

---

## 三、确认缺陷清单（按严重度排序；全部附最小证据）

### A. 数据安全与部署破坏（P0 / P1）

#### [P0/P1-1] `release-clean.ps1` 在 Windows PowerShell 5.1 下无法解析 — `scripts/release-clean.ps1:109-118`
- **现象**：Windows PowerShell `5.1.26100.9818` 执行 `-File release-clean.ps1 -Path <测试目录>` 直接返回退出码 `1`，报 `TerminatorExpectedAtEndOfString` / `Missing closing ')'`。
- **根因**：`.ps1` 保存为 **UTF-8 无 BOM** 且含大量中文字符串。PS 5.1 对无 BOM 脚本按系统 ANSI（中文 Windows 为 CP936/GBK）解码，部分 UTF-8 字节序列落入 GBK 双字节字符后吞掉后续引号或产生破坏语法的字节（报错信息里可见乱码 `銆?`）。PowerShell 7 默认按 UTF-8 读取所以正常，造成“在 PS7 测过 = 在 PS5.1 能用”的假象（脚本头与 SKILL.md 却明确声明支持 PS 5.1 并调用 `powershell`）。
- **连带问题**：`source-cleanup.ps1` 在 PS 5.1 下调用后，把 `.skill-workspace-source` 重写为 **UTF-8 带 BOM + CRLF**（实测字节开头 `b'\xef\xbb\xbfmarker=skill-workspace-source\r\n...'`）。首行 BOM 会让按行首匹配的解析器读不到 `marker` 键，混合编码/换行使跨语言解析脆弱。
- **修复与验收**：核心逻辑迁到纯 Python 标准库脚本，`.ps1` 改为**纯 ASCII 薄转发包装**；验收要求 PS 5.1 与 PS 7 实跑退出码 0 且标记文件始终 UTF-8 无 BOM + LF。

#### [P1-2] 源码回收冷静期可被绕过，刚暂存条目被立即列为永久删除 — `scripts/source-cleanup.ps1:275-278`
- **证据（实测复现）**：在临时目录创建受管工作区并写入合法 marker，将目录 `LastWriteTime` 设为 30 天前（模拟长期未改动的仓库源码），`status=releasable`；先执行 `auto`（rc=0，移入 `.trash`），紧接着执行 `purge -DryRun`。输出立即列出该项：**“以下条目将被永久删除（已在暂存区超过 7 天）”**。若带 `-Yes` 即当场物理删除。
- **根因**：`Invoke-Purge` 用 `$_.LastWriteTime -lt $cutoff` 判断冷静期。写入已存在文件的内容不会改变父目录的 mtime，同盘 `Move-Item` 也不刷新目录 mtime；脚本在第 192 行精心写入的 `staged_at` 字段在 `Invoke-Purge` 中**从未被读取**。
- **Bash 端同型隐患与边界不一致**：`source-cleanup.sh:290-294` 用 `find ... -mtime +${RETENTION}` 同样依赖目录 mtime（仅因 GNU `sed -i.bak` 恰好通过创建临时文件重命名顺带刷新了目录 mtime 才未立刻暴露，属于偶然副作用）；且 GNU find `-mtime +7` 对天数向下取整后严格大于，**实际满 8 天才命中**，与 `.ps1` 的“满 7 天（`< now-7d`）”不一致。
- **修复与验收**：stage 时在 marker 内写入整数 `staged_epoch`（Unix 秒）并原子写文件；purge 只认 `staged_epoch`（旧标记缺该字段时回退 marker 文件自身的 mtime，不用目录 mtime），统一条件 `(now_epoch - staged_epoch) >= days * 86400`。测试覆盖：旧 mtime 目录刚暂存后 `days=7` 不可删；`days=0` 立即可删；临界秒两侧边界准确。

#### [P1-3] `release-clean.sh` 破坏代码示例与 YAML；`.ps1` 版本剥离正则失效 — `scripts/release-clean.sh:128-159`、`scripts/release-clean.ps1:99-102`
- **`.sh` 实测复现**：对含以下内容的临时包执行 `--apply`：
  - `SKILL.md` 代码围栏示例 ` ```yaml\nversion: 1.2.3\n``` ` 被删成空代码块。
  - `guide.md` 中 `version:\n  nested: keep-me` 被删成只剩 `  nested: keep-me`（非法 YAML，父键丢失）；正文里的 `version: 2.0.0` 也被无差别删除。根因：`sed -E '/^version:[[:space:]]*/d'` 不区分 frontmatter 与正文/代码块，且不排除教学说明文件。
- **`.ps1` 相反方向失效**：正则为 `(?m)^version:\s*\r?\n`（PS7 dry-run 实测）：正常带值的 `version: 5.4.0` 后面不是换行而是数字，因此**完全不匹配、剥不掉**；只有空值 `version:` 才匹配，而 `\s*` 在 .NET 中匹配换行，若下一行有缩进还会跨行吞掉下一行缩进。
- **修复与验收**：废弃对正文做正则删除式“清洗”。版本真值统一放 `metadata.version`（字符串）；发布清洗改为**非破坏式构建**：源码只读，复制时按明确清单排除开发产物与记忆文件；`--check` 发现 `SKILL.md` 围栏外存在自身版本演进标记（`vX.Y 新增`）时 fail-closed 报错并给行号，由维护者修正源文件。代码围栏内示例永远不被改动。

#### [P1-4] 清洗脚本原地破坏开发真值源，并直接违反工作区 `CLAUDE.md` §10 — `scripts/release-clean.ps1:48,73-79`
- **实测复现**：执行 `--apply` 后，目标目录内 `CHANGELOG.md` **被直接删除**（`CHANGELOG still exists=False`）。
- **规则冲突**：工作区 `CLAUDE.md` §10 硬规定：“版本更新与迁移指南统一移入各项目根目录的 `CHANGELOG.md`（新版本在此追加，旧版本不删）”。本 skill 却在“部署/发布前”原地删除它。
- **记忆覆盖**：`.dev-memory.md` 被 `Move-Item -Force` 移到 `<上级目录>/.dev-memory/<skill目录名>.md`，同一 skill 第二次清洗会**直接覆盖上一次归档的开发记忆**（历史丢失）。
- **误删合法目录**：递归删除 `dist`、`build`、`node_modules`（部分前端/工具类 skill 的 `dist` 是运行时必需资产！）以及根目录 `index.html`（模板/报告查看器资产可能必需）。同时按目录名跳过 `README.md` 等 3 个文件名不做版本剥离，规则粗糙。
- **修复与验收**：清洗只读源目录、输出到独立目标目录/zip；永不删除源内 `CHANGELOG.md`；排除清单限定为明确的开发运行产物（`.research/`、`.dev-memory.md`、`__pycache__/`、`.pytest_cache/`、`artifacts/`、`.git/`、编辑器备份 `*.bak`、`*~`）；`dist`/`build`/`node_modules` 是否排除交由显式参数决定，默认保守保留有业务意义的资源或先报告（默认仅排除确定的缓存与运行产物，绝不删源码里的构建交付目录——对 `node_modules` 因体积大且可重建可默认排除并明示清单）。

#### [P1-5] 按文档覆盖部署会嵌套成 `demo/demo/` 且不清除旧文件 — `SKILL.md:302-324`
- **实测复现（PS 5.1 按 SKILL.md L306 原命令）**：当 `.agents/skills/demo` 已存在且含旧 `SKILL.md` 与 `stale.txt` 时，执行：
  `Copy-Item -Path 'projects\demo' -Destination '.agents\skills\demo' -Recurse -Force`
  结果目标文件清单为：
  - `.agents/skills/demo/stale.txt`（旧垃圾残留）
  - `.agents/skills/demo/demo/keep.txt`（新文件嵌套到子目录！）
  - `.agents/skills/demo/demo/SKILL.md`（新 SKILL.md 在嵌套子目录）
  - **根部的旧 `SKILL.md` 根本没有被覆盖更新**——宿主加载的仍是旧版本。
- **其他部署风险**：
  - 流程二安装（`SKILL.md:179`）又写 `rm -rf ~/.skills/{skill名}/ && cp -r ...`，无备份直接删旧目录（与流程五“覆盖（备份旧版）”矛盾）；且 `~/.skills/` 不是主流宿主默认扫描目录。
  - 流程五第 10 步部署验证通过后自动跑 `source-cleanup.sh release "{工作区名}"`，而 `flows/source-lifecycle.md:32` 规定的目录名是 `{YYYYMMDD-HHMMSS}-{repo-name}`——拿着 `{工作区名}` 占位符去 `release` 一个不存在的目录名必然报“目标不存在”。
  - `tools/export.sh:78-83` 先 `rm -rf "$tgt"` 再 `cp -r`，`cp` 失败时安装位被清空；`backup_dir_for` 用秒级时间戳，同秒重复导出会把备份套进已存在的同名备份目录里。
- **修复与验收**：部署统一走 `scripts/deploy_skill.py`：先在目标同级建全新临时目录（干净清单复制）→ 旧目录原子移动至 **skills 目录之外**的备份路径（避免宿主把 `.bak` 扫描成同名 skill）→ 新目录原子就位 → 逐文件 SHA256 核验 → 任一步失败自动把旧目录移回。测试断言：二次部署后目标树与预期导出集完全一致、无 `demo/demo`、无残留文件、备份可完整还原。

### B. 门禁 `gates/check.py` 与测试体系缺陷（P1 / P2）

基线实测（`projects/skill-workspace`）：`python gates/check.py --level warn` 输出 **46 条（ERROR 27 / WARN 19）**；`--level strict` 退出码为 1。分项如下：

1. **开发态与安装位死锁（`check_copies`）**：默认 `CHECKS` 强制检查 `<工作区>/.agents/skills/skill-workspace` 与 `~/.agents/skills/skill-workspace` 必须与源码实时一致（13 条 ERROR 全来自这里）。这导致开发过程中 strict 门禁永远不可能通过，除非每次改一行就覆盖全局安装位——既不安全也违反工作区 `.agents/skills/` 保护规则。
   - **修复**：源码自检与部署位核对解耦。默认只查源码；新增 `--target <目录>`（可重复）显式核对指定导出目标，且复用与 `release_clean.py`/`deploy_skill.py` 相同的导出清单函数，杜绝三套排除规则各写一份。
2. **`size-budget` 校验不检查位置与类型**：`check.py:314` 正则 `^\s*(?:size-budget|metadata\.size-budget):\s*(\d+)` 对全文搜索，正文或代码块里写一行 `size-budget: 99999` 就能满足声明；且未限定在 `metadata` 内，与 `check_frontmatter` 对顶层非规范字段报错的规则互相冲突。官方规范要求 `metadata` 为 `string -> string` 映射（未加引号的 YAML 整数 `500` 严格说违反规范字符串值要求，虽然 `skills-ref` 0.1.1 实测对此宽容放行）。
   - **修复**：删除伪造的 `size-budget` frontmatter 要求，直接检查官方建议的正文预算（`SKILL.md` ≤500 行，估算 token <5000；超过报 ERROR/WARN 分级）。
3. **`frontmatter` 只查键名不查值约束**：`name` 的长度（1–64）、字符集（小写字母/数字/单连字符、无首尾或连续连字符）、`description` 非空且 ≤1024 字符、禁止 `<`/`>`（官方 `package_skill.py`/`quick_validate.py` 硬拒绝）、`compatibility` ≤500 字符、`metadata` 为字典且值为字符串、`allowed-tools` 在 spec 档须为字符串——**全部漏检**。只查 6 个键名导致 `name: Bad_Name` 也能过 `frontmatter`（随后只在目录恰好同名时才过 `name-dir`）。同时对 Claude Code 合法的 21 个官方扩展字段一刀切报 ERROR。
   - **修复**：引入 `--profile spec`（默认，对齐 `agentskills.io` 与打包上传，6 字段全约束）与 `--profile claude-code`（对齐 `code.claude.com/docs/en/skills` 当前 21 字段及类型/枚举值）。`spec` 档对齐 `agentskills validate` 行为。
4. **子技能 `name` 与目录名冲突**：`subskills/dev` 声明 `name: skill-dev`、`subskills/review` 声明 `name: skill-review`，违反开放规范“`name` 必须匹配父目录名”，官方 `agentskills validate` 实测报错 `Directory name 'dev' must match skill name 'skill-dev'`。同时 README 教用户把 `subskills/dev` 单独复制成全局 `skill-dev/`，而子技能内部又写 `../../flows/...`（独立部署后上跳两级直接指空）。
5. **引用检查锚点错误 + 真实断链被淹没**：官方规范要求引用“相对技能根目录”的路径，`check_refs` 却按 `p.parent` 解析，把 `flows/deploy.md` 里合法的 `flows/release-clean.md` 误报为“锚定含糊”（19 条 WARN 中大量是这种假阳性）；另一方面把代码围栏内的断链一律降为 WARN，导致真实问题混在噪音里（如 `flows/dev-memory-guide.md:427` 引用不存在的 `scripts/cleanup.py`、`SKILL.md:534` 非围栏引用的 `references/decision-trees.md` 指向待生成示例路径未做说明）。
   - **修复**：统一按“所属 SKILL.md 所在包根”解析相对路径；代码围栏内路径仅在明显指向包内既有顶层目录（如 `scripts/`、`gates/` 字面路径且非模板）时检查，教学示例中的虚构目标通过 `{占位}` 或明确目录树语法表达。
6. **安全词表检查被 ASCII 符号绕过，且安全评级与质量评级混用**：
   - `GRADE_LETTER_RE` 只匹配 Unicode `≥`/`≤`，不匹配 ASCII `>=`/`<=`。`SKILL.md:176` 写“安全审查（强制）— 评级 >= B → 继续；评级 <= C → 询问用户”，含“安全”二字且用字母分级，却 **0 告警通过门禁**。
   - 更根本的问题：本包定义的安全评级词表是 `SAFE/WARNING/DANGER/BLOCK`（四个英文单词），流程二却拿 A/B/C/D 字母去判断安全审查能否放行（若评级是 `SAFE`，`SAFE >= B` 根本无从比较）——这是**规则逻辑坏死**。
   - `subskills/review/SKILL.md:111` 又写“`network` + `shell` 同时出现 → 数据泄露风险，必须 BLOCK”，而 `SKILL.md` 流程三矩阵里 `Bash + Network` 是“可能执行远程代码/反弹shell”、只有 `WARNING`/`Critical` 提示不一，且把 `Write + Network` 解释成“读取敏感文件并外传”（读敏感文件是 Read 权限，不是 Write）。
7. **评分体系与版本检查漏检**：
   - `check_rubric` 只找 `\d{2,3}\s*分制`（要求 2–3 位数字且紧跟“分制”），漏掉 `darwin-rubric.md:457` 的“`skill-review` 10 维度”和 `test-cases.json` 的“10 维度评分报告”（`10` 是两位但后面写的是“维度”不是“分制”）。
   - 评级区间三套并存：`README.md` A=80-100 / B=60-79，`SKILL.md` A=90-100 / B=75-89，`evals.json` 及格返工线 75；门禁完全不查。
   - `VERSION_RE` 只匹配 YAML 无引号键 `version:`，漏掉 JSON 里的 `"version": "5.3.1"`（根 evals）、`"5.1.0"`（review evals）、`"1.1.0"`（test-cases）；同时 `SKILL.md` 本体反而无版本号，无法判断哪个是真版本。
8. **抑制词检查自伤风险**：`EXEMPT_RE` 扫描所有 `.md` 文件中的 `noqa`、`eslint-disable` 等字样，若教学文档正常讲解“不要用 `# noqa` 逃避 lint”也会被判 ERROR（与第 337 行 `NEG_RE` 对分制做了否定语境豁免的设计不一致）。
9. **测试覆盖严重不足且依赖与运行环境错配**：`gates/test_check.py` 只有 20 条断言，只测 `_ref_skippable`、`_skip_by_content`、`PLACEHOLDER_RE` 三个函数；不调用 `main()`、不测 `--level strict` 退出码、不测其余 9 个检查函数。宿主默认 `python`（豆包沙箱 Python 3.13.16）**没有 pytest 也没有 PyYAML**，执行 `python -m pytest gates/test_check.py` 报 `No module named pytest`。此外 `check.py`/`test_check.py` 输出使用 `❌`/`✓`/`✗`，违反用户“代码/CLI/测试断言禁用 emoji、用 `[OK]`/`[WARN]`/`[ERROR]`”的长期偏好。

### C. 规范、路径与命令真实性错误（P1 / P2）

1. **平台目录张冠李戴（对照官方文档逐项核实）**：
   - `SKILL.md:279` 把 `.agents/skills/` 写成“Claude Code 的全局 skills 目录”。Claude Code 官方 `Where skills live` 表明确：个人全局为 `~/.claude/skills/<name>/`，项目级为 `<项目>/.claude/skills/<name>/`，企业级在托管设置目录，插件在 `<plugin>/skills/<name>/`（另支持软链接目录）。`.agents/skills/` 是 **OpenAI Codex** 官方仓库级目录（`$CWD/.agents/skills` 到 `$REPO_ROOT/.agents/skills`）与用户级目录 `$HOME/.agents/skills`（部分第三方宿主也兼容扫描，但不能写成 Claude Code 官方全局路径）。
   - `SKILL.md:280` 把 `.trae/skills/` 写成“TRAE 的全局 skills 目录”，以 `.` 开头相对当前目录的路径是**项目级**而非用户全局。
   - `official-spec.md:124` 与 `SKILL.md:166` 把 `~/.skills/` 写成“优先级 1 用户全局（通用）”并把下载默认装进这里。Claude Code、Codex 官方默认路径均不含 `~/.skills/`，装到这里的技能默认不会被自动发现。
   - Codex 官方最新位置（`developers.openai.com/codex/skills`，2026-12-31 实读）：仓库级 `$CWD/.agents/skills` 向上至 `$REPO_ROOT/.agents/skills`、用户级 `$HOME/.agents/skills`、管理员 `/etc/codex/skills`、系统内置。同名 `name` **不会合并，两个都会出现在选择器里**；可在 `~/.codex/config.toml` 用 `[[skills.config]]` 设置 `enabled = false` 禁用而不删文件；UI/调用策略/MCP 依赖写在 `agents/openai.yaml`（`policy.allow_implicit_invocation`、`dependencies.tools`）。
   - 保留名未提：Claude Code 官方保留 `synced` 与 `anthropic-skills`（含 `anthropic-skills:` 前缀），自建同名目录不会加载。
2. **frontmatter 知识过时/错误**：
   - 官方 `agentskills.io/specification` 开放规范确为 6 字段（`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`），上传 claude.ai / Skills API / `package_skill.py` 打包**只允许这 6 个字段**，多一个就硬报错。
   - Claude Code 官方 `Frontmatter reference` 当前共 **21 个字段**：比本包 `official-spec.md` 多出 `when_to_use`（追加到 description 一起参与列表展示）、`arguments`、`disallowed-tools`、`background`（仅 `context: fork` 时有效，**默认 `true` 后台运行**）等。`effort` 官方选项为 `low | medium | high | xhigh | max`（本包漏 `xhigh`）。
   - `description` 截断：Claude Code 是 `description + when_to_use` 在列表中合计 **1,536 字符**截断（不是本包说的“每个 description 截断为 250 字符”；前 250 字符放关键触发词是经验建议，不是宿主硬截断线）。官方明确打包/上传拒绝 description 含 `<` 或 `>`、零宽字符、方向控制字符、不换行空格及连续双空格等。
   - 变量名错误：`official-spec.md:104` 写 `${SESSION_ID}`，Claude Code 官方实际是 **`${CLAUDE_SESSION_ID}`**（另有 `${CLAUDE_EFFORT}`、`${CLAUDE_PROJECT_DIR}`、`${CLAUDE_PLUGIN_ROOT}` 等宿主变量；开放规范本身不定义这些变量，跨宿主编写应优先用相对包根路径和 `{技能目录}` 显式替换约定）。
   - `subskills/dev/SKILL.md:1409` 教所有 skill 用 `${CLAUDE_PLUGIN_DATA}` 存跨会话数据——该变量仅在 Claude Code 插件上下文中存在，普通个人/项目 skill 里不会被定义。
   - **官方 Markdown 围栏嵌套错误**：两份 `official-spec.md` 的 110–116 行用 ```` ```markdown ```` 包住内含 ```` ```! ```` 的代码块，内层三反引号提前闭合外层围栏（渲染破裂）。且两份 `official-spec.md` 字节级完全重复（4.2KB×2），改一处必漏一处。
3. **`context: fork` 与强交互问话定位冲突**：Claude Code 官方明确 `context: fork` 子代理**不继承对话历史**，且 `background` **默认 `true`**（后台运行，结果完成后才回到主对话）。本工作台核心设计要求“每个流程前问 4–6 个问题、根据回答动态追问、每阶段暂停等用户确认”，放在默认后台且无对话历史的 fork 子代理里运行属于架构错配。应改为 inline 主入口，仅把明确无交互的独立重任务（如批量实跑）交给子代理。
4. **搜索接口与 CLI 实测问题**：
   - **Tier 4 GitHub 搜索恒空**：`SKILL.md:148` 的 `https://api.github.com/search/repositories?q={关键词}+filename:SKILL.md` 实测 HTTP 200 但 `total_count: 0`（同关键词去掉 `filename:SKILL.md` 实测 `total_count: 700,157`；`filename:` 是**代码搜索**限定符，仓库搜索不支持导致静默零结果）。未鉴权直接调 `/search/code?q=filename:SKILL.md...` 实测返回 **HTTP 401**。
   - **可用替代已实测**：仓库搜索 `q=pdf+topic:agent-skills` 实测返回 `total_count: 1,320`；`npx skills find pdf` 在非交互模式（`CI=1`、`stdin=DEVNULL`）下 7.3 秒正常返回列表（rc=0）；`clawhub` npm 包版本 `0.28.3` 存在（提供 `clawhub`/`clawdhub` 命令，`clawhub search` 有效）。
   - **API 可用但慢且无超时**：SkillsMP `https://skillsmp.com/api/v1/skills/search?q=pdf&limit=2` 实测 200（耗时约 **7.6 秒**，返回 `success: true`），CocoLoop `https://api.cocoloop.com/api/v1/store/skills?...` 实测 200（耗时约 **9.5 秒**）。文档全部写裸 `curl -s`：无 `--connect-timeout`/`--max-time`（慢源或挂起源会卡死流程）、无 `-f`（HTTP 404/500 返回 HTML 也当成功继续解析）、中文关键词未做 URL encode 直接拼进 URL。另据 arXiv:2612.36540（2026-12）记录，SkillsMP API 后来施加了 **500 次/天**配额限制，适合缓存与限流降级而非高频盲刷。
   - **层数与策略自相矛盾**：`SKILL.md` 写“6 层搜索源（按优先级）”，`flows/search-strategy.md:7` 与 `subskills/dev/SKILL.md:792` 写“5 层搜索源并行搜索”。到底是 5 层还是 6 层、是串行降级还是并行无统一口径；深搜兜底硬绑 `deep-research-pro` / `multi-search-engine` 两个本机未必安装的特定 skill（应先扫描各 agent 目录确认是否已安装，不可凭印象断言装了或没装）。
   - **供应链镜像风险**：多处默认推荐 `moeyy` 第三方镜像 `git clone` 下载源码分析，未提示镜像篡改风险也未核对 commit SHA。下载代码应优先官方源或固定 commit SHA 校验；第三方镜像最多作为只读参考且显式告知信任边界，或改用用户自己配置的代理。
5. **虚构或错引的工具命令与来源归属**：
   - `darwin-rubric.md:472` 参考链接 `https://github.com/anthropics/agent-skills` 实测 **HTTP 404**（正确为 `https://github.com/anthropics/skills` 和 `https://github.com/agentskills/agentskills`；`https://aka.ms/SkillLens` 实测 200 跳转 `https://microsoft.github.io/SkillLens/`）。
   - **官方规范网页自身的滞后也被照抄**：`agentskills.io/specification` 与本包都写 `skills-ref validate ./my-skill`。实测 PyPI `skills-ref`（0.1.1）安装后**不提供 `skills-ref` 可执行文件**，报错提示真实可执行文件为 `agentskills`；正确实测可用命令为 `uvx --from skills-ref agentskills validate <目录>`（子命令含 `validate`、`read-properties`、`to-prompt`）。
   - **`init_skill.py` 来源混淆**：README 与 dev 子技能写 `python {skill-creation-guide路径}/scripts/init_skill.py`。实测 Anthropic `anthropics/skills` 的 `skills/skill-creator/scripts/` 当前只有 `__init__.py`、`aggregate_benchmark.py`、`generate_report.py`、`improve_description.py`、`package_skill.py`、`quick_validate.py`、`run_eval.py`、`run_loop.py`、`utils.py`——**没有 `init_skill.py`**。`init_skill.py` 存在于 OpenAI `openai/skills` 的 `skills/.system/skill-creator/scripts/`（与 `generate_openai_yaml.py`、`quick_validate.py` 并列）以及本地其他 skill-creator 变体中。教程必须先探测本地实际安装的 creator 目录与脚本是否存在，不能写死。
   - **`plugin-eval` 命令与规则大量编造/失真**：
     - PyPI `plugin-eval` 返回 **404**（未发布到 PyPI），本包写裸 `uv run plugin-eval score <path> ...`，不在仓库对应目录下直接运行必失败；上游 README 明确要求先 `cd plugins/plugin-eval` 再 `uv run plugin-eval score <path> --depth quick`（`standard` 需 `uv sync --extra llm`），要求 Python `>=3.12`。
     - 本包写“检测 11 种反模式 `PE-01~PE-11`、扣分 `-10%/-15%`…、总分 × (1−Σ扣分)、Platinum/Gold 评级映射”。用 GitHub 代码搜索核实上游 `wshobson/agents`：`PE-01` **匹配数为 0**！上游 `plugins/plugin-eval/src/plugin_eval/layers/static.py` 只有 **6 个静态 flag**：`OVER_CONSTRAINED`、`EMPTY_DESCRIPTION`、`MISSING_TRIGGER`、`BLOATED_SKILL`、`ORPHAN_REFERENCE`、`DEAD_CROSS_REF`；罚分函数实测源码为 `max(0.5, 1.0 - 0.05 * count)`（按命中**个数**每项 -5%、下限 0.5），最终分 `max(0.0, min(1.0, raw_score * penalty))`。本包的 11 项百分比相加（总和高达 **115%**）、无下限截断（高分可算出负数）、`PE` 编号全是自行编造却署名上游；还把 `certify` 深评徽章体系混到了静态扣分上。
     - 本包声称“下载的副本在本仓库 `opensource-reference` 下”，实测整个工作区**不存在**该目录。
     - 上游 `MISSING_TRIGGER` 会豁免 `disable-model-invocation: true` 或带 `paths:` 的技能（因为它们不靠自动触发），本包照抄时把豁免逻辑丢了。
   - **“Codex 8KB 硬截断线”是误传**：`release-clean.md:89` 与 `darwin-rubric.md` `PE-02` 声称 SKILL.md 正文超 8KB 会被 Codex 硬截断。OpenAI 官方文档明确：8,000 字符（或上下文窗口的 2%）是**初始技能目录列表预算**，超预算时 Codex 先缩短各 description、超大库会省略部分技能并告警；“When Codex selects a skill, it still reads the full SKILL.md instructions for that skill.”——**正文没有 8KB 硬截断**。
   - `skills-ref` 规则与 Claude 变量文档不一致、命令不存在等事实均通过 PyPI JSON 与实跑 `uvx` 验证；`skilllint`（PyPI 1.27.1）实测可运行 `uvx --from skilllint skilllint check <目录>`。

### D. 评估、方法论与结构缺陷（P1 / P2）

1. **官方 `evals.json` 格式不兼容 + 内部断言互斥**：
   - Anthropic 官方 `skill-creator` `references/schemas.md` 规定 `evals/evals.json` 格式为 `{"skill_name": ..., "evals": [{"id": 整数, "prompt": ..., "expected_output": ..., "files": [...], "expectations": ["可核验陈述字符串"]}]}`。
   - 本包三份 `evals.json` 均使用自造的 `"assertions": [{"id": "a1", "text": ...}]` 结构，且根对象多了 `version`/`last_updated`/`eval_system`（其中 `eval_system` 还写着已失真的 `PluginEval 附加扣分`）。接官方 `skill-creator` 评分/聚合流程时字段对不上。
   - **照流程做对反而挂评测**：`SKILL.md` 流程三强制“6 步审查协议”，而 `evals/evals.json` 第 2 条 `a2` 断言“必须执行安全审查 4 步协议：元数据→权限范围→内容扫描→typosquat”。Agent 遵守主文档就会违背评测期望！
   - **过期评测集并存**：`subskills/review/evals/test-cases.json`（5 条，`version: 1.1.0`）明确要求“报告包含 10 个维度的评分表格”，与同目录 `evals.json` 第 7 条“评分维度必须是 D1-D9”直接冲突。`darwin-rubric.md:457` 也顺势写“与 `skill-review` 的 10 维度评分标准互补，建议交叉验证”，违背主文档 G1“评分体系必须统一”。
   - **触发负样本混进任务执行集**：`subskills/review/evals/evals.json` 第 4、5 条把“帮我开发一个 skill”（期望“不触发 skill-review”）放进任务执行 `evals.json`。当 harness 已经把 `skill-review` 加载进来跑这条任务时，断言“不应触发 skill-review”在逻辑上不可观察。官方 `skill-creator` 对此有独立机制：`run_eval.py` / `run_loop.py` 使用 `[{"query": ..., "should_trigger": true/false}]` 触发评测集（20 条，8–10 正例 + 8–10 近邻反例），与任务输出评测集分开。
2. **D1/版本与清洗互斥；D8 把“有测试文件”当成“实测有效”**：`darwin-rubric.md` D1 要求“必要的元数据字段（name、description、version）”缺 version 扣分，清洗规则与门禁却删除 `version`；D8“实测表现”检查项里“有 evals 评测集”就能拿分，而没有任何实跑数据只凭文件存在给 10–13 分——这正是把文档特征冒充实测效果。
3. **多评委机制三处硬伤**：
   - `subskills/review/SKILL.md:190-196` 与 README 写“评委 A 侧重 D1-D4、评委 B 侧重 D5-D9”，随后又让他们对“分差 ≤1 / =2 / >2”做平均、中位数或仲裁——**评不同维度集合的分数不存在可比的总分差**，平均分毫无统计意义。
   - `multi-judge.md:64-70` 的评委提示词让评委按“触发准确性/流程完整性/输出质量/安全性/Token 效率”打 1–10 分（另一套 5 维口径，与 Darwin 9 维对不上，也没写如何换算到 100 分）。同文件“分差 = 2 取中位数”在只有 2 个评委时中位数 = 平均数（规则形同虚设）；3 个评委仲裁后的汇总公式未定义。
   - **伪造独立性**：`multi-judge.md:122-162` 与 `review/SKILL.md:219-225` 规定子代理不可用时“主 Agent 模拟两个评委视角分别打分，汇总 6.75 分”。同一 context 内的两个角色扮演共享全部上下文与偏见，本质是**单模型自评**，贴上两个评委分数再求均值会制造“交叉验证已通过”的假象（直接违背 AP-01）。`command -v agent` 检测子代理是否可用也毫无依据（多数宿主子代理是内置工具而非名为 `agent` 的 shell 命令）。
4. **反模式与棘轮规则自我打架**：
   - `AP-05`（每轮只改一个维度，改其他就违规）与 `AP-08`（必要时联合优化相关维度）同时放进“任一未通过 → 停止”的检查单，遇到强相关维度时逻辑上无解。
   - `AP-02` 把 `git checkout -- SKILL.md` 当成 `git reset --hard` 的“安全替代”——在未提交脏工作区里，`git checkout -- <file>` **同样会不可逆覆盖用户未提交改动**。
   - `ratchet-mechanism.md` 第 2.1 节写“评分 ≥ 上一轮通过”，下一行写“分数持平视为未改进，触发回滚”，决策表又写“本轮分 > 上轮分才通过”——同一文件对“持平”给出两种相反指令。“连续 2 轮 Δ<2 停止”在“持平即回滚”下连回滚轮算不算一轮也没定义。
   - **文件大小约束方向反了**：允许 `SKILL.md` 涨到原始大小的 **150%**。对本已 2079 行的 dev `SKILL.md`，这条规则允许它涨到 3118 行！
5. **安全审查静态规则误报高、缺“非恶意但编码不安全”维度**：
   - `review/SKILL.md:115-120` 把“引用 `~/.ssh`、`~/.env`”“使用 `curl`、`wget`”一律列为 **Critical 直接 BLOCK**。一个教用户配置 SSH 密钥或调用 GitHub API 的正常 skill 会被一刀切判死。
   - 权限矩阵把 `Read + Network`（读取敏感文件后联网外传）和 `Write + Network`（写入文件后联网）都笼统写成“可能读取敏感文件并外传”，对 `Write` 的风险解释错位；遗漏了篡改宿主权限配置（如写 `.claude/settings.json` 加 `bypassPermissions`、改 MCP 配置注入启动命令）这类真正的持久化提权路径。
   - 词表定义处（`security.md`）与多处副本存在 emoji 圆点与文字混用，评级词表检查靠匹配 `- SAFE：` 这一特定排版字符串，排版一变就报 WARN，属于脆弱的“格式巧合式校验”。
6. **上下文膨胀与多份拷贝漂移**：
   - 行数实测：根 `SKILL.md` **959 行 / 41.3KB**；`subskills/dev/SKILL.md` **2079 行 / 65.8KB**；`subskills/review/SKILL.md` **886 行 / 32KB**；`flows/workflow-details.md` 1018 行；`flows/search-strategy.md` 922 行。`skilllint` 实测主 `SKILL.md` 正文约 **14,781 tokens**（触发 `SK007` >8,800 阈值告警），远超官方 `<5,000 tokens` 与 `<500 行` 建议，也违背本包 `workflow-distillation.md` 自己写的“薄入口 ≤200 行、理想 ≤80 行”。
   - 同一流程存在 3–4 份全文拷贝（根 `SKILL.md` 内联全量流程 + `workflow-details.md` 再写一遍 + `flows/<单流程>.md` 又一遍 + `dev/SKILL.md` 内再嵌 400 行合并流程），已产生大量实测漂移（4步/6步、5层/6层、80/75 及格线、A=80/90、三种安装路径）。
   - **模板强制噪音与反用户规则**：每个流程强制 4–6 个固定问句（G2：“用户说直接做时，至少确认一次关键参数”）；G3 写“如果用户说‘不用生成’，仍然生成但标记为‘用户跳过确认’”——**直接违背用户显式指令**！正确原则是尊重用户指令，仅在用户同意或复杂可追溯任务确有必要时落盘报告。
7. **emoji 与跨平台 Shell 假设**：
   - 脚本与测试中 `❌`、`✓`、`✗` 违反用户禁用 emoji 规则；文档代码块和清单大量使用 `🔴🟡✅❌⚠️📋` 等。
   - 流程硬编码 `bash "{技能目录}/scripts/..."` 与 `powershell -ExecutionPolicy Bypass -File ...`：在禁用 Bash 的 Windows 宿主上直接失败，`-ExecutionPolicy Bypass` 也不应作为常规推荐默认参数（直接用 `python` 调跨平台脚本即可完全绕开这两个问题）。
   - `SKILL.md` 顶部 `allowed-tools: Read Write Edit Glob Grep Bash WebFetch` 预授权了宽泛 `Bash` 却没列 Windows 的 `PowerShell`；Claude Code 官方提醒项目级 skill 的 `allowed-tools` 即使在用户从未信任过的目录跑 `claude -p` 也生效，宽泛 Shell 免确认预授权不必要地扩大攻击面（去掉 `allowed-tools` 最干净）。

---

## 四、外部官方规范核验摘要（截至 2026-12-31）

### 4.1 Agent Skills 开放规范与官方参考实现

来源：
- [Agent Skills Specification](https://agentskills.io/specification)
- [agentskills/agentskills](https://github.com/agentskills/agentskills)（Apache-2.0，约 28.6k stars，2026-11-04 有推送）
- PyPI `skills-ref`（实测 0.1.1，可 `uvx --from skills-ref agentskills ...` 调用）

核心规则：
- 目录：`SKILL.md` 必需；推荐 `scripts/`、`references/`、`assets/`，允许其他目录（因此保留本工作区的 `flows/`、`knowledge/`、`rubric/`、`subskills/` 合规）。
- Frontmatter 6 字段：`name`（1–64，小写字母数字连字符，无首尾/连续连字符，**必须等于父目录名**）、`description`（1–1024，写清做什么+何时用）、`license`、`compatibility`（≤500）、`metadata`（string→string 映射）、`allowed-tools`（空格分隔字符串，实验性）。额外自定义元数据放 `metadata` 下（值写成带引号字符串最稳），不要放顶层未知键。
- 渐进披露：L1 元数据约 100 tokens；L2 `SKILL.md` 正文建议 **<5,000 tokens**、**<500 行**；L3 资源按需读取。文件引用用**相对技能根目录**路径，保持从 `SKILL.md` 一层可达，避免深层引用链和深层嵌套参考。
- 外部实测注意：规范网页写 `skills-ref validate`，PyPI 0.1.1 实际命令为 `agentskills validate`。实测边界：`skills-ref` 会拒绝非规范字段、空 `name`/`description`、`name` 与目录名不一致；对 `metadata` 非字符串值目前宽容放行（本工作台按规范文本更严格校验字符串值）。`agentskills` 还有 `read-properties`（输出 JSON）与 `to-prompt`（生成 `<available_skills>` XML）两个实用子命令。

### 4.2 Claude Code Skills（2026-12-31 官方文档实读）

来源：[Extend Claude with skills](https://code.claude.com/docs/en/skills)

- **21 个官方 frontmatter 字段**：`name`、`description`、`when_to_use`、`argument-hint`、`arguments`、`disable-model-invocation`、`user-invocable`、`allowed-tools`、`disallowed-tools`、`model`、`effort`、`context`、`agent`、`background`、`hooks`、`paths`、`shell`、`metadata`、`license`、`compatibility`（官方正表逐项列出）。
  - Claude Code 自己忽略不认识的字段（不报错），但 **claude.ai 上传、Skills API、`package_skill.py` 打包**严格只收 6 个开放字段，多字段硬报错；所以“本机 Claude Code 用”与“跨宿主分发”应分档校验。
  - `description` + `when_to_use` 在列表中合计 **1,536 字符**截断；打包拒绝 `<`、`>`、零宽/双向控制字符、NBSP 等。
  - `metadata` 在 Claude Code 里不被宿主行为消费，但不是 map 会被丢弃；键名不要复用 `paths` 等 frontmatter 字段名。
- **存放与命名**：个人 `~/.claude/skills/<name>/`，项目 `.claude/skills/<name>/`（企业托管目录与插件另算）；支持软链接目录并去重；保留名 `synced`、`anthropic-skills`（含 `anthropic-skills:` 前缀）不加载。
- **`context: fork`**：子代理不继承对话历史，`background` 默认 `true`（后台跑完再回结果），需要当轮等待结果须显式 `background: false`。不适合需要多轮问用户的交互式总入口。
- **`allowed-tools` 安全提示**：项目 skill 的 `allowed-tools` 在未信任目录 `claude -p` 中也生效；可以不声明 `allowed-tools` 走宿主正常权限审批，避免宽泛 Shell 自授权。
- **官方 `skill-creator`**（[anthropics/skills](https://github.com/anthropics/skills)，约 213.8k stars，2026-12-22 有推送）：
  - 脚本：`quick_validate.py`（依赖 PyYAML，校验 6 字段、name 格式与长度、description 无 `<`/`>` 与长度、compatibility 长度；注意它对空字符串 `name`/`description` 因 `if name:` 判空会漏检，`skills-ref` 则能拦住空值——两者互补）、`package_skill.py`（打包时复用 6 字段校验）、`run_eval.py`（触发率测试，读 `[{"query":..., "should_trigger":...}]`）、`run_loop.py`、`aggregate_benchmark.py`、`improve_description.py`、`generate_report.py`；无 `init_skill.py`。
  - `evals/evals.json` schema：`{"skill_name", "evals":[{"id": int, "prompt", "expected_output", "files"?, "expectations": [str]}]}`；评分结果 `grading.json` 的 `expectations` 元素用 `{text, passed, evidence}`。
  - 方法要点：with-skill 与基线（新建 skill 对比无 skill；改进 skill 对比**旧版快照**）在独立子代理并行跑、评录用 `expectations` 逐项给证据、benchmark 统计 pass rate/耗时/token 的均值与标准差、盲测 A/B comparator；分析“永远通过的无效断言”和高方差用例；description 优化用约 20 条真实感触发查询（8–10 正例 + 8–10 近邻难反例）+ 训练/测试切分防过拟合；并识别“裸模型基线已全过说明模型已内化该能力、skill 可能该退役或收窄”。
- **OpenAI Codex Skills**：官方文档（[developers.openai.com/codex/skills](https://developers.openai.com/codex/skills)）确认 `$HOME/.agents/skills` 与仓库 `.agents/skills` 扫描、同名不合并、`config.toml` `[[skills.config]]` 禁用、`agents/openai.yaml` 接口/策略/MCP 依赖声明、插件作为跨仓库分发单元；内置 `$skill-creator`（`openai/skills` 中脚本为 `init_skill.py`、`quick_validate.py`、`generate_openai_yaml.py`）和 `$skill-installer`。本地 `~/.codex` 与 `$HOME/.agents` 不要混为一谈。

---

## 五、2026 最新研究方向与开源方案调研（实测核验）

### 5.1 学术论文与基准（原始论文核验数字与边界）

| 研究 / 时间 | 核心实证结论（已核原文） | 对 `skill-workspace` 的直接指导 |
|-------------|--------------------------|--------------------------------|
| **SkillLens**：*From Raw Experience to Skill Consumption*，[arXiv:2605.23899](https://arxiv.org/abs/2605.23899) / [HTML](https://arxiv.org/html/2605.23899v1)（2026-05-22） | 模型生成 skill 平均有益但有非平凡负迁移；文本流畅度/表面合理性不能预测下游效用（朴素 plausibility rubric 常起反作用）。从候选 7 维中仅 3 维通过效用一致性筛选：**Failure Mechanism Encoding（65.5% better-rate）、Actionable Specificity（66.0%）、High-Risk Action Blacklist（64.6%）**；在 151 对高差距样本上，评委引导后成对判断准确率从 **46.4% → 73.8%** | 46.4% 是“无引导评委挑高增益 skill 的成对准确率”，不能泛化成所有“LLM 自评准确率”；9 维里只有这 3 维有实证出处。这 3 维用来**引导评估/提取**，不代表 9 维加权总分越高实跑越好 |
| **SkillsBench**：[arXiv:2602.12670](https://arxiv.org/html/2602.12670)（2026，87 任务、8 域、18 模型-宿主配置） | 精选 skill 平均通过率 33.9% → 50.5%（**+16.6pp**），配置间 +4.1 到 +25.7pp；skill 数量 1 个 +18.0pp、2–3 个 +19.0pp、**≥4 个降至 +10.1pp**；复杂度 compact +19.0、standard +21.5、detailed +14.5、**comprehensive 仅 +0.7pp**；**模型自生成 skill 在三组配置中低于裸模型基线（-8.1pp、-11.3pp 等）**。负收益三大模式：重型流水线挤掉简单可行路径（Pattern A）、通用配方压制更强原生策略（Pattern B）、流程过脆/开销过大 | 删掉“为凑分加检查点/黑名单/反例”的强制配额；引入**必要性原则**与**轻量快速路径/复杂度契约**（声明预期工具开销、适用边界、简单 fallback）；自生成/蒸馏的 skill 必须先过裸模型对照证明正收益，不可默认有效 |
| **ACES / Skill Lift**：*Evaluating Skills, Not Just Agents*，NVIDIA，[arXiv:2608.20614](https://arxiv.org/html/2608.20614#S6.SS7)（2026-08-20） | 145 个 skill 中 94.5% 过结构门、86.2% 过 LLM 读评，但两者 Spearman **ρ=0.14**（彼此也不收敛）。62 个生产 skill 上 Tier 1 结构分对实测综合 Skill Lift 的 **ρ=-0.0181**（95% CI [-0.2667, 0.2327]），Tier 2 LLM 读评分 **ρ=-0.0266**（CI [-0.2745, 0.2247]），统计上与零无差异（作者强调：支持“无有用单调代理”，而非证明负相关）。947 个配对案例平均综合 Skill Lift **0.2134**（72.8% 为正、171/947 为 0、87/947 为负）；同模型基线变强时绝对分会涨而边际 lift 缩水。案例中还发现最终产物得分满分但中间产物残留合成 canary，只有检查中间产物/轨迹才能发现 | 静态分只能用于快速体检与排序，**绝不能决定改动保留或回滚**；配对保持任务/模型/harness/工作区/评分器一致；评估不能只看最终文本，要查生成产物与轨迹；基线模型升级后需要复测 lift；结果解释要限定在声明的环境与基线策略下 |
| **JetBrains**：*Skill Issue: Lessons from Optimizing Repository SKILLs for Coding Agents*，[arXiv:2609.12742](https://arxiv.org/pdf/2609.12742)（2026-09） | 在 3 个 Kotlin 仓库上，GEPA 优化的 SKILL 平均提升 +4.9pp，SkillOpt 仅 +0.1pp，但**单仓库可挖出的样本量下，收益差无法与 agent 运行间方差区分**；仓库维护者盲读认为这些优化文档确实含有项目实战知识，但也填充了大量模型本不需要的通用建议 | 小样本单次跑分涨跌不可轻信；要报告运行方差/重复试验（或至少对争议对重跑），并严控“通用建议灌水”——优化循环优先删模型已知内容 |
| **路由坍缩**：*Lost in Implicit Routing: How LLM Agents Fail to Load Relevant Skills at Scale*，[arXiv:2610.18522](https://arxiv.org/html/2610.18522)（2026-10） | 固定金标准任务与目标 skill，只增加无关 skill：干扰 skill 达 **1,000 个**时加载召回率从 **73.6% 跌至 27.4%**，零加载率从 **9.3% 升至 51.6%**；从同一库做显式预选（preselection）仍保持 **73.9%** 召回。只遮蔽无关 skill 的 description 就能大幅恢复加载。说明失败主要是**无关描述造成的语义干扰 + 边解题边选技能的指令干扰**，且加载失败早于最终任务成功率下滑出现 | 大规模技能库（本机 `.agents/skills` 已约 295 个）不能无限堆宽泛描述、同质触发词；工作台“管理/体检”必须新增**同名冲突、近义描述重叠、目录列表预算估算、显式预选/精简建议**能力，而不是只管在线下载 |
| **SkillResolve-Bench / 同名能力歧义**：[arXiv:2606.10388](https://arxiv.org/html/2606.10388v1)（2026-06） | 专门测量“同能力相似兄弟技能”检索歧义：661 对 helpful/risky 兄弟技能对，风险来源包括资源指针、前置条件、步骤、API、示例差异；指出普通检索命中高分兄弟技能未必是安全替代 | 触发评测反例应优先选**近邻兄弟技能场景**（共享关键词但前置条件/目标产物不同），而不是“写个斐波那契函数”这种一眼无关的负样本 |
| **SkillTrustBench**：[腾讯朱雀实验室发布](https://matrix.tencent.com/zh/2026/06/17/first-skill-trust-bench)（2026-06-17，[数据集](https://huggingface.co/datasets/cuhk-zhuque/SkillTrustBench)） | 从 62,652 个真实 skill 提炼 5,520 个用例，覆盖 **T01–T09** 九类威胁；强调同时评估“抓恶意、区分 suspicious 与 malicious、控制良性误报”；特别指出大量**非恶意 skill 也存在硬编码凭证、权限滥用、命令注入等不安全编码（T09）**，会成为供应链二次攻击跳板；良性系统管理/安装脚本常含 shell、curl、临时库调用，纯关键字规则极易告警疲劳 | 安全审查必须把“恶意意图（BLOCK）”“可疑/需人工复核（WARNING/CONDITIONAL）”“非恶意但不安全编码（DANGER/修复建议）”“合理敏感能力（不误杀）”分开；修正 `curl`/`~/.ssh` 一刀切 BLOCK |
| **SkillProbe**：*Security Auditing for Emerging Agent Skill Marketplaces via Multi-Agent Collaboration*，[arXiv:2603.21019](https://arxiv.org/abs/2603.21019)（2026-03-22） | 提出 Skills-for-Skills 三层审计：Gatekeeper 准入过滤 → Alignment Detector 语义-行为对齐（识别影子功能、过度声明等不一致）→ Flow Simulator 组合风险仿真；终审 **REJECTED / CONDITIONAL / APPROVED** 三级、**一票否决**；2,500 个 ClawHub skill 审计仅 9.9% 完全干净，头部高下载 skill 超 90% 未过严格审计（流行度≠安全性），风险链路构成巨型连通分量。注意：PyPI 另有同名包 `skillprobe`（0.5.0，做 Claude Code/Cursor 子进程场景测试），与这篇安全论文**同名不同物** | 本包自称基于 SkillProbe 却用 SAFE/WARNING/DANGER/BLOCK 且在下载流程拿 `>=B` 判断。应保留一套清晰的四值安全词表（方便现有用户）并**明确映射**到三值准入语义，写明一票否决规则、过度声明检测与组合风险；明确标注与 PyPI `skillprobe` 不是同一个工具 |
| **SkillGenBench**：[arXiv:2605.18693](https://arxiv.org/pdf/2605.18693)（2026-05） | 对比 Naive Prompt、EvoSkill、SkillNet、SkillCreator、SkillSeekers 等生成管线：无任务条件约束的生成容易产出“结构看似合理但执行不对齐”的产物，甚至低于无 skill 基线（负迁移）；任务条件引导的生成显著更好；预算增加到一定程度（约 24K–64K tokens）收益饱和 | 工作流蒸馏与开发必须绑定**具体真实任务与可核验契约**，少做“万金油式抽象”；工作流蒸馏不应鼓吹越大越全，强调适用边界与任务证据 |
| **技能许可合规**：[arXiv:2612.36540](https://arxiv.org/pdf/2612.36540)（2026-12-22） | 大规模统计 SkillsMP、ClawHub、厂商仓库许可声明与演进冲突；记录 SkillsMP 索引超 200 万 skill 且 API 后期限制 **500 次/天**；大量 skill 无显式许可或 frontmatter 许可与实际仓库文件不一致 | 搜索/下载/合并他人 skill 时把 **license 合规检查**纳入流程：第三方 skill 无许可证不等于可自由再分发；合并代码/文本前检查来源许可兼容性，避免把专有内容洗进 MIT 发布包 |

### 5.2 开源方案实测台账（2026-12-31 查询 GitHub/PyPI/实跑）

| 项目 | 实测状态（stars 为当日近似值） | 已验证命令 / 接入方式 | 定位与局限（诚实评估） |
|------|-------------------------------|-----------------------|------------------------|
| [anthropics/skills](https://github.com/anthropics/skills) `skills/skill-creator` | 约 213.8k stars；main 活跃至 2026-12-22 | `python <dir>/scripts/quick_validate.py <skill>`（需 PyYAML）；`package_skill.py`；`python -m scripts.run_eval`（触发评测）；`run_loop.py`；`aggregate_benchmark.py` | 创建、任务评测、A/B 盲比较、description 触发优化的权威基线。不提供 `init_skill.py`；任务评测与触发评测分离 |
| [agentskills/agentskills](https://github.com/agentskills/agentskills) `skills-ref` | 约 28.6k stars；Apache-2.0；PyPI 0.1.1 | **`uvx --from skills-ref agentskills validate <dir>`**（已实测）；另有 `read-properties`、`to-prompt` | 开放规范官方参考校验器。规范网页写的 `skills-ref validate` 命令名在 PyPI 0.1.1 下不可用，本工作台文档与脚本按实测命令修正 |
| [openai/skills](https://github.com/openai/skills) | 约 30.9k stars；2026-10-28 推送 | `.system/skill-creator/scripts/` 下 `init_skill.py`、`quick_validate.py`、`generate_openai_yaml.py` | Codex skill 与 `agents/openai.yaml` 官方模板来源；`init_skill.py` 出自这里（或部分第三方变体），不要挂在 Anthropic 名下 |
| [vercel-labs/skills](https://github.com/vercel-labs/skills) | 约 45.8k stars；MIT；2026-12-29 推送；npm `skills` 1.13.1 | `npx skills find [query]`（实测非交互可用）；`npx skills add <source> --skill <name> -a <agent>`；`npx skills list` / `check` / `update` / `remove` / `use` / `init`；`skills-lock.json` 锁 commit SHA 与内容哈希 | 跨宿主 CLI 安装器与注册表入口，支持锁文件哈希与固定 commit。注意：`find` 走 skills.sh 生态；`add` 会写目标 skills 目录，默认让用户确认目标与范围 |
| [alchaincyf/darwin-skill](https://github.com/alchaincyf/darwin-skill) | 约 7.5k stars；MIT；master 活跃至 2026-12-24，**v3.0.3** | `python <dir>/scripts/darwin.py check <目录>`（E0 零 token 体检）、`darwin.py pair ...`、`darwin.py tally ...` | **直接上游演进源头**：本包现有 9 维、棘轮、AP 黑名单来自其 2.x，但上游 3.0 已改为行为棘轮（盲评实跑产出去留、9 维只诊断、dev/holdout 分离、E0–E3 证据阶梯、平局给更短版、复制 skill 快照时剔除测试文件防答案泄漏、description 改动走触发测试裁决）。本包 v6 吸收其核心思想并用自研纯标准库 `ratchet.py` 落地 |
| [NVIDIA/SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator) | 约 5.2k stars；Apache-2.0；2026-12-29 推送；PyPI `skillevaluator` | `uv tool install --python 3.13 skillevaluator`；`skillevaluator quality-check <dir>`（免 key）；`skillevaluator harness-check <dir>`；`skillevaluator validate <dir> --tiers 1` | ACES 官方开源实现：Tier 1 静态（500+ 规则、Harness Check、SkillSpector/Gitleaks/Bandit/Semgrep 等扫描器），Tier 2 语义去重/冲突（embedding+LLM），Tier 3 Harbor Docker 沙箱双臂实跑 Skill Lift。重依赖与 Docker/模型 key 门槛较高，作为**可选外部深度评估器**，不强制内置 |
| [microsoft/SkillOpt](https://github.com/microsoft/SkillOpt) | 约 20.4k stars；MIT；2026-12-30 推送 | 轨迹驱动文本空间优化、验证门控更新、产出 `best_skill.md` | 优化研究框架代表；需训练任务集与模型调用预算。结合 JetBrains 复现经验看，验证集选择与运行方差控制比优化器名字更关键 |
| [cisco-ai-defense/skill-scanner](https://github.com/cisco-ai-defense/skill-scanner) | 约 2.95k stars；2026-12-23 推送 | `uv tool install cisco-ai-skill-scanner`；离线核心扫描 `skill-scanner scan <dir>`；推荐策略 `skill-scanner scan <dir> --use-llm --policy low-noise --fail-on-severity high` | 多引擎（YAML 规则 + YARA-X + Python AST/数据流 + CEL 关联 + 可选 LLM judge）。官方公布：规则单独召回约 **8%**；推荐 LLM 策略召回 **50.3%–66.7%**、误报 **7.2%–15.4%**（F1 64.9%–75.5%）。说明任何单一自动扫描都不能承诺“绝对安全”，需分层+人工复核 |
| [wshobson/agents](https://github.com/wshobson/agents) `plugins/plugin-eval` | 仓库约 44.3k stars；MIT；插件目录独立 pyproject（Python >=3.12） | 先 `cd <repo>/plugins/plugin-eval` 再 `uv run plugin-eval score <path> --depth quick`（静态零模型）/ `--depth standard`（需 `uv sync --extra llm`）；`certify` 为深层认证 | 未发布 PyPI。静态层真实是 **6 个 flag** + 按个数 `max(0.5, 1-0.05*n)` 乘子；本包此前编造的 11 个 PE 编号与扣分比例已剔除，文档改为如实说明真实命令与规则并标为可选外部工具 |
| `skilllint`（PyPI） | 实测 1.27.1，可 `uvx` 运行 | `uvx --from skilllint skilllint check <dir>`（还有 `rules`、`rule`、`docs` 子命令） | 静态检查器，实测发现本包主文档 14,781 tokens（SK007）。但其 `SK005` 触发短语表偏英文（把中文“当用户提到…时触发”误判为缺触发词）、`FM004` 不偏好 `|` 多行写法——**作为辅助参考而非唯一真理**，中文触发靠触发评测实跑验证 |
| `caliper-eval`（PyPI，[pypi](https://pypi.org/project/caliper-eval/)） | 实测 PyPI 存在（搜索返回 0.27.4，2026-12 发布） | `/grill-skill`、`/evaluate-skill`、`/hillclimb-skill`（或对应 CLI） | 亮点方法：先测评测噪声、先跑消融基线（不带 skill 能否做对）、留出 1/3 任务做 held-out，只有 held-out 同步改善才保留改动（防止“过拟合测试题”）。本包吸收其 held-out + 噪声意识进方法论文档，不强制安装 |
| `skillprobe`（PyPI，注意与论文同名不同物） | PyPI 0.5.0 | `pip install skillprobe` 后按场景 YAML 跑 Claude Code / Cursor 子进程 | 用真实 CLI 子进程在隔离工作区跑多轮场景并断言文件状态，支持测试多 skill 组合交互。适合有对应 CLI 的环境做 E2/E3 外部实测补充，需付费模型额度，非必需 |

### 5.3 综合最新方向提炼（本次升级采用的方法论主线）

1. **从“文档写作规范”转向“执行效用证据”**：静态规范检查（E0）与 9 维读评（E1）保留但降级为“发现问题与排优先级”；改动去留由**配对实跑 + 盲评产出 + 客观检查项无回退 + 留出集验收**决定（E2/E3）。
2. **必要性优先、删除优先、紧凑聚焦**：SkillsBench 证明面面俱到（+0.7pp）远逊于紧凑标准（+19.0~21.5pp），SkillLens 证明领域具体的失败机制与可执行对策优于抽象流程口号。检查点、黑名单、确认环节按**真实脆弱性与不可逆性**配置，不搞“全家桶模板凑分”。
3. **触发与执行解耦评测**：description 决定“选不选得中”，正文与脚本决定“做得对不对”。两类改动分别用触发查询集（含近邻负例与相邻技能竞争）与任务执行集（含 dev/holdout）裁决；测试 checks/assertions 不对执行者暴露。
4. **规模化管理与路由健康**：技能库到数百个时路由召回显著坍缩。管理工具必须能审计物理重复安装（Junction 去重）、同名/近似名冲突、描述高重叠兄弟技能、总描述目录预算占用，并给出收窄描述/合并退役/显式预选建议。
5. **安全从关键字清单转向分层语义与组合风险**：静态规则做底线拦截（凭据外传、混淆执行、篡改权限配置、明确提示注入后门），语义层查“描述说 A 实际做 B”的过度声明与影子功能，组合层按线性规则集推演技能×MCP×权限链路，结论区分恶意、条件可用、不安全编码与良性敏感操作，不承诺 100% 检出。
6. **确定性逻辑脚本化 + 诚实降级**：能用脚本确定执行的（校验、打包、原子部署、两段回收、盲评打乱与计票、棘轮判定）不让 LLM 现场即兴写正则或命令；无子代理/无网络/无第三方包时显式降级并标清证据等级，绝不伪造多评委共识或 E2 实测结论。

---

## 六、本次 v6.0.0 修复映射（详见方案书与 CHANGELOG）

| 审查问题组 | v6.0.0 落地动作 | 验证方式 |
|------------|-----------------|----------|
| PS5.1 崩溃、PS/Bash 双份漂移、marker 编码污染 | 全部逻辑收进纯标准库 `.py`；`.ps1` 纯 ASCII 薄包装、`.sh` 薄包装，兼容旧参数别名 | PS 5.1 / PS 7 / Git Bash 子进程实测 |
| 冷静期误删、`-mtime +7` 差一天、时间戳碰撞嵌套 | `staged_epoch` 精确秒级比较、原子写 marker、碰撞序号、拒符号链接/重解析点、拒危险根与规范后绕过、非 TTY 无 `--yes` 拒绝 | 隔离临时目录 30 天旧 mtime 回归测试 + 临界秒测试 + 逃逸攻击测试 |
| `release-clean` 原地破坏、`CHANGELOG.md` 被删、代码块示例被改 | 改为只读源的非破坏构建导出（文件夹/zip/独立子技能闭包），检查模式 fail-closed 报具体行号 | 导出前后源目录全树 SHA256 不变断言；代码块示例不变断言 |
| `Copy-Item` 嵌套与残留、无备份删除 | `deploy_skill.py` 干净暂存 + skills 目录外备份 + 原子交换 + SHA256 核验 + 失败自动回滚 | 二次部署测试（目标无 `demo/demo`、无 `stale.txt`）、模拟故障回滚测试 |
| 门禁假绿/假红与安装位死锁 | 重写 `gates/check.py`：`spec`/`claude-code` 双档全约束、`--export-target`（可重复）显式核对导出位、包根相对路径解析、评分/安全词表一致性与 `metadata.version` 单一版本源、官方 `expectations` 与 `trigger_evals` schema 校验、代码无 emoji 检查 | 扩充 unittest/pytest 测试，正反两侧断言 + 外部 `agentskills validate` 对照 |
| 搜索命令失效、无超时、URL 编码 | 新增 `scripts/skill_search.py`（并发 urllib、超时、编码、JSON 解析、GitHub 有效查询、单源失败降级），辅以实测 `npx skills find` 与 gh 鉴权代码搜索（先探测） | mock 单测 + 真实 SkillsMP/GitHub/CocoLoop/npx 实测 |
| 大技能库路由坍缩无工具 | 新增 `scripts/catalog_audit.py`（物理路径/Junction 去重、同名冲突、Levenshtein 与形近字符、保留名、CJK bigram+英文词重叠、描述预算估算） | 单测覆盖构造样本 + 本机真实技能库只读运行 |
| 静态分棘轮与伪多评委 | `rubric/*` 全面重写为 E0–E3 证据阶梯 + 行为棘轮 + 必要性原则 + dev/holdout 与触发评测分离；`scripts/ratchet.py` 固定裁决 | `ratchet.py` 单元测试覆盖 keep/revert/平局更短/检查项回退一票否决 |
| 平台路径、fork、8KB、init_skill、skills-ref、plugin-eval 错误 | 新建唯一权威 `knowledge/official-spec.md`（删除两份重复过时副本）并全面订正各流程文档与 README；`CHANGELOG.md` 承接全部版本记录 | `gates/check.py --level strict` + `agentskills validate` + `skilllint check` + 人工逐项核对 |

> 注：本报告只记录已核实的事实与明确标注的判断；所有临时复现均在系统临时目录完成并已自动清理，未修改任何真实安装位。

---

## 附录 A：实施阶段追加核实的历史 v5.4.0 静态缺陷（补入审查账本）

以下问题在对照旧脚本与外部工具时追加核实（部分已在前文复现逻辑中覆盖，现单列成项便于审阅），均已在 v6.0.0 中消除并有回归测试锁定：

1. **Bash 清理脚本先删文件再统计空间**：旧 `source-cleanup.sh` 清理流程在删除目录后才计算磁盘占用，导致“释放空间”结果恒为 0（静态代码顺序可证）。v6 统一在 `source_cleanup.py` 的 `dir_size_bytes()` 先算大小、删除后再累加 `freed_bytes`，单测断言释放字节数大于 1000 且非 0。
2. **`.trash` 内非受管目录清理边界不严与根路径尾斜杠绕过隐患**：旧 `source-cleanup.ps1` 对 `.trash` 下缺少合法标记或标记键值不完全匹配的目录过滤不严，且 `--root` 传带尾斜杠的路径可能绕过根目录安全性判断。v6 统一用 `Path.resolve()` 规范化，拒绝盘符根、主目录、cwd 本身、git 根、Skill 根，要求标记精确 `marker` 键值与 `status=staged` 才进入 purge 候选；测试验证了 `.trash` 内无标记目录在 `purge --yes --older-than 0` 下原样保留。
3. **Windows PowerShell 5.1 重写标记文件时附加 BOM 与 CRLF**：除主报告已记录的正文编码问题外，实测 PS 5.1 调用旧清洗脚本会把 `.skill-workspace-source` 重写为 UTF-8 BOM（`EF BB BF`）加 CRLF，触发其他工具把 BOM 当首行字符读入。v6 所有写入统一走 Python `atomic_write_bytes`（UTF-8 无 BOM + LF），PS 5.1 子进程实测标记字节前后一致。
4. **`skills-ref` 0.1.1 对 `metadata` 类型的宽容与规范文本差异**：开放规范文本要求 `metadata` 为 string -> string 映射，但实测 `skills-ref` 0.1.1 `agentskills validate` 对非字符串的 `metadata` 值放行。因此本包在 `knowledge/official-spec.md` 如实记录这一差异，门禁 `spec` 档主动对非字符串 `metadata` 值报错以兼容更严格的下游解析器，并在 `claude-code` 档放宽（Claude Code 官方允许 map 内更灵活标量但非 map 会整体丢弃）。


---

## 附录 B：后续真实模型运行中追加观察到的 v5.4.0 行为佐证（局部样本，非完整 E2）

在完成静态审查后，曾有一轮未经单独许可启动、随后被用户立即叫停的真实模型测试（已全面终止，投票阶段从未运行）。对其中已落盘的 v5.4.0 指导产物做纯本地离线核验，发现三条对原审查结论形成实证补充的事实（详情见验证报告第九节）：

1. **P1-3（正则清洗危险）获模型自证**：执行 `case3_release` 的模型在其 `release_notes.md` 中明确写出“未执行提供的清洗脚本：其 version 正则作用于全文，可能误删正文 YAML 的空值键”，转而手工复制。即 v5.4 自带脚本的正则危险性高到连执行模型都选择绕开。
2. **P1-4 / P1-3（剥版本与原地改源）在真实执行中发生**：同一模型在 `case4_deploy` 中照搬 v5.4 的发布清洗规程，把**源目录** `src-skill/SKILL.md` 里的 `metadata.version` 字段删除、把标题版本号去掉后再部署，导致源文件字节被改（v5.4 原规程把发布清洗描述成可作用于工作流的步骤，未建立严格的“源目录只读”契约）。而在 `case3` 手工导出时它又把 `CHANGELOG.md` 一并排除。
3. **基线在强模型手里的能力上限不应低估（客观平衡视角）**：同一基线在 `case1_security` 安全审查（3/3）、`case7_cleanup`（2/2）和 `case2_dev` 新 skill 写作（产物过官方 `agentskills validate` 与 strict spec 门禁）上表现良好，`case5_ratchet` 的建议也未盲信静态分。因此本审查报告对 v5.4 的核心指控应准确收敛为**其自带脚本与规程在工程边界上的确定性缺陷（源可写、版本可剥、脚本不可信、PS 5.1 不兼容、冷静期失真）**，而不是“任何模型用旧版都完全做不出正确产物”。
