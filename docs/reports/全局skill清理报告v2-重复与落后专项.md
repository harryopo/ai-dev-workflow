# 全局 Skill 清理报告 v2 —— 重复与落后专项（2026-11-05）

> 只分析，未删除任何文件。承接《全局skill清理报告.md》（v1，2026-09-06），v1 的分层清单仍然有效。
> 本轮聚焦：注册名冲突、死链接、落后/被取代的重复 skill。

## 一、结构现状修正（与 v1 时的差异）

| 位置 | 条目 | 磁盘 | 说明 |
|---|---|---|---|
| `~\.zcode\skills` | 470 顶层条目 | **484.7 MB**（du 误报 0，PowerShell 实测） | 含 64 个链接 + 3 个非 skill 目录 |
| `~\.agents\skills` | 470 顶层条目 | 576 MB | 镜像结构，且多了两个 git 仓库实体 |
| 项目 `.agents\skills` | 295 | 33 MB | 仍是子集 |

470 = **约 390 个实体 skill** + 64 个链接 + 3 个特殊目录（`__wtest` 空目录、`academic-research-skills` 仓库、`nature-skills` 仓库）。

### 链接拓扑（v1 完全没发现的一层）

| 组 | 数量 | 指向 | 状态 |
|---|---|---|---|
| oleafly 系 | 38 | `~\.oleafly\skills\*` | ⚠️ **全部死链**（`.oleafly\skills` 已删，只剩 `research-tasks`） |
| nature 系 | 21 | `.agents\skills\nature-skills\skills\*` | 活链，同一实体在 .zcode 和 .agents 各注册 1 次 → **每条占 2 个上下文位** |
| academic 系 | 5 | `.agents\skills\academic-research-skills\*` | 活链，同样双注册 |

## 二、第 0 层：零风险直接删（本轮新发现）

### 1. 38 个死链接（最高优先级）
原目录 `~\.oleafly\skills` 已不存在，以下链接全部悬空，仍被扫描器遍历：
`citation-management`、`experimental-design`、`exploratory-data-analysis`、`hypothesis-generation`、`import-refine`、`literature-review`、`oleafly-data-analysis`、`oleafly-figure-prep`、`oleafly-latex-build`、`oleafly-literature-sweep`、`oleafly-manuscript-scaffold`、`oleafly-pre-submission`、`oleafly-related-work`、`oleafly-research-loop`、`oleafly-response-letter`、`oleafly-review-manuscript`、`oleafly-slides-and-posters`、`oleafly-verify-claims`、`openresearch`、`paper-lookup`、`pdf-to-latex`、`peer-review`、`pptx-posters`、`research-grants`、`research-lookup`、`scholar-evaluation`、`scientific-brainstorming`、`scientific-critical-thinking`、`scientific-schematics`、`scientific-slides`、`scientific-visualization`、`scientific-writing`、`statistical-analysis`、`statistical-power`、`template-generate`、`venue-templates` 等
→ 删 `.zcode\skills` 和 `.agents\skills` 里对应链接即可；不动 `.oleafly` 本身。

### 2. 垃圾残留
- `__wtest/`（空目录，测试残根）
- `harryopo-office.bak-20260902/`（两处全局各一份，v1 已列）
- `待优化skill/`（idea-to-dev 旧草稿，v1 已列）

## 三、第 1 层：注册名硬冲突 5 组（必须二选一，否则注册歧义）

| 组 | 冲突双方 | 建议保留 | 建议删除 |
|---|---|---|---|
| MinerU | `mineru` vs `mineru-document-extractor` | `mineru` | `mineru-document-extractor` |
| idea-to-dev | `idea-to-dev` vs `待优化skill` | `idea-to-dev` | `待优化skill` |
| vercel-composition-patterns | `composition-patterns` vs `vercel-composition-patterns` | 后者（原装） | `composition-patterns` |
| vercel-react-best-practices | `react-best-practices` vs `vercel-react-best-practices` | 后者 | `react-best-practices` |
| vercel-react-native-skills | `react-native-skills` vs `vercel-react-native-skills` | 后者 | `react-native-skills` |

## 四、第 2 层：落后 / 被取代的重复（"直接删"的主力）

### 1. deep-research vs deep-research-ultra（最典型）
- `deep-research`（academic-research-skills 仓库版，v2.12.1，13-agent 学术管线）
- `deep-research-ultra`（**你的自研活跃项目**，v6.88.0，2026-10 仍在开发迭代）
→ 学术 deep-research 需求已被自研版覆盖，删仓库版。注意它是仓库内子目录，随 academic 仓库整体处置（见下）。

### 2. 学术三套全家桶（65 个位次，重叠矩阵触目惊心）
| 能力 | oleafly 系（已死链） | nature 系（21 个活链） | academic 系（5 个） | 你已有的散装 |
|---|---|---|---|---|
| 文献综述 | literature-review | nature-literature-pipeline | deep-research | deep-research-ultra |
| 论文写作 | scientific-writing | nature-writing | academic-paper | paper-style-polish、latex-writer |
| 同行评审 | peer-review | nature-reviewer | academic-paper-reviewer | — |
| 审稿回复 | oleafly-response-letter | nature-response | — | — |
| 统计分析 | statistical-analysis/power | nature-statistics | — | — |
| 图表 | scientific-visualization | nature-figure | — | thesis-figure-skill |
| 幻灯 | scientific-slides | nature-paper2ppt、nature-image2ppt | — | — |
| 引用 | citation-management | nature-citation | — | — |

**建议**：三套全清。理由：① 三套功能矩阵几乎逐行互为镜像，装一套就够了；② 你的核心需求（deep research）已有自研 deep-research-ultra；③ nature/academic 都是 git 仓库，删了随时 `git clone` 回来；④ 两仓库实体（含 .git 历史、7 语言 README、tests、assets）占 `.agents` 侧约 90 MB；⑤ 每个活链 skill 双注册，22+5 个学术 skill 吃掉约 54 个上下文位。
→ 处置：删 `.zcode` 和 `.agents` 两侧的 26 个链接 + `.agents\skills\academic-research-skills`、`.agents\skills\nature-skills` 两个仓库。若想留一套，**留 nature 系删 oleafly+academic**（nature 系颗粒度更细、含中文 README），但建议先全清观察两个月。

### 3. Paseo 六件套（脱离宿主即死条目）
`paseo`、`paseo-advisor`、`paseo-committee`、`paseo-handoff`、`paseo-help`、`paseo-plugin`
→ 这是 **Paseo 桌面 agent 产品**的专属 skill，触发词全是 "Paseo / handoff / advisor"。你不跑 Paseo，这 6 个永远不会触发，纯占位。同理：`hindsight-coding-agent`（82 KB！Hindsight 编码代理的记忆插件 skill，你的记忆体系是 ZCode 内置 + 自研 super-memory，这个是外来产品的配套说明）→ 删。

### 4. 与已装插件/已有能力重复（v1 结论 + 新增）
- `github`、`gh-cli`（官方 github 插件已有全套）→ 删
- `git-commit`（官方 github 插件的 commit skill 覆盖）→ 可删
- Office 文档：手动版 `docx`/`pdf`/`pptx`/`xlsx` + 官方 documents/presentations/spreadsheets/pdf 插件 + `office-document-suite` + `officecli` + `doc-html-pdf` + `harryopo-office` → ⚠️ 先确认 `harryopo-office` 的依赖再收敛，建议保留 `harryopo-office` + 官方插件，其余逐步退场
- 页面三件套 `doc-page`/`ppt-page`/`report-page`（单页 HTML 生成，与 visualize 插件、web-artifacts-builder 部分重叠）→ 按使用频率二留一
- `deep-research`（见上）
- `qa`、`dogfood`、`debug-buttercup`、`scaffold-exercises`、`sharp-edges`、`zoom-out`、`grill-me`、`edit-article`、`superpowers-lab`、`defuddle`、`internal-comms`、`template-skill`、`sciverse`、`obsidian-vault`、`web-design-guidelines`、`writing-guidelines`（v1 第 1 层存根清单，仍有效）

## 五、第 3 层：新面孔逐个判定（本轮新增 skill）

| Skill | 大小 | 判定 |
|---|---|---|
| `super-memory` | 7 KB | ✅ **保留**（你的自研记忆工作台核心） |
| `agent-reach` | 2.6 KB | ✅ **保留**（2026-10-04 全装点亮的搜索工具集） |
| `linux-ops-ssh` | 18 KB | ✅ 保留（与 `linux-ops` 是互补非重复：一个管本地运维，一个管 SSH 远程） |
| `soul-writer` | 69 KB | 自用写作向，按需保留 |
| `software-copyright-materials` | 34 KB | 软著材料生成，实际用过就留 |
| `code-motion-video` | 14 KB | 视频四件套之一（纯代码逐帧动效）；四件套只留真正在用的（`hyperframes`/`remotion-best-practices`/`video-shotcraft` 视你实际产出决定） |
| `video-shotcraft` | 20 KB | 同上，依赖 Remotion，与 `remotion-best-practices` 绑定 |
| `feishu-board-studio` | 13 KB | 飞书画板，与 `feishu-business-diagram`、`feishu-cli-whiteboard-draw` 三选一 |
| `gc-minimal-zine-poster-v0-1` | 13 KB | 单一风格海报生成器，风格化小众，低频可删 |
| `nature-proposal-writer`（注册名 researchwrite） | — | 随 nature 仓库整体处置 |
| `academic-paper` / `academic-pipeline` / `sr-screener` | — | 随 academic 仓库整体处置 |

## 六、执行清单汇总（等你拍板）

**A 批 · 零风险（约 40 项，建议立即执行）**
1. 删两侧 38 个 oleafly 死链（`.zcode` 38 + `.agents` 侧镜像）
2. 删 `__wtest`（两侧）
3. 删 `harryopo-office.bak-20260902`（两侧）
4. 删 `待优化skill`（两侧）
5. 删 5 组注册名冲突中建议删除侧（两侧同步）

**B 批 · 低风险落后重复（约 30 项）**
6. 删 Paseo 六件套 + `hindsight-coding-agent`（两侧）
7. 删 `github`、`gh-cli`、`git-commit`（两侧）
8. 学术三套：删 oleafly 死链已含在 A；删 nature/academic 两侧链接 + `.agents` 两仓库实体
9. `mineru-document-extractor`（两侧）

**C 批 · 需你确认后再动**
10. 视频四件套取舍（code-motion-video / video-shotcraft / hyperframes / remotion-best-practices）
11. 页面三件套取舍（doc-page / ppt-page / report-page）
12. Office 文档收敛（先查 harryopo-office 依赖）
13. v1 报告第 2 层的整类删除（区块链 13、fuzz 21、安全合规 21、公司定制 19、冷门技术栈 45、书籍商业 22……）——这批量最大，等你划定工作范围

**预期效果**：A+B 两批执行完，顶层条目 470 → 约 360（实体 ~350），上下文条目从 ~1130 降到 ~700；叠加 C 批第 13 项后可到 ~150 实体 / ~450 条目以内。

## 七、操作纪律（执行时用）

- 所有删除先移入 `~\.zcode\skills\_trash\`（或单独备份目录），观察两周再真删
- `.zcode` 与 `.agents` 两侧必须同步操作，否则下次同步又长回来
- Junction/Symlink 用 `rmdir`（或 `cmd /c rmdir`）删除链接本身，**不要用 `rm -rf` 穿透到目标仓库**
- 删链接前 `git -C .agents/skills/nature-skills status` 确认无未提交修改（仓库内有你改动时先备份）

## 八、执行记录（2026-11-05 已执行 A+B 批 + Office 域拍板）

### 用户拍板结论
- **Office 文档域**：保留各家官方能力（ZCode 官方 documents/presentations/spreadsheets/pdf 插件、Codex 内置、Trae 内置）+ `harryopo-office`（主要开发项目）；其余 Office 副本删除。`doc-html-pdf` 属 Markdown→HTML/PDF 排版（非 Office 域），按白名单保留。
- 执行前验证：`harryopo-office` 对手动版 docx/pdf/pptx/xlsx、officecli、office-document-suite **零引用**（自带 scripts/templates），可安全删。

### 执行范围修正（重要）
`~\.codex\skills` 是**独立实体目录**（非链接），42 个条目与 `~\.agents\skills` 全重合（36 个 oleafly 死链 + 6 个 paseo 实体）；Codex 通过 config 直接引用 `~\.agents\skills\deep-research-ultra\server.py`。因此实际清理范围为**三个目录同步**：`.zcode\skills`、`.agents\skills`、`.codex\skills`。`~\.trae` 不存在（本机未装 Trae，跳过）。项目内 `.agents\skills`（295 个）未动（skill 开发测试用途）。

### 执行结果
- **链接删除 232 个，实体移动 29 个，失败 0**（清单 87 项 × 三目录，先 `rmdir` 链接、实体 `Move-Item` 入 `_trash`）
- 两学术仓库 git status 干净，`nature-skills`、`academic-research-skills` 整体移入 `.agents\skills\_trash\2026-11-05\`

### 清理后状态与验证
| 目录 | 清理前 | 清理后 |
|---|---|---|
| `~\.zcode\skills` | 470 条目 / 484.7 MB | **383 条目** |
| `~\.agents\skills` | 470 条目 / 576 MB | **383 条目** |
| `~\.codex\skills` | 42 条目 | 0（仅剩 `.system` 与 `_trash`） |

验证通过：oleafly 死链清零；10 个保留项（deep-research-ultra、harryopo-office、super-memory、agent-reach、doc-html-pdf、linux-ops、linux-ops-ssh、mineru、idea-to-dev、vercel-react-best-practices）全部完好；15 个已删项抽查全部消失；`.codex` 侧 `deep-research-ultra` 本就不存在（非误删）。

### 备份位置（观察两周后真删）
- `~\.zcode\skills\_trash\2026-11-05\`
- `~\.agents\skills\_trash\2026-11-05\`（含 nature-skills、academic-research-skills 两仓库实体）
- `~\.codex\skills\_trash\2026-11-05\`

### 待办（C 批剩余，等用户划范围）
- 视频四件套取舍（code-motion-video / video-shotcraft / hyperframes / remotion-best-practices）
- 页面三件套取舍（doc-page / ppt-page / report-page）
- v1 报告第 2 层整类删除（区块链 13、fuzz 21、安全合规 21、公司定制 19、冷门技术栈 45、书籍商业 22 等）
- 系统技能列表在**新会话**才刷新，本会话内的列表仍是清理前快照
