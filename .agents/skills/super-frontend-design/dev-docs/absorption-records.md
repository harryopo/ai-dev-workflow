# 开源吸收档案（absorption records）

> 开发态档案（发布包不含）。记录每次开源方案吸收的对账决策，避免重复调研。

## 已吸收

| 来源 | 时间 | 吸收物 | 落点 |
|------|------|--------|------|
| Leonxlnx/taste-skill（128.8k★ MIT，82 万安装，design-taste-frontend 2.5.1） | v2.29 | 完工闸 Stop 钩子理念（gate.mjs 3 轮上限）→ finish_gate.py；段高漂移/空视觉机检（consistency.mjs）→ L11/L12；invented facts → anti-ai-slop#15；真图三件套（photos.mjs）；重效果预算（effects.mjs WebGL≤4）→ animate Step 0.4；生意六类分诊；发牌压力测试 → design Step 1.6.5 | scripts + layout_scan + anti-ai-slop + media-craft §2.6 + animate/creative + research + design |
| VoltAgent/awesome-design-md（139.9k★ MIT） | v2.29 | 134 品牌 DESIGN.md 轻通道（按需取用，不整包纳入）+ DESIGN.md 补章对照（响应式行为/Agent Prompt Guide） | inspiration-sources §6.1 + design-system-template 11 节 + 四预设 |
| Ponytail（DietrichGebert，210k★ MIT，53 行） | v2.29 | 复用阶梯（停在第一个可用的层级）+ shortcut 注释纪律——1686 会话实测存活证据同时验证本 skill 的 500 行纪律方向 | design「复用阶梯与捷径注释」+ refine §10 |
| heydamir/unslop（18.3k★ CC-BY-4.0） | v2.19 | 去 slop 改造子模式（九层固定修复顺序） | §3.6.1 |
| GoogleChrome/modern-web-guidance（25.1k★ Apache-2.0，四方联合维护） | v2.25 | 现代特性 7 大项 + 官方指南 CLI 通道（search/retrieve/legacy-scan） | css-modern-features.md 12→19 项 + design Part 2 |
| Super前端缪斯 v19（本机 skill） | v2.26 | layout_scan L1-L10 / gates_all 编排 / 中文排版八规 / 配色结构五查 / 报告页四档 | 第 10 道门禁 + typography + craft-polish §5.5 + design-context |
| Perfect-Web-Clone 方法论（量化门表思想） | v2.19 | learn 三档 + 终态二值 + 分区修复循环 | learn 子技能 |
| Aceternity UI + Inspira UI（设计模式，非代码） | v2.0 | 动效扩展表（Shader/文字特效/3D/微交互四族） | creative 动效方向扩展 |
| 社区设计 skill ×10+（frontend-design/frontend-skill/frontend-ui/ui-ux-pro-max/web-design-guidelines/shadcn/impeccable/creative-art/canvas-design/algorithmic-art/brand-guidelines/theme-factory） | 合并期 | 各子技能主体 | 见各子技能 frontmatter "合并来源" |

## 调研后不引（决策存档）

| 来源 | 时间 | 结论 | 理由 |
|------|------|------|------|
| google-labs-code/stitch-skills 整包（18k★ Apache-2.0） | 2026-12-13 | 不引（大半已等价） | MCP 外部服务依赖；extract-design-md/site-md/enhance-prompt/react-native 对账均已等价存在于 design-context/三件套/research；remotion 走查视频用户拍板不引 |
| tasteskill 脚本发牌哲学 | 2026-12-13 | 不引（只吸收纪律层） | 布局/配色由脚本从测试过的库发牌、模型不参与——与本 skill“调研驱动 + 方向卡用户选定”核心理念冲突；发牌相关只吸收了压力测试与效果预算纪律 |
| max-sixty/Worktrunk（13k★） | 2026-12-13 | 不引 | git worktree 并行分支管理，与设计 skill 无关 |
| marvkr/better-design（592★ MIT） | 2026-11-23 | 只记录 | 能力对账全覆盖（161 色板/57 字体对/四预设/图标/门禁均已有） |
| nexu-io/open-design（109k★ Apache-2.0） | 2026-11-23 | 只记录 | 产品级重型工作区（26 代理/云端），形态与 Claude Code skill 不兼容；其 DESIGN.md 品牌契约理念已等价存在于 design-context |
| 缪斯 run_ledger 断点账本 | v2.26 | 不引 | 与 pass-data.yaml 机制重复 |
| 缪斯 65 卡卡规系统 | v2.26 | 不引 | 形态不兼容 + 违反 500 行瘦身纪律 |
| 缪斯 emoji 卡片视觉语言 | v2.26 | 不引 | 风格选择非能力差距；门禁禁 emoji 作功能图标 |

## 吸收方法论（五步流程，复用于下次）

1. 仓库定位调研（读 README/结构/star 健康）
2. 生态补搜防重复（GitHub 搜索 + awesome 列表——避免"已有的当新的引"）
3. **能力对账**（逐项 grep 既有知识库（references 与子技能）——已有/缺失两张表，只引缺口）
4. 分层决策（吸收·轻接入 / 吸收·深接入 / 只记录 / 不引）
5. 列选项交用户拍板（决策权在用户，agent 只给证据）

**吸收原则**：star 数 ≠ 适合吸收；官方联合维护 + 宽松许可证优先；先对账再动手；方法论吸收优于整包纳入。

> AI生成
