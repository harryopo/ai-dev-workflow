# super-frontend-design 交接文档

> 面向接管本 Skill 的 AI Agent。初稿 2026-10-24，**2026-12-09 按仓库现状重校**（版本、门禁数、目录树、git 状态、发布位路径均已对齐实测）。
>
> **当前版本 `2.28.0`**（多端适配层）。版本线：v2.17.0 美学思考层 → v2.18.0 图文处理与海报化手法库 → v2.19.0 learn 子技能（学习与复刻层）→ v2.20–v2.22 调研重构与四文件分流瘦身 → v2.23.x 视觉验证闭环 → v2.24 对话式智能路由 → v2.25 modern-web-guidance 双层接入 → v2.26 竞品超越吸收（新增第 10 道门禁 `layout_scan`）→ v2.27 多端适配层 → v2.28 适配领域调研吸收。逐版明细见 `dev-docs/CHANGELOG.md`。
>
> **git 状态**：v2.20–v2.28 九版已于 2026-12-09 落盘（提交 `7b7d82a`），`master` 与历史线 `agent-memory` 的分叉已合并（`acfce78`），tag `sfd-v2.19.0` / `sfd-v2.28.0` 已打。本地 `master` 领先 `origin/master` **24 个提交，未推送**——推送与远程分支清理见 `docs/BRANCHES.md` §六，未获授权前不要自行 push。
>
> **发布位已迁移**：`.sfd-release/super-frontend-design/` → **`releases/sfd-release/super-frontend-design/`**（独立仓库，分支 `super-frontend-design`，与自身 remote 同步，当前内容 v2.19.0）。旧路径已不存在。
>
> **版本账载体已迁移**：`version-log.md` + `RELEASE-NOTES.md` → **`dev-docs/CHANGELOG.md`**（v2.20 起）+ `dev-docs/absorption-records.md`（开源吸收台账）。skill 根目录已无前两个文件，见 §1 的规则变更。
> 本文只写「运行必需 + 硬性规则 + 踩坑」，不复述 SKILL.md 内容。SKILL.md 才是唯一权威入口。

---

## 0. 30 秒速览

- **是什么**：把「AI 生成的前端为什么有 AI 味」这个主观问题，拆成可机检失败的 Skill。核心手法是**三层契约**（签名 / 构图 / 状态），每层都是「先声明、后实现、再机检、终审人工核质量」。
- **在哪**：开发真源 `<工作区>/.agents/skills/super-frontend-design`（CLAUDE.md §1 例外，历史固化，本仓库 git 跟踪）；安装副本 `~/.agents/skills/super-frontend-design`（宿主实际加载的那份）。
- **当前规模**：主 SKILL.md 650 行 + 10 subskills + 43 个 references + 14 个 scripts + 10 themes + 86 条 evals + 11 个契约测试脚本（+4 夹具）。
- **质量基线**：audit_integrity **42 项 checks PASS**（2026-12-09 实测，`findings=0`）；audit_gate_red mutation 套件历史上 39–40 条全检出（本轮未复跑）；门禁契约测试历史全绿（本轮未复跑，见 §10 的时效说明）。
- **两条最重要的规则**：① 版本号唯一真值源是主 SKILL.md frontmatter，正文禁写任何 `vX.Y` 标注（CLAUDE.md §10）；② 改完必须同步安装副本并 `diff -rq` 校验，**没有自动同步机制**。

---

## 1. 版本治理规则（硬性，违反 = 审查不通过）

| 规则 | 内容 |
|---|---|
| **版本号唯一真值源** | 主 `SKILL.md` frontmatter 的 `version:`。子技能 frontmatter **不写** `version:`（v2.9.1 起全部删除，`audit_integrity` 的 `check_version_fields` 强制对账）。 |
| **三处必须一致** | 主 SKILL.md frontmatter / `evals/evals.json` 的 `version` / README 徽章。audit 会查。 |
| **双日志** | v2.20 起改为 `dev-docs/CHANGELOG.md`（版本账，按版本分节）+ `dev-docs/absorption-records.md`（开源吸收台账：从哪个项目吸收了哪条机制）。旧的 `version-log.md` / `RELEASE-NOTES.md` 已迁入 `dev-docs/`，skill 根目录不再有这两个文件——文档里若见到旧路径，视为过期。CLAUDE.md §10 关于「不用 CHANGELOG.md」的例外已随此次迁移失效。 |
| **正文纯净** | SKILL.md 与 subskills **禁写**版本演进史、"vX.Y 新增"、章节标题括号里的版本号。版本历史只进上面两份日志。`a755728` 就是专门清这个的（18 处）。 |
| **数字口径** | 文档里凡出现计数（门禁数、检查项数、references 数、铁律数），要么让 audit 能对账，要么**指向文件**（如「判定表见 `rules/slop-table.json`」）——直接写死数字会被 audit 的 cross-claim 检查误判成口径漂移而 FAIL。 |

---

## 2. 架构：三层契约机制（这个 skill 的核心设计）

### 2.1 设计哲学

每一层契约都是同一个套路的复用：**把一个原本只能靠"感觉"判断的质量声明，变成机检可失败的硬约束。**

| 层 | 版本 | 把什么变成了可机检失败 |
|---|---|---|
| 签名契约 | v2.11.0 | 「20% 独特选择」从孤儿条款变成全流程可判定检查 |
| 构图契约 | v2.12.0 | 「层级失焦」从主观评价变成六要素对账 |
| 状态契约 | v2.13.0 | 「只能演示 happy path」从半成品感慨变成派生表校验 |

**共同结构**：research 产出字段 → creative/design 消费并落地 → 专用脚本校验 → review 人工核质量。四步缺一步，该层就退化成"文档里写了但没人管"。

### 2.2 契约数据流（pass-data.yaml 字段链）

```
research ──► signature-candidates（第 1/4 轮调研）+ interaction-complexity（问题 8 映射，五档）
                │
creative ──► direction-candidates[].signature（每个方向绑定签名，签名相同 = 方向相同）
                │
theme ──────► 签名专属 Token（--font-mono / --metric-strip-height 这类）
                │
design ─────► Step 1.5 选 macrostructure
                ├── 签名落地（不可跳过）→ /* signature: */
                ├── Step 1.6 构图契约 → /* composition: */ 六要素
                └── Step 1.7 状态契约 → /* states: */
                │
门禁 ────────► signature_check / composition_check / state_check
                │
review ──────► #12 签名可识别性 / #13 构图契约一致性 / #14 状态覆盖完整性
```

**`interaction-complexity` 五档派生表**（`references/state-contract.md`）：

| 档位 | 必须声明并实现的状态 |
|---|---|
| `static` | **豁免**（明确不要求，防止训练出"为过门禁堆标记"的反向作弊） |
| `basic` | error, success |
| `moderate` | loading, empty, error |
| `complex` | loading, empty, error, no-permission |
| `app` | loading, empty, error, success, no-permission |

**双载体规则**：契约标记同时认 `/* xxx: */`（CSS 块注释）和 `<!-- xxx: -->`（HTML 注释）。Tailwind v4 / 单文件 HTML 项目没有独立 CSS 文件，只认 CSS 载体必然误判——v2.12.0 就踩过这个坑。

### 2.3 十道门禁（`rules/gates.json`）

| # | id | 脚本 | 何时跑 |
|---|---|---|---|
| 1 | audit-integrity | `audit_integrity.py` | 改过本 Skill 任何文件 |
| 2 | slop-scan | `slop_scan.py` | 产出 UI 代码 |
| 3 | signature-check | `signature_check.py` | 产出 UI 代码 |
| 4 | composition-check | `composition_check.py` | 产出 UI 代码 |
| 5 | state-check | `state_check.py` | 产出 UI 代码（`--complexity` 取 pass-data 的档位） |
| 6 | token-lint | `token_lint.py` | 产出 UI 代码 |
| 7 | structure-lint | `structure_lint.mjs` | 产出 UI 代码（可选；需项目本地 `.sfd-tools`） |
| 8 | render-probe | `render_probe.py` | 产出 UI 代码（需 Playwright） |
| 9 | visual-diff | `visual_diff.py` | 有参考图或基线截图时 |
| 10 | layout-scan | `layout_scan.py` | 产出页面 HTML（v2.26.0 新增：字块重叠/裁切/行高/字号/横向出界等版面硬伤闸） |

`scripts/gates_all.py` 是编排器，按序调用上表全部门禁并汇总成一行 `RESULT:`；它自身不计入道数。

SKILL.md 与 review 里写的「十道门禁」必须等于这里的条数，audit 的 `check_gate_inventory` 会查。**任何文档写「九道」都是 v2.26.0 之前的口径，已过期。**

---

## 3. 目录结构与关键文件

```
super-frontend-design/            # 197 文件（不计 canvas-fonts 外的运行时目录）
├── SKILL.md                  # 主入口 + 唯一版本真值源（650 行，frontmatter version: 2.28.0）
├── README.md                 # 本 skill 的入口说明（目录/门禁/发布/文档导航）
├── dev-docs/                 # 开发文档（v2.20 起）
│   ├── CHANGELOG.md          # 版本账 v2.19 → v2.28 逐版
│   ├── absorption-records.md # 开源吸收台账
│   └── README.md
├── evals/evals.json          # 86 条评测（audit 会对账其 version 字段）
├── rules/
│   ├── gates.json            # 十道门禁清单（唯一计数源）
│   ├── policy.json           # APCA 对比度阈值等策略值
│   └── slop-table.json       # 可静态判定的反 AI 味条目
├── references/               # 43 个 md（含 design-systems/ 子目录）
│   ├── composition-contract.md   # 构图六要素 + 视觉重心三级规则 + 载体三行表
│   ├── state-contract.md         # 状态契约字段表 + 派生表 + static 豁免 + 落地证据判据
│   ├── slop-test.md              # 56 条 hallmark 人工清单
│   ├── visual-loop.md            # 视觉验证闭环（v2.23）
│   └── review-dimensions.md      # 审查维度
├── scripts/                  # 14 个
│   ├── audit_integrity.py    # 21 个 check_* 函数，42 项 checks
│   ├── gates_all.py          # 全量门禁编排器
│   ├── layout_scan.py        # 第 10 道门禁（版面硬伤）
│   ├── composition_check.py / signature_check.py / state_check.py
│   ├── slop_scan.py / token_lint.py / visual_diff.py / render_probe.py
│   └── structure_lint.mjs / apca_contrast.mjs / search.py / random_draw.py
├── subskills/                # 10 个：animate creative critique design design-context learn refine research review theme
├── tests/                    # 11 个测试脚本 + 4 个夹具（design_contract.md / slop_*.html / token_*.css|html）
├── templates/                # 含 sfd-tools/（structure_lint 的依赖模板）
├── themes/                   # 10 个主题
└── canvas-fonts/             # 画布字体（不入库）
```

**`scripts/audit_integrity.py` 的 21 个 check**：paths / orphans / counts / subskill_claims / index_numbers / index_completeness / cross_claims / denominators / part_claims / fences / frontmatter / round_consistency / tools / policy_consistency / gate_inventory / layer_sum / version_fields / phase2_wiring / phase3_wiring / phase4_wiring / phase5_wiring。

**`phaseN_wiring` 系列是防"重构悄悄拆掉接线"的**——每次给机制加一层，就要在 audit 里加一个 wiring 检查，否则下个版本重构时接线会被无声拆掉。

---

## 4. 部署拓扑与同步（真实风险点）

| 路径 | 性质 |
|---|---|
| `<工作区>/.agents/skills/super-frontend-design` | **开发真源**，git 跟踪（仓库根在 `<工作区>`） |
| `~/.agents/skills/super-frontend-design` | **安装副本**，宿主实际加载，独立实体 |
| `~/.workbuddy/skills`、`~/.zcode/skills` | 都是指向 `~/.agents/skills` 的 **Junction**（路径视图，不是副本） |

**sfd 没有任何自动同步机制**。改完开发真源必须：

```bash
SRC="/d/ai/claude code/skill开发/.agents/skills/super-frontend-design"
INST="~/.agents/skills/super-frontend-design"
cp -r "$SRC/." "$INST/"
diff -rq "$SRC" "$INST" -x ".mimosa"   # 必须零差异
```

再到安装副本跑一次 `audit_integrity.py` 确认自身 PASS。**只 diff 不跑 audit 不够**——diff 只证明文件相同，不证明 skill 仍然自洽。

---

## 5. 开发工作流：改完必跑什么

```bash
PY="~/.workbuddy/binaries/python/envs/default/Scripts/python.exe"
cd <skill 目录>

# 1. 改过任何文件 → 审计（最基本的一道）
"$PY" scripts/audit_integrity.py

# 2. 改过门禁脚本本身 → 对应契约测试 + mutation 红队
"$PY" tests/test_state_check.py scripts/state_check.py      # 例
"$PY" tests/test_audit_gate_red.py .                        # 注意参数是 skill 目录

# 3. 全量基线（见 §11）
```

**铁律**：任一退出码非 0 视为未完成，不得声称已修好；退出码 2 表示根本没扫到东西或参数拼错，同样不算通过。`render_probe` 缺 Playwright 时跳过，**不作为通过证据**。

---

## 6. 测试调用约定（有一个例外，传错会假失败）

| 测试文件 | 第一个位置参数 |
|---|---|
| `test_audit_gate_red.py` | **skill 目录**（`python tests/test_audit_gate_red.py .`）——**唯一例外** |
| `test_composition_check.py` / `test_random_draw.py` / `test_signature_check.py` / `test_state_check.py` | 被测脚本路径（有默认值，不传也能跑） |
| `test_slop_scan.py` / `test_token_lint.py` / `test_visual_diff.py` / `test_structure_lint.py` / `test_render_probe.py` | 无参数 |

传错后果不同：门禁测试传 skill 目录 → 一片假失败；`audit_gate_red` 传脚本路径 → `SKILL` 指向 `scripts/`，直接 exit=2。

**mutation 红队很慢**（39 个 case，每个都要整份拷贝 + 跑一次 audit，约 1–2 分钟），别在一条命令里反复跑。

---

## 7. 两条铁律（血泪教训，各踩过一次）

### 铁律一：mutation 必须用正则，不能整段字符串替换

写 mutation 时用整段多行 `.replace()` 极易不匹配，**替换静默失败但测试显示 MISMATCH**，你会以为机制有洞。必须：

```python
re.sub(r"if not total_fields:\s*\n(\s*)hard\.append", r"if not total_fields:\n\1warn.append", src, count=1)
```

版本号、门禁数、任何计数同理——写死字面量会在下次升版时静默失效，**绿灯是假的**。

### 铁律二：存在性检查必须用完整字面量形式

audit 里查"某规则是否存在"若用裸子串 `re.search("state-absent", src)`，把 `"rule": "state-absent"` 改成 `"rule": "state-absent-note"` 后**仍能匹配**，mutation 显示 exit=0 MISMATCH（假绿灯）。必须：

```python
re.search(r'"rule":\s*"%s"' % re.escape(rule), src)
```

同名前缀的替换能骗过任何裸子串。

---

## 8. 环境

- Python：`~/.workbuddy/binaries/python/envs/default/Scripts/python.exe`（Windows venv 布局，**不是** `envs/default/bin/python`）。
- Node：`~/.workbuddy/binaries/node/versions/22.22.2-6\node.exe`（`structure_lint.mjs` 需要；它还会找项目本地 `.sfd-tools`）。
- Playwright：未装 → `render_probe` 跳过。

---

## 9. 遗留待办

1. **真实项目 dogfood 验收**（最重要）：三层契约机制至今只在构造的探针页面上验证过。需要拿一个真实项目跑完整 `research → design → review`，验证契约在真实复杂度下不会变成填表负担。**需真实项目触发，不专门排期。**
2. **现有风格重构流程**（SKILL.md §3.6）与 Phase 2/3/4/5 的 dogfood 一并验收。
3. **未推送**：本地 `master` 领先 `origin/master` **24** 个提交、落后 **0**（2026-12-09 实测；此前的 105/5 分叉已由 `acfce78` 合并消除）。远端 `git@github.com:harryopo/ai-dev-workflow.git`。推送、tag 推送与三条已并入远程分支的删除都**未执行**，命令清单见 `docs/BRANCHES.md` §六——**由项目负责人决定，不要自作主张 push**。
4. 工作区根目录的 `deep-research-ultra/`（CLAUDE.md §1：活跃开发检出，自带 .git，**不得移动/清理**）仍是 gitlink 但仓库里没有 `.gitmodules` 映射，`git submodule status` 会报 fatal；`shared/` 归属待定。
5. **结构断点（本次审查发现，未修）**：`pass-data.yaml` 在仓库内零实例（契约字段链只存在于文档，没有真实产物样本）；`audit_integrity.py` 不在 `gates_all.py` 的调用列表里（需单独跑）；`visual_diff.py` 在编排器内被硬跳过；无 CI（全仓无 `.github`）；86 条 evals 无 runner，只被 audit 读取 `version` 字段做对账。

---

## 10. 验收基线

> **时效说明**：下表是 2026-10-24 的历史基线（v2.14 时代，50 checks / 9 道门禁），**保留作为对照，不要当成当前数字**。2026-12-09 只复跑了 audit_integrity：`findings=0 checks_passed=42 RESULT: PASS`；门禁契约测试与 mutation 套件本轮未复跑。

| 套件 | 用例数 | 结果（2026-10-24） |
|---|---|---|
| `audit_integrity.py` | 50 checks → **现为 42 checks** | PASS |
| `test_audit_gate_red.py` | 40 mutations（v2.14.1 +1：数据集删除） | 全部检出 |
| `test_composition_check.py` | 22（v2.13.1 +2：注释示例） | PASS |
| `test_state_check.py` | 27（v2.14.1 再 +1：有实现零声明必拦截） | PASS |
| `test_signature_check.py` | 20（v2.13.1 +3：# 歧义源） | PASS |
| `test_random_draw.py` | 16 | PASS |
| `test_slop_scan.py` | 9 | PASS |
| `test_structure_lint.py` | 10 | PASS |
| `test_token_lint.py` | 12 | PASS |
| `test_visual_diff.py` | 13（1 skipped） | PASS |
| `render_probe` | — | 缺 Playwright，跳过 |

安装副本 193 文件 `diff -rq` 零差异，自身 audit PASS。

> 接手后第一件事：把上表重跑一遍，数字对不上说明有人改过东西没同步。

---

## 11. 给接管者的三条建议

1. **先读 SKILL.md 全文再动手**，特别是 §6 索引和 12 条铁律。这个 skill 的复杂度不在单个文件，而在"改了 A 必须同步 B/C/D"的隐式依赖网里——audit 的存在就是为了把这张网显式化，**不要绕过 audit 直接改**。
2. **加新机制时，同时加 audit wiring 检查 + mutation case + 契约测试**。三层契约每一层都是这四件套（字段/脚本/检查/测试），少一件就会在后续版本里无声腐烂。
3. **遇到"文档说一套、代码做一套"先查 audit 是否覆盖**。历史上两次真 bug（composition 不支持 HTML 载体、state_check 统计口径自欺）都是 audit 绿了但机制有洞——**audit 绿 ≠ 机制对，只是说明没人改坏它**。
