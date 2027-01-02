# super-frontend-design

前端设计全流程 skill：两段访谈夹知识调研 → 方向卡选定 → 三大契约落地 → 十道门禁 → 完工闸 3 轮收工 → 视觉闭环复检 → 交付。

- **当前版本**：`2.32.0`（门禁编排收口：gates_all 按 gates.json 跑全十道、finish_gate 不吃失败项、audit 新增 gates-wiring 与正文版本标注检查）；开发态，不是发布态
- **开发位**：本目录（`skill开发/.agents/skills/super-frontend-design/`，全仓唯一入库的 skill）
- **发布位**：`skill开发/releases/sfd-release/super-frontend-design/`（独立仓库，分支 `main`，origin = 专仓 `harryopo/super-frontend-design`）
- **部署位**：`~/.zcode/skills/super-frontend-design`（≡ `~/.agents`，Junction 同位）

## 目录

| 路径 | 内容 | 数量 |
|------|------|------|
| `SKILL.md` | 主入口：流程、播报协议、门禁清单、契约定义 | 665 行 |
| `subskills/` | 分阶段子技能：design-context / research / creative / design / critique / review / refine / theme / animate / learn | 10 |
| `references/` | 知识库：设计理论、图文工艺、视觉闭环、审查维度等，按需加载 | 43 |
| `scripts/` | 工具脚本：10 个门禁脚本 + `gates_all.py` 编排器 + `finish_gate.py` 收工闸 + `run_evals.py` 评测集回归 + `search.py` / `random_draw.py` / `apca_contrast.mjs` | 16 |
| `rules/` | `gates.json`（门禁清单，唯一计数源）、`policy.json`（阈值）、`slop-table.json`（判定表）等契约规则 | 5 |
| `themes/` | 主题预设 | 10 |
| `templates/` | 产物模板（含 `pass-data.example.yaml` 契约字段链实例样本）与 `sfd-tools` | 13 |
| `tests/` | 门禁契约测试与 mutation 测试 | 19 |
| `evals/` | `evals.json`：评测用例；`run_evals.py` 做结构/路由/引用三层回归（audit 内接同一逻辑） | 92 条 |
| `.github/` | CI：push/PR 自动跑 audit + 评测集回归 + 契约测试 + mutation 红队 | 1 |
| `dev-docs/` | 开发文档：`CHANGELOG.md`（版本账 v2.20–v2.32）、`absorption-records.md`（开源吸收台账） | 3 |
| `canvas-fonts/` | 画布字体资源（不入库） | 81 |

## 十道门禁

清单唯一来源是 `rules/gates.json`。文档里写「N 道门禁」必须等于该文件条数，`audit_integrity.py` 的 `check_gate_inventory` 会查。

| # | id | 脚本 | 何时跑 |
|---|----|------|--------|
| 1 | audit-integrity | `scripts/audit_integrity.py` | 改过本 skill 任何文件 |
| 2 | slop-scan | `scripts/slop_scan.py` | 产出 UI 代码 |
| 3 | signature-check | `scripts/signature_check.py` | 产出 UI 代码 |
| 4 | composition-check | `scripts/composition_check.py` | 产出 UI 代码 |
| 5 | state-check | `scripts/state_check.py` | 产出 UI 代码 |
| 6 | token-lint | `scripts/token_lint.py` | 产出 UI 代码 |
| 7 | structure-lint | `scripts/structure_lint.mjs` | 产出 UI 代码（需仓库根 `.sfd-tools`） |
| 8 | render-probe | `scripts/render_probe.py` | 产出 UI 代码（Playwright 离线） |
| 9 | visual-diff | `scripts/visual_diff.py` | 有参考图时 |
| 10 | layout-scan | `scripts/layout_scan.py` | 产出页面 HTML（L1-L12） |

编排层：`scripts/gates_all.py <产物> [--complexity 档] [--deep] [--reference 图] [--apca]` 直接遍历 `rules/gates.json` 逐道执行全部十道，逐道打印 `[PASS]` / `[FAIL]` / `[UNAVAIL]`（必跑闸环境不可用，不算通过）/ `[SKIP]`（仅 optional 闸允许）/ `[N/A]`（visual-diff 未给参考图）；`RUNNERS` 与 gates.json id 双向对账由 audit 的 `gates-wiring` 检查强制（`--self-audit` 保留为兼容别名，audit 现在每次都跑）。收工层：`scripts/finish_gate.py` 解析上述状态行判收工——exit 0 只给零 FAIL 零 UNAVAIL 的轮次，`[SKIP]`/`[N/A]` 在摘要里点名，gates_all 退出码非 0 却解析不到失败项时 fail closed；3 轮上限，Claude Code 可挂 hooks.Stop。它是收工闸不是第十一道门禁。

## CI

`.github/workflows/ci.yml`（随发布仓同步）：push / PR 自动跑 audit_integrity + run_evals + 10 套纯 Python 契约测试 + mutation 红队。需 Playwright / node / Pillow 的检查不进 CI（测试脚本自身输出 SKIP 语义）。

## 快速验证

```powershell
cd skill开发
python .agents/skills/super-frontend-design/scripts/audit_integrity.py       # 结构自检，应 findings=0 checks_passed=46
python .agents/skills/super-frontend-design/scripts/run_evals.py              # 评测集三层回归（结构/路由/引用）
python .agents/skills/super-frontend-design/scripts/gates_all.py <产物路径> --complexity moderate  # 十道编排，末行 RESULT: PASS/FAIL
python .agents/skills/super-frontend-design/scripts/finish_gate.py <产物路径> --complexity moderate  # 收工闸（解析逐闸状态，exit 0 才许收工）
```

退出码语义：`0` 通过，`1` 未通过，`2` 没扫到东西或参数拼错（**不算通过**）。任一非 0 不得声称已修好。

## 前置依赖（缺啥装啥，别默认环境已配好）

| 依赖 | 谁需要 | 安装 |
|------|--------|------|
| Playwright + Chromium | render-probe、layout_scan --deep、视觉闭环截图 | `pip install playwright && playwright install chromium` |
| Pillow + numpy | visual-diff | `pip install pillow numpy` |
| Node 22 + `.sfd-tools`（colorjs.io / stylelint / html-validate） | structure-lint、render_probe --apca | `cp -r templates/sfd-tools <仓库根>/.sfd-tools && cd <仓库根>/.sfd-tools && npm install --ignore-scripts` |

缺 Playwright 或 Pillow 时，对应门禁记 `[UNAVAIL]`（不算通过）并在摘要里点名，装好再复跑。

## 文档导航

| 想了解 | 看哪 |
|--------|------|
| 流程怎么走、契约怎么定 | `SKILL.md` |
| 每个版本改了什么 | `dev-docs/CHANGELOG.md` |
| 吸收了哪些开源设计 | `dev-docs/absorption-records.md` |
| 接手状态、历史断点、已知缺口 | `skill开发/docs/super-frontend-design-交接文档.md` |
| 分支与提交流程 | `skill开发/docs/BRANCHES.md` |
| 工作区目录规则 | `skill开发/docs/WORKSPACE.md` |

## 发布

1. 稳定线打 tag：`git tag -a sfd-v<version> <commit> -m "<说明>"`
2. 同步到 `releases/sfd-release/super-frontend-design`（该仓库自带 remote，独立提交）
3. 同步两处部署位，核对 `SKILL.md` frontmatter 的 `version:` 与文件哈希一致

> 工作区的目录规则、Mimosa 门禁行为、多项目共存约束见 `skill开发/README.md`，本文件不重复。

> AI生成
