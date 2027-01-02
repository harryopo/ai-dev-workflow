# super-frontend-design 交接文档

> 面向接管本 Skill 的 AI Agent。初稿 2026-10-24；**2027-01-02 按 v2.32.0 实测重校**（版本、门禁编排语义、数字、部署位、验证基线均已对齐）。
>
> **当前版本 `2.32.0`**（门禁编排收口：十道门禁全量接线 + 收工闸不再吞失败 + 自检补洞）。
> 版本演进明细见 `dev-docs/CHANGELOG.md`（v2.20 起）与 `dev-docs/absorption-records.md`（开源吸收台账）。

---

## 0. 30 秒速览

- **是什么**：把「AI 生成的前端为什么有 AI 味」这个主观问题，拆成可机检失败的 Skill。核心手法是**三层契约**（签名 / 构图 / 状态）——先声明、后实现、再机检、终审人工核质量。
- **在哪**：
  - 开发真源：`.agents/skills/super-frontend-design`（本仓库 git 跟踪，CLAUDE.md §1 例外）
  - 安装副本：`~/.agents/skills/super-frontend-design`（宿主实际加载；`~/.zcode/skills`、`~/.workbuddy/skills` 都是指向它的 Junction）
  - 发布仓：`releases/sfd-release/super-frontend-design`（独立仓库，分支 `main`，origin = `harryopo/super-frontend-design`）
- **当前规模**：主 SKILL.md 665 行 + 10 subskills + 43 references + 16 scripts + 10 themes + 19 个 tests 文件（14 个测试脚本 + 5 个夹具）+ 92 条 evals。
- **质量基线（2027-01-02 实测）**：`audit_integrity.py` **46 checks PASS**（findings=0）；`run_evals.py` 92 条三层全绿；13 套契约测试全 PASS（需带 Pillow / numpy / playwright 的 Python 解释器）；mutation 红队 **45 例全检出**（约 10 分钟）。
- **两条最重要的规则**：① 版本号唯一真值源是主 SKILL.md frontmatter 的 `version:`，指令正文（SKILL.md + subskills）禁写 `vX.Y` 标注（audit `version-field` 强制）；② 改完必须同步安装副本与发布仓，**没有自动同步机制**。

## 1. 版本治理规则（硬性，违反 = 审查不通过）

| 规则 | 内容 |
|---|---|
| **版本号唯一真值源** | 主 `SKILL.md` frontmatter 的 `version:`。子技能 frontmatter 不写 `version:`，正文也不写 `vX.Y`（`check_version_fields` 强制对账） |
| **两处一致** | 主 SKILL.md frontmatter ↔ `evals/evals.json` 的 `version`（audit 会查；README 徽章非必需） |
| **双日志** | `dev-docs/CHANGELOG.md`（版本账，按版本分节）+ `dev-docs/absorption-records.md`（开源吸收台账） |
| **正文纯净** | SKILL.md 与 subskills 禁写版本演进史、「vX.Y 新增」、章节标题括号里的版本号 |
| **数字口径** | 文档里的计数要么让 audit 能对账，要么指向文件（如「判定表见 `rules/slop-table.json`」）；写死数字会被 audit 的 cross-claim 检查对账 |

## 2. 门禁编排与收工判定（v2.32.0 起的真实行为）

**唯一清单**：`rules/gates.json`（10 道门禁的 id / script / when / optional）。`gates_all.py` 直接遍历它逐道执行，不在脚本里另抄清单；`RUNNERS` 按 id 接线，清单有而 RUNNERS 没有（或反之）→ 编排器 fail closed，且 audit 的 `gates-wiring` 检查直接 FAIL。

| 状态行 | 含义 | finish_gate 如何判 |
|---|---|---|
| `[PASS]` exit=0 | 通过 | 计入通过 |
| `[FAIL]` exit=1 | 不合格 | 阻塞 |
| `[UNAVAIL]` exit=2（必跑闸） | 环境前提不满足（如缺 Playwright） | **阻塞，不算通过**，打印依赖安装命令 |
| `[SKIP]` exit=2（optional 闸） | 缺前提可跳过（仅 structure-lint 缺 node/.sfd-tools） | 不阻塞，但摘要里点名「未计入通过清单」 |
| `[N/A]` | 条件闸不适用（visual-diff 未给 `--reference`） | 不阻塞，但摘要里点名 |

- `finish_gate.py`：exit 0 只给零 FAIL 零 UNAVAIL 的轮次；gates_all 退出码非 0 而解析不到失败项时 **fail closed**；exit 1 继续修（`--round N`）；**最多 3 轮**，第 3 轮仍有 FAIL/UNAVAIL → exit 3 原样呈报用户；gates_all 自身异常（exit 2）判定无效。
- `audit_integrity.py`：46 项 check，含 `gates-wiring`（清单 ↔ 编排器一一对应）与 `version-field` 的正文版本标注扫描。
- 依赖：`pip install playwright && playwright install chromium`（render-probe、layout --render、视觉闭环截图）；`pip install pillow numpy`（visual-diff）；`node` + 项目本地 `.sfd-tools`（structure-lint，可选）。

## 3. 部署拓扑与同步（真实风险点）

| 路径 | 性质 |
|---|---|
| `<工作区>/.agents/skills/super-frontend-design` | 开发真源，git 跟踪 |
| `~/.agents/skills/super-frontend-design` | 安装副本，宿主实际加载，独立实体 |
| `~/.zcode/skills`、`~/.workbuddy/skills` | 指向 `~/.agents/skills` 的 Junction |
| `releases/sfd-release/super-frontend-design` | 发布仓（clean-release 形态：SKILL.md 无 version 字段、evals 无 version、README 用发布版） |

**没有自动同步机制**：改完开发真源 → 同步安装副本 → `audit_integrity.py --skill-dir <位>` 各位跑 PASS → 同步发布仓（排除 `dev-docs/`、`.mimosa/`、`__pycache__/`、`.git/`；SKILL.md 去掉 `version/name_cn/description_cn` 加 `license: MIT`；evals.json 去 version）→ 发布仓跑 audit 确认 clean-release 形态 PASS。

`~/.codex/skills/super-frontend-design` 是旧副本（v2.19.0），**未纳管**，不要当现役参考。

## 4. 改完必跑（本机实测可用）

```powershell
# 解释器：需 Pillow + numpy + playwright 的那个（本机是 Miniconda 的 python，不是缺包的 runtime python）
$py = "<带 Pillow/numpy/playwright 的 python.exe>"
cd <skill 目录>

& $py scripts/audit_integrity.py            # 46 checks，findings=0 checks_passed=46
& $py scripts/run_evals.py                  # 92 条三层回归
& $py tests/test_gates_all.py               # RUNNERS ↔ 清单对账 / 状态语义
& $py tests/test_finish_gate.py             # 收工闸契约（含 UNAVAIL 阻塞、fail closed）
& $py tests/test_layout_scan_rules.py       # L3/L4 豁免
& $py tests/test_render_probe.py            # 需 playwright
& $py tests/test_visual_diff.py             # 需 Pillow + numpy
& $py tests/test_audit_gate_red.py .        # 45 例 mutation 红队，约 10 分钟

& $py scripts/gates_all.py <产物.html> --complexity moderate --deep
& $py scripts/finish_gate.py <产物.html> --complexity moderate --deep --reset
```

退出码语义：`0` 通过，`1` 失败/不可用，`2` 参数错或没扫到东西（**不算通过**）。

## 5. 测试调用约定（有一个例外，传错会假失败）

| 测试文件 | 第一个位置参数 |
|---|---|
| `test_audit_gate_red.py` | **skill 目录**（`python tests/test_audit_gate_red.py .`）——唯一例外 |
| `test_composition_check.py` / `test_random_draw.py` / `test_signature_check.py` / `test_state_check.py` | 被测脚本路径（有默认值，不传也能跑） |
| 其余（`test_gates_all` / `test_finish_gate` / `test_slop_scan` / `test_token_lint` / `test_visual_diff` / `test_structure_lint` / `test_render_probe` / `test_run_evals` / `test_layout_scan_rules`） | 无参数 |

## 6. 两条血泪铁律（历史踩坑，仍适用）

### 铁律一：mutation 必须用正则，不能整段字符串替换
整段多行 `.replace()` 极易不匹配，替换静默失败但测试显示 MISMATCH → 假绿灯。用 `re.sub(..., count=1)` 并断言替换确实生效。

### 铁律二：存在性检查必须用完整字面量形式
裸子串 `re.search("state-absent", src)` 会被 `state-absent-note` 骗过；用 `r'"rule":\s*"%s"' % re.escape(rule)`。

## 7. 遗留待办 / 已知状态（2027-01-02）

1. **主仓 master 分叉**：本地 master 含 9 个未推送的 memory 提交，`origin/master` 多 6 个 skill-workspace 提交；本轮 sfd 提交落在基于 `origin/master` 的 `work/sfd` 分支并打了 tag `sfd-v2.32.0` 推送；把 work/sfd 并回 master 由工作区统一整理时处理（不要在脏工作区硬切分支）。
2. `~/.codex/skills/super-frontend-design` 旧副本 v2.19.0 未升级。
3. 发布仓自身没有 tag（版本 tag `sfd-v*` 在主仓）。
4. `layout-scan L11 段高漂移` 对长文档型 macrostructure（如 14 · Narrative Workflow）会报 WARN——是整屏式布局启发式，视为可接受警告并在 review 里披露。
5. 历史审查报告（`docs/super-frontend-design-*.html`）为对应版本的历史产物，不与当前数字对账。

## 8. 验收基线（2027-01-02 实测）

| 套件 | 结果 |
|---|---|
| `audit_integrity.py` | PASS，findings=0，checks_passed=46 |
| `run_evals.py` | PASS，92 条（结构 / 路由 / 引用） |
| 契约测试 13 套（含新增 `test_gates_all`） | 全 PASS（Miniconda Python 3.13，Pillow / numpy / playwright 齐） |
| `test_audit_gate_red.py` mutation | 45 例全检出 |
| dogfood：自我介绍页（`harryopo.github.io/super-frontend-design/`） | `finish_gate.py --complexity moderate --deep` → exit 0；PASS 9 · FAIL 0 · UNAVAIL 0 · SKIP 0 · N/A 1（visual-diff 无参考图）；视觉闭环 2 轮 |
| 安装副本 `~/.agents/skills/super-frontend-design` | 与开发位同步后 `diff` 零差异、自身 audit PASS |

> 接手后第一件事：把上表重跑一遍，数字对不上说明有人改过东西没同步。
