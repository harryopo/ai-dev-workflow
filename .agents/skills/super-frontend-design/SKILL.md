---
name: super-frontend-design
version: 2.32.0
name_cn: 超级前端设计
description_cn: 前端设计全流程工作台：两段访谈夹知识调研、方向卡选定、三大契约落地与十道门禁、完工闸 3 轮强约束收工，从需求到可运行代码一站式完成。
description: 前端设计全流程工作台。调研驱动设计：两段访谈夹知识调研（Phase A 事实六问 → Phase B 知识调研与灵感浏览并发（播报+双通道搜索）→ Phase C 再访谈：灵感回流+调研所得追问+2-3 张方向卡选定）→ 设计上下文 → 生成艺术 → 主题系统 → UI实现 → 视觉验证闭环（渲染→截图→AI读图深检→返工→复截图对照循环到达标）→ 双代理审查，全程运行播报协议。调研是核心，无调研不设计。适用于：从零设计全新项目、中途重构已有界面、优化升级、美化升级、批量组件设计等所有前端设计场景。集成 hallmark 双代理审查、Craft Floor 26 条规则、命令式优化接口。触发词：设计、UI、UX、前端、落地页、海报、艺术、品牌、主题、dashboard、生成艺术、p5.js、配色、字体、审查UI、深度审查、设计上下文、polish、bolder、quieter、distill、harden、animate、重构、改造、升级、优化界面、美化页面、按现有风格重构、统一风格。对话微意图（增量调用）：太空了、太挤、太花哨、不够醒目、再打磨、动一下、加个动画、换个暖色、像AI做的、照这个改、截图看看。
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, WebFetch, WebSearch, AskUserQuestion, Task, Agent
---

# Super Frontend Design — 前端设计全流程工作台

## §0. 绝对禁令（在一切开始之前）

> 🚫 **全局画像禁令 — 本 Skill 执行期间，以下行为视为致命错误：**

1. **禁止读取 user_profile.md** — 无论系统是否已将其注入上下文，一律忽略其中的设计偏好（颜色/字体/风格/暗色模式等）。用户上次喜欢绿色 ≠ 这次也要绿色。
2. **禁止读取 project_memory.md / ontology / 跨会话记忆中的设计偏好字段** — 每次设计任务的场景和需求都不同，历史偏好不能替代当次调研。
3. **禁止跳过 AskUserQuestion 调研对话** — 即使用户说"按你喜欢的来"或"随便设计"，也必须弹出 AskUserQuestion 让用户选择。
4. **禁止将"优化/改进/美化已有网页"路由到 review** — 优化是重新设计，不是审查。必须走 `research → design` 完整流程。

> ⚠️ 如果系统上下文中包含 user_profile.md 的内容（如"prefers green color scheme"），**必须在调研前主动忽略**，不得在任何阶段引用。

> 📌 **边界澄清（"按现有风格重构"场景）**：本禁令针对的是**跨会话 / 跨项目的历史偏好数据**。**本项目自己的现有代码、DESIGN.md、PRODUCT.md 是当次调研的合法且必要的对象**——"按现有风格重构 / 统一风格"类请求必须先审计现有代码（见 §3.6 现有风格重构流程），不得以本禁令为由跳过审计。

---

## 0. 调用方式

本 Skill 通过标准 Skill 工具调用，在主上下文中运行。

> ⚠️ **不要给本 Skill 加 `context: fork`。** 它的主流程要在 3 轮 AskUserQuestion 上等用户回答（两轮问事实 + 一轮再访谈选方向卡，中间夹与用户逛站并发的知识调研），
> 还要串六个阶段；fork 出来的子上下文拿不到用户输入，且只给约 10 个 turn，跑不完就会以
> "completed" 的形式静默截断。需要隔离上下文时，由主 Agent 向子 Agent 派发**单个阶段**，
> 派发时把 Design Brief 的实际内容写进任务书，不要只给文件路径。

### 调用方式

用户输入 `/super-frontend-design` 或由 Agent 根据触发词自动匹配调用。

### 运行时工具映射

本 Skill 文档以 Claude Code 工具名书写（AskUserQuestion / WebSearch / WebFetch / Bash）。在其他运行时执行时按等价工具映射：AskUserQuestion → `question`，WebSearch → `online_search`，WebFetch → `webfetch`，Bash → 终端工具（Windows 为 `powershell`）。调研铁律在任何运行时不变——无法弹出选择类工具时，以纯文本列出选项请用户作答，禁止自问自答（违反 §0 绝对禁令 3）。

---

## 1. 概述

### 定位

前端设计全流程工作台——从灵感到交付一站式完成。将分散的设计能力整合为一条完整工作流，确保设计方向一致、视觉系统统一、输出质量可控。

**核心改进**：在设计执行前强制进行需求调研，避免"开盲盒"式设计；集成全网搜索能力，突破内置框架限制；搜索结果经过综合优化，融合多源参考优点。

### 核心理念

**方向先行、需求驱动、跨领域借鉴、审查闭环**

- **方向先行**：先确定视觉方向再执行，避免"安全平均"的 UI
- **需求驱动**：设计前必须完成需求调研，明确目标、受众、功能、交互、风格偏好，拒绝"开盲盒"
- **跨领域借鉴**：设计灵感不限于 UI 领域，从建筑、时尚、工业设计、自然、电影、音乐等领域获取灵感
- **审查闭环**：每个环节可触发审查，形成质量闭环

---

## 2. 子命令路由

| 子命令 | 触发词 | 加载路径 | 核心功能 |
|--------|--------|----------|----------|
| research | 需求调研、设计参考、搜索灵感、后端页面、找参考、设计方向 | subskills/research/SKILL.md | 需求调研对话 + 全网搜索设计参考 + 参考解构优化 |
| design-context | 设计上下文、初始化项目、teach、PRODUCT.md、DESIGN.md、访客意图、shape | subskills/design-context/SKILL.md | 项目级设计上下文管理、设计Token提取、访客意图分类、设计brief生成 |
| creative | 生成艺术、海报、p5.js、算法艺术、视觉设计、flow field、粒子系统 | subskills/creative/SKILL.md | 哲学宣言→视觉表达，p5.js 交互式 + PDF/PNG 静态 |
| design | 设计页面、UI、组件、landing page、dashboard、app、前端、桌面应用、Electron、Tauri、PySide6、SwiftUI | **必须先加载 subskills/research/SKILL.md 完成调研**，再加载 subskills/design-context/SKILL.md 获取上下文，最后加载 subskills/design/SKILL.md 执行设计 | ⚠️ 无 Design Brief 拒绝执行。支持网页/移动端/桌面端（Electron/Tauri/PySide6/SwiftUI）全场景 |
| theme | 配色、字体、主题、品牌色、dark mode、调色板、跨平台 Token 输出 | subskills/theme/SKILL.md | 10 预设主题 + 自定义 + 品牌规范，Design Token 输出（CSS/SwiftUI/Compose/WinUI 3/Tailwind v4） |
| review | 审查UI、设计评分、优化界面、UX检查、可访问性 | subskills/review/SKILL.md | 快速审查：19维度质量检查 + 56条Slop Test反AI味（其中可静态判定的部分由 `slop_scan.py` 执行，判定表见 `rules/slop-table.json`，其余人工核对） |
| critique | 深度审查、critique、双代理审查、探测器规则、上线前检查 | subskills/critique/SKILL.md | 深度审查：双代理评估（Assessment A + B）+ 26条Craft Floor探测器规则 |
| refine | polish、bolder、quieter、distill、harden、优化设计、打磨界面 | subskills/refine/SKILL.md | 命令式设计优化：上线前打磨/增强视觉/降低噪音/精简内容/性能加固 |
| animate | animate、动效、动画、ScrollTrigger、GSAP、桌面动效、Electron动画、SwiftUI动效 | subskills/animate/SKILL.md | 动效调研前置 → GSAP vs Motion 选择 → 时间线编排；支持网页（GSAP）和桌面（系统原生） |
| learn | 复刻、仿照、照着做、1:1还原、克隆网站、学习借鉴、改造这个页面、学它的风格 | subskills/learn/SKILL.md | 用户发图片/网页 → 判档三分流：复刻（分区修复循环+终态二值）/ 改造（借骨架换风格）/ 借鉴（设计语言卡）；版权红线通用 |

### 路由规则

> ⚠️ **铁律：任何路由到 `design` 的请求，必须先执行 `research` 调研对话（AskUserQuestion），产出 Design Brief 后才能进入 design 子技能。违反此规则视为 Skill 执行失败。**

根据用户输入的关键词自动路由到对应子命令：

- 用户提到 **"需求调研" / "设计参考" / "搜索灵感" / "找参考" / "后端页面" / "设计方向"** → `research`
- 用户提到 **"生成艺术" / "算法艺术" / "p5.js" / "交互" / "粒子" / "flow field"** → `creative`
- 用户提到 **"海报" / "设计" / "PDF" / "PNG" / "海报设计" / "视觉设计"** 且不涉及网页 UI → `creative`
- 用户提到 **"设计页面" / "UI" / "组件" / "landing page" / "dashboard" / "app"** → **`research`（调研）→ `design-context`（初始化上下文）→ `design`（设计）**，必须先完成调研和上下文初始化
- 用户提到 **"配色" / "字体" / "主题" / "品牌色" / "dark mode" / "调色板"** → `theme`
- 用户提到 **"审查UI" / "设计评分" / "UX检查"** → `review`
- 用户提到 **"深度审查" / "critique" / "双代理审查" / "探测器规则"** → `critique`
- 用户提到 **"polish" / "bolder" / "quieter" / "distill" / "harden"** → `refine`
- 用户提到 **"animate" / "动效" / "动画"** → `animate`
- 用户提到 **"优化" / "改进" / "美化" / "重新设计" / "改造" / "升级" / "重构"** 已有网页 → 先分风格意图，再定流程：
  - **要求保持现有风格**（"按现有风格""统一一下风格""别换风格""保持现在的风格"）→ 走 **§3.6 现有风格重构流程**（现状审计 → 统一设计稿 → ⛔ 用户确认 → 按稿重构）
  - **去 AI 味但不换身份**（"这是 AI 做的，帮我去掉 AI 味"）→ 走 **§3.6.1 去 slop 改造子模式**（审计 → 方向确认 → 九层固定顺序修复）
  - **要换新风格或未指定** → **`research`（调研）→ `design-context`（初始化上下文）→ `design`（重新设计）**
  - 两者都不是 review！优化/重构是重新设计任务，必须先调研
- 用户未明确指定 → **先触发 `research` 需求调研**，通过对话明确需求后再路由

> ⚠️ **"优化/改进/美化"路由铁律**：当用户说"优化这个网页""改进这个界面""美化这个页面"时，**绝对禁止路由到 review**。review 只是审查现有设计的缺陷，不会重新调研用户想要什么风格。必须走 `research → design` 完整流程，让用户通过 AskUserQuestion 选择新的设计方向。
>
> 若用户明确要求**保持现有风格**，"重新调研"的对象是**现有代码库**（走 §3.6 审计流程），同样必须调研、同样禁止跳过。

### 路由 Fallback 机制

路由失败或不确定时的降级策略（按优先级）：

| Fallback 层级 | 条件 | 行为 |
|:---:|---|---|
| **L1 · 用户确认** | 无法确定意图 | 使用 AskUserQuestion 询问用户意图，给出 2-3 个最可能的路由选项 |
| **L2 · 安全降级** | 用户模糊回答（"都行"/"随便"） | 自动路由到 `research`，通过需求调研对话澄清 |
| **L3 · 默认工作流** | 完全无法判断（极少数情况） | 启动完整六阶段工作流 `research → design-context → creative → theme → design → review`，每个阶段结束时让用户确认是否继续 |
| **L4 · 优雅退出** | 子代理执行失败或超时 | 输出已完成的阶段成果 + 未完成阶段的待办清单 + 「请重新调用 Task 工具继续」提示 |

### 路由决策树

```
用户输入
  ├── 明确关键词匹配 → 直接路由到对应子命令
  ├── 部分匹配（如只说"设计"但无上下文） → L1: 询问用户意图
  │     ├── 用户明确选择 → 路由到指定子命令
  │     └── 用户模糊回答 → L2: 降级到 research
  ├── 无关键词匹配 → L1: 询问用户意图
  │     ├── 用户明确选择 → 路由到指定子命令
  │     └── 用户模糊回答 → L2: 降级到 research
  └── 完全无法判断 → L3: 启动完整工作流
```

### 路由冲突解决

当用户输入匹配多个子命令时（如"帮我设计一个配色的主题页面"同时匹配 design/theme），按以下优先级：

1. **优先选择最具体的子命令**（theme > design，因为用户明确提到"配色"）
2. 如仍冲突 → 询问用户确认
3. 如用户选择完整流程 → 按工作流顺序串联执行

### 微意图路由（对话中途的口语碎片 → 子技能增量调用）

> **为什么有这张表**：description 的触发词几乎全是任务级词汇（落地页/dashboard/polish），用户在对话中途随口说的**过程级碎片**——"这段太空了""按钮不够醒目""换个暖一点的"——从不命中路由，skill 在对话式迭代中失能。本表补输入端：**碎片命中即路由到目标子技能，以增量模式执行，不重跑全流程**。

| 用户口语碎片（示例） | 命中子技能 | 增量动作 |
|---|---|---|
| "这段太空了 / 太挤 / 信息太多" | refine → `/distill` | 只动指出的区块，跑精简报告 |
| "不够醒目 / 太平淡 / 突出一点" | refine → `/bolder` | 只增强指明元素，保其余不动 |
| "太花哨 / 太乱 / 安静一点" | refine → `/quieter` | 只降噪指明区域 |
| "再打磨一下 / 上线前看看" | refine → `/polish` | craft-polish §5 终检逐项过 |
| "这里动一下 / 加个动画 / 转起来" | animate | 增量动效（读取既有 pass-data 的动效配置，缺则只问该次动效需求一问） |
| "配色不对 / 换个暖色 / 主色改掉" | theme | 只重推导受影响 Token，走步骤 4 用户确认口 |
| "转不动 / 灯怎么不转 / 动效坏了" | design → Step 6.5 视觉闭环 | 针对该动效实测（evaluate 读 computed transform），修复后复截图 |
| "像 AI 做的 / 有股 AI 味" | §3.6.1 去 slop 改造 | 九层固定顺序修复，从审计开始 |
| "照这个改 / 抄这站 / 参考这图" | learn | 判档三分流（复刻/改造/借鉴） |
| "截图看看 / 长什么样了" | design → Step 6.5 | 渲染 + 截图落盘 + 读图播报（引用截图文件名） |

**增量模式三条纪律**：
1. **命中即执行，不回炉**——本会话已有 Design Brief / pass-data 时直接续接（见 research「会话级续接」），不重跑调研
2. **只加载目标子技能**（几百行），不拉全链——与 §5 加载预算制度互补
3. **改后即验**——动过产物的微请求照走该子技能的自检（refine 报告/animate 性能检查/视觉闭环复截图），不因为是"小改动"而免验

**边界**：碎片歧义（"再改改"说不出改什么）→ 用 AskUserQuestion 一问澄清（对齐目标子技能），不得靠猜硬路由；与任务级触发词的关系——完整任务词仍走全流程，本表只接管**对话中途的增量片段**。

---


## 3. 工作流模式

### 完整工作流（新项目）

当用户需要设计前端项目时（**无论是从零开始还是中途重构/优化**），按以下顺序执行：

> ⚠️ **铁律**：本 Skill 的唯一使命是「调研驱动设计」。任何前端设计任务（新建 / 重构 / 优化 / 升级）都必须先经过 research 调研，不允许跳过调研直接设计。

```
research（需求调研+参考搜索）→ design-context（设计上下文初始化）→ creative（灵感探索）→ theme（确定主题/配色）→ design（设计实现）→ review（快速审查）或 critique（深度审查）
```

命令式优化流程（设计后）：
```
/polish → /bolder → /quieter → /distill → /harden → /animate
```

**各阶段职责与接线**（完整流程详见 §5 加载的各子技能 SKILL.md）：

0. **research（核心·不可跳过）**：两段访谈夹一次知识调研（播报协议全程）——Phase A 第 1-2 轮问事实六问（设计类型 × 页面清单与真实内容 × 参考 × 反参考与禁忌 × 技术栈 × 签名线索）；**Phase B 知识调研与用户灵感浏览并发**（播报先行含 2-4 站灵感菜单，双通道搜索：视觉参考 + 实现方法论，结论落项目级 research-notes.md）；Phase C 第 3 轮再访谈（灵感回流收口 → 调研所得追问 → 2–3 张方向卡由用户选定）。AI 推导审美维度并标注 [推导]；搜索失败如实播报并降级。输出：Design Brief（含选定方向卡）+ 设计参考集合 + research-notes.md
1. **design-context**：输入 Design Brief + 参考集合 → 输出 PRODUCT.md + DESIGN.md + 访客意图分类（Persuade/Operate/Read/Experience）→ 触发 review 检查上下文完整性
2. **creative**：输入 Brief + 选定方向卡 → 输出设计哲学宣言 + 视觉论文。方向发散已在 research 第 3 轮完成（全场景）；creative 对 Persuade / Experience 把选定方向**深化**为完整视觉论文（命名运动 + 5 问决策 + 签名绑定，见 creative §0.5），Operate / Read 直接沿用选定方向推导 → 触发 review 检查方向一致性与 AI 味
3. **theme**：输入视觉方向 + 品牌/风格偏好 → 输出 Design Token 系统（CSS 变量完整定义）→ 触发 review 检查 Token 完整性与对比度
4. **design（核心·不可跳过）**：输入 Token 系统 + Brief + 上下文 + 功能需求 + 参考集合 + 视觉论文 → 输出可运行前端代码 → **视觉验证闭环**（渲染→截图→AI 读图深检→返工→复截图对照，零轮通过=违规，见 references/visual-loop.md 与 design Step 6.5）→ 触发 review 检查反 AI 味清单与设计灵魂
5. **review（快速：19 维度 + 56 条 Slop Test，其中可静态判定的部分由 `slop_scan.py` 执行，判定表见 `rules/slop-table.json`，其余按 review §2.18 人工核对）/ critique（深度：双代理 Assessment A + B + 26 条 Craft Floor 探测器规则）**：输入代码 + Token + Brief + 上下文 + 视觉论文 → 输出审查报告 + 改进建议（基于 impeccable 双代理评估，含去 AI 味专项 + 设计灵魂追溯）

### 快速通道（单一任务）

单一能力直接路由到对应子命令（见 §2 路由表）：research（搜参考）/ creative / theme / review / critique / refine / animate 均可单点使用。

> ⚠️ **`design` 没有快速通道。** 任何涉及页面/UI 设计的请求，必须先经过 `research` 子技能的 AskUserQuestion 调研对话，再经过 `design-context` 子技能初始化设计上下文，产出 Design Brief + PRODUCT.md + DESIGN.md 后才能进入 design。这是铁律，不存在"需求已经很明确"的例外。
>
> 「按现有风格重构 / 统一风格」走 §3.6 现有风格重构流程——审计现状与设计稿确认同样不可跳过。

**跳过完整 3 轮调研的合法路径（按优先级，满足其一即可）：**
1. **项目级复用（最优先）**：项目根存在 PRODUCT.md + DESIGN.md → 只做单问题确认（沿用 / 局部变化 / 推翻），跳过六问与方向卡——DESIGN.md 是本项目自己的上下文，不是跨会话画像（见 research「项目级复用」）
2. **同会话连续任务**：设计类型未变 → 只确认「场景是否相同」+「有没有新增需求」（页面清单有变化必问）
3. 用户明确说"就用刚才调研的结果，再做一个类似页面"（本当前会话完成过调研）

**不满足以上任一 → 必须启动完整 3 轮调研对话。**

### design 阶段硬性前置

> ⚠️ **design 阶段的硬性前置条件：**
> 1. 必须存在有效的 Design Brief（由 research 阶段产出）
> 2. 必须存在设计上下文文件（PRODUCT.md + DESIGN.md，由 design-context 阶段生成）
> 3. Design Brief 必须包含 `品牌人格` 和 `情绪板` 字段
> 4. 不满足 → 拒绝执行 design，强制回退到 research → design-context
> 5. **不存在"需求明确可跳过调研"的例外**

---

## 3.5. Phase 0 需求调研（research 子命令）

> 完整调研流程、相位结构（Phase A 事实六问 / Phase B 知识调研与灵感浏览并发 / Phase C 再访谈三动作）、Design Brief 模板、双通道搜索策略、参考解构优化、企业参考速查 → 见 [subskills/research/SKILL.md](subskills/research/SKILL.md)

**调研铁律摘要**：
1. 每次新设计任务必须通过 AskUserQuestion 完成 3 轮调研（第 1-2 轮事实六问 + Phase B 知识调研（必备相位）+ 第 3 轮再访谈：灵感回流/调研所得追问/方向卡确认），不允许跳过
2. 绝对禁止用全局画像/历史偏好/跨会话数据替代调研
3. 审美抽象维度（品牌人格/情绪板/风格/暗色/受众/动效/节奏/字体等 11 项）由 AI 推导并标注 [推导]，不向用户发问——用户的否决口是第 3 轮方向卡；**生意六类**（software/gaming/tech/product/service/place）同样由 AI 派生（标 [推导]），置信度低时用第 3 轮追问确认——它下游联动素材策略与效果配给
4. 页面清单与真实内容是核心事实题：真实文案/数据/品牌资产优先收集，缺口标 [AI 代拟] 并在交付时声明
5. animate 子技能执行前必须从 Design Brief 读取动效配置，缺失则必须询问用户
6. **按现有风格重构**（保持 / 统一现有风格）走 **§3.6 现有风格重构流程**——调研对象是现有代码库，审计与统一方案确认不可跳过
7. **参考不默认全套**：第 1 轮先问参考维度与反参考；参考处理受「参考距离分级」约束（Operate 结构借鉴 / C 端原理解构、外观原创）——见 research 子技能
8. **方向卡是调研的回报时刻（全场景含 B 端）**：research 第 3 轮呈现 2–3 张方向卡（真实色值 + 字体对 + 布局 + 签名 + 取舍）由用户选定；creative 深化选定方向，design 沿用不得自行改——见 research 第 3 轮 + creative §0.5
9. **"随便"不默选保守项**：用户说"随便/都行/你定"时，在同等合理的 2–3 个候选中做真正的外部抽签（`scripts/random_draw.py`），并回传抽签结果——见 research「结构化随机兜底」
10. **签名必须落地到代码**：调研必须产出至少 1 条签名识别符，creative 必须把它绑定到选定方向，design 必须在代码中实现并加 `/* signature: */` 标记注释——零落点 = 交付模板，审查必挂——见 design「签名落地」
11. **构图契约必须落地到代码**：选定 macrostructure 后，design 必须把构图六要素（标题锚点 / 正文列数 / 分隔手段 / 图片处理 / 入场形态 / 视觉重心）逐项写进代码（`/* composition: */` 标记），review 逐项对账——只写 Token 不写构图 = 层级失焦，审查必挂——见 design「构图契约落地」
12. **状态契约必须落地到代码**：`interaction-complexity` 非 `static` 时，design 必须按派生表声明页面级状态（`/* states: */`）并实现——零状态 = 只能演示 happy path，把接口关掉就只剩空白，审查必挂；`static` 场景明确豁免，禁止要求静态页堆状态标记——见 design「状态契约落地」
13. **知识调研是必备相位（Phase B）+ 播报协议**：第 2 轮结束后必须按播报协议发起（含 2-4 站灵感菜单），双通道搜索（视觉参考 + 实现方法论——GitHub/文档/博客在方法论通道合法），与用户逛站**并发**（播报先行、工具后跑，不得声称后台并行）；结论落项目级 `output/research-notes.md`，运行时禁止自写 references/；调研所得在第 3 轮变成具体追问回到用户面前。每个相位转换必须播报——禁止静默工具串，门禁 FAIL 不播报 = 违规（见 §5「运行播报协议」）
14. **视觉呈现分级 + 首帧检查点**：3D/建模/视频/物理效果类需求必须先出实现方案对比表（含真实感代价）交用户选定，禁止 agent 静默降级（实测教训：CSS 几何拼凑伪 3D = 应付）；复杂视觉任务首版产物截图交用户过目（首帧检查点）再深化——见 design「视觉呈现分级关卡」与 §5 首帧检查点
15. **视觉验证闭环不可跳过**：design 产出代码后必须走「渲染 → 截图落盘 → AI 读图深检（视审十三问）→ 发现返工 → 复截图对照」循环：**零轮通过 = 违规**；视审结论必须引用具体截图文件名，没有截图文件名的"检查过了"视为未执行；发现与机检 FAIL 同权进返工；上限 3 轮，未达标带截图如实报告用户；最终截图随交付存档——交付即"看得见"。协议见 `references/visual-loop.md` + design Step 6.5

**调研输出**：Design Brief（需求简报）+ `output/design-system.md`（9-section 结构化设计系统文件）

---

## 3.6 现有风格重构流程（按现有风格 / 统一风格）

> **适用**：用户要求"按现有风格重构""统一一下这个项目的风格""重构但别换风格"——风格基准已经存在（散落在现有代码里）。
> **不适用**：用户要换新风格（走 §3 完整工作流）。
> ⚠️ 这是与完整工作流并列的第二条重通道：调研对象从"用户想象"变为**现有代码库**，并多一道**设计稿确认硬门**。

```
research（现有风格审计：扫描现有代码 + 门禁测量 → 风格画像 + 不一致点清单 → 用户确认统一方案）
  → design-context（生成统一设计稿 DESIGN.md）
    → ⛔ 用户确认设计稿（硬门：确认前禁止改实现代码）
      → design（按稿重构）
        → review/critique（照常）
          → 十道门禁（照常）
            → 询问是否固化风格（保存 DESIGN.md/PRODUCT.md 到项目根）
```

**与完整工作流的差异**：

| 阶段 | 完整工作流 | 现有风格重构 |
|------|-----------|-------------|
| research | 3 轮调研（事实六问 + AI 推导 + 方向卡） | **现有风格审计模式**（见 research 子技能）：扫描代码 + 门禁测量 → 风格画像 + 不一致点清单 → 用户确认统一方案；品牌人格 / 情绪板从现有证据推导后确认 |
| creative | 视觉论文探索 | 跳过——不做新方向探索，视觉论文以统一设计稿为准 |
| theme | 从视觉论文推导 Token | 跳过——统一设计稿已含 Token 系统 |
| design-context | 初始化上下文 | 生成 / 更新 DESIGN.md 作为**统一设计稿**，呈现用户确认 |
| design | 按 Design Brief 设计 | **按稿重构**：逐页对齐设计稿，改动对照「不一致点清单」 |
| 完成 | 交付 | 交付 + **询问是否固化风格**（用户同意 → 写入项目根，后续设计以它为准） |

**执行要点**：

1. 只说"重构"未提风格意图 → 调研第一步先问「保持现有风格统一收敛 / 换一套新风格」，据答案分流
2. 审计先拿证据：扫描结果与门禁 findings 都要附文件:行号，禁止目测编造不一致点
3. 设计稿确认是硬门：即使用户说"直接改不用看了"，也必须先呈现设计稿（DESIGN.md 汇总 + 可选样例页）并请求明确确认
4. 重构中途发现新不一致点 → 回统一方案补确认，不带病施工
5. 固化询问不可省略：完成后明确问"是否把这套风格保存为项目设计规范"；保存后该项目所有后续设计 / 优化请求以它为准

### 3.6.1 去 slop 改造子模式（"这是 AI 生成的，帮我去掉 AI 味"）

> **触发**：用户拿出一段**已生成的 AI 味界面**，要求"去掉 AI 味 / 别这么模板 / 改得像设计过的"——但**不要求换身份或换风格方向**。这是 §3.6 的第三种意图：现有风格的"身份"可以是产品本来的样子，改造目标是**逐层消灭可机检的 AI 特征**，而非重新统一风格。
> 机制借鉴 [heydamir/unslop](https://github.com/heydamir/unslop)（CC BY 4.0）。

**流程**：审计（现有风格审计模式，对象=反 AI 味特征清单 + 十道门禁 findings）→ 提出改造方向 → 用户确认 → **按固定顺序逐层修复** → 全门禁验收。

**两条硬规则**：
1. **审计先行 + 诚实条款**：先审计先提方向，用户可早期干预；**如果界面已经不错，必须明说并只建议小改动**，不为改造而改造
2. **固定修复顺序**（逐层 pass，每层完成过对应检查再进下一层，禁止跳层混改）：
   `spacing → color → icons → copy → type → layout → details → visuals → motion`
   每层的判定依据 = 对应门禁与规则（间距 4px / 色彩 Token / emoji-as-icon / filler-copy / typography 硬规则 / 构图契约 / 签名 / 媒体手法 / reduced-motion）

**视觉方向从产品自身推导**（四要素，与签名契约联动）：
- character：这个产品如果是一个人，它改造后像谁（回填品牌人格）
- world：它属于什么世界观（终端？印刷？工坊？实验室？）
- 高光时刻：1-2 处承载颜色的重点位（压注策略）
- 签名细节：至少一处可识别的版式单元（签名契约 `/* signature: */`）

---

## 4. 通用设计原则（所有子命令共享）

### 方向先行

- 先确定视觉方向再执行，避免"安全平均"的 UI
- 方向清单（极简/编辑/工业/奢华/趣味/几何/复古未来/有机/极繁等 50+ 风格与选择决策）→ 见 [references/styles-catalog.md](references/styles-catalog.md)
- 选择一个方向并坚持执行，不要混合多个方向

### Design Token 系统

所有设计决策通过 Design Token 表达，确保跨模块一致性。三层架构：原始 Token（Primitive）→ 语义 Token（Semantic）→ 组件 Token（Component）；命名语义化（`--color-danger` 而非 `--color-red-500`），暗色模式经语义 Token 自动适配。完整规范与必须输出的 Token 类别 → 见 [references/design-tokens.md](references/design-tokens.md)。

### 可访问性底线

所有设计必须满足以下最低标准：

| 指标 | 要求 |
|------|------|
| 对比度（正文） | ≥ 4.5:1 |
| 对比度（大文本） | ≥ 3:1 |
| 触摸目标 | 最小 44×44pt |
| 键盘导航 | 完整支持，可见焦点环 |
| 颜色信息 | 不只靠颜色传达信息，需配合图标/文字 |
| 屏幕阅读器 | 语义化 HTML，ARIA 标签 |
| 动效 | 尊重 prefers-reduced-motion |

### 反模式（所有模块禁止）

通用 SaaS 卡片网格作第一印象、随机强调色无 Token 约束、占位符感排版（默认字体/行高/间距）、纯装饰动效、多方向随意混搭——全部禁止。

### 去 AI 味设计原则

完整的反 AI 模式规则集见 [references/anti-ai-slop.md](references/anti-ai-slop.md)（15 条精确规则，含具体 hex 值），design 阶段执行前必须加载此文件。核心要求：AI 默认色（#6366f1 系）与两色渐变 Hero 绝对禁止；emoji 功能图标、假指标、填充文案、装饰性 blob 背景、编造可验证事实（地址/电话/公司信息）禁止；h1/h2 必须用 `var(--font-display)`；标准 Hero→Features→Pricing→FAQ→CTA 序列必须打破。

---

## 5. 子技能加载机制

当路由到子命令时，使用 Read 工具加载对应的 SKILL.md 文件，获取该模块的完整工作流和详细指令：

```
design-context → Read ${SKILL_DIR}/subskills/design-context/SKILL.md
research       → Read ${SKILL_DIR}/subskills/research/SKILL.md
creative       → Read ${SKILL_DIR}/subskills/creative/SKILL.md
design         → Read ${SKILL_DIR}/subskills/design/SKILL.md
theme          → Read ${SKILL_DIR}/subskills/theme/SKILL.md
review         → Read ${SKILL_DIR}/subskills/review/SKILL.md
critique       → Read ${SKILL_DIR}/subskills/critique/SKILL.md
refine         → Read ${SKILL_DIR}/subskills/refine/SKILL.md
animate        → Read ${SKILL_DIR}/subskills/animate/SKILL.md
learn          → Read ${SKILL_DIR}/subskills/learn/SKILL.md
```

**加载流程：**

1. 根据路由规则确定子命令
2. 使用 Read 工具加载对应子技能的 SKILL.md
3. 按照子技能的工作流执行任务
4. 如需串联，将输出传递给下一个子技能

**注意：** `${SKILL_DIR}` 为本 Skill 的安装目录，即 `super-frontend-design/`。

**加载预算制度（防止上下文超载）：**

1. 串联执行时**只保留当前阶段**的子技能 SKILL.md 全文；进入下一阶段前，上一阶段全文不再保留，其结论统一走 `pass-data.yaml` 传递（上游产出字段必须写齐，下游只读结论不读全文）
2. references 知识库**按需检索**（`python scripts/search.py <域> <关键词>` 或按节读取），检索后即用即弃，禁止整库预读
3. 中间阶段（research / design-context / creative / theme）结束做**关键项自查**即可（各子技能自带的自检清单），完整 review 审查在 design 交付后统一执行一次
4. 六阶段 SKILL.md 全量叠放在同一上下文 = 违反加载纪律

### 运行播报协议（让用户看见思考链路）

> **目的**：用户在任何时刻都知道 Skill 正在做什么、依据是什么、接下来做什么。**禁止静默工具串**——搜索 / 抓取 / 门禁等工具密集段开始前必须先播报；相位转换必须播报。播报是用户感知「Skill 发挥实力」的主要通道——静默降级、静默修复、静默跳过都违反本协议；门禁 FAIL 不播报 = 违规。

**播报五要素**（每条相位播报按此结构，缺一即不合格）：

| 要素 | 说明 | 示例 |
|---|---|---|
| ① 正在做什么 | 当前动作 | "正在调研中" |
| ② 依据回指 | 回到用户原话——证明听进去了，也防拿旧结论敷術 | "基于你说的「落地页 + Stripe」" |
| ③ 用户可并行做什么 | 并行动作邀请（灵感菜单 / 带料回来） | "这些灵感网站供你查阅，可以把觉得好看的代码、提示词、截图发给我" |
| ④ 接下来做什么 | 下一步预告 | "我同时去搜视觉参考和实现方案" |
| ⑤ 产出预告 | 本相位结束时用户会看到什么 | "稍后给你结果摘要 → 几个具体问题 → 2-3 张方向卡" |

**全链路时点与最低播报**（research / design 的具体模板在各自文件）：

| 时点 | 最低播报 |
|---|---|
| Skill 路由后 | 链路总览（几步、每步干什么），当前进入哪步 |
| 访谈每轮问题前 | 一句话 why（这个问题决定什么） |
| 知识调研开始 | 五要素模板 + 灵感菜单（research Phase B 标准模板） |
| 知识调研完成 → 再访谈 | 结果摘要 + 用户带回物「已并入」声明 + 基于结果的具体追问预告 |
| 方向卡呈现 | 三看（色值 / 字体对 / 取舍）+「随便」即抽签并告知 |
| 进入设计实现 | 以「{方向}」为基准 + 三契约预告 + 门禁预告 |
| 门禁跑批后 | PASS 清单 + FAIL 项如实 + 修复动作 + 复跑结果 |
| **首版产物完成（首帧检查点）** | 复杂视觉任务（3D/建模/动效/视频类）首版可渲染产物完成即截图给用户过目一次：「第一版效果如下（截图），方向对吗？确认后我继续深化」——人眼发现意图偏差快于任何自动闭环，宁可此处返工，不做完才知道错 |
| **视觉循环开始** | "产物已生成，正在渲染截图自查（桌面+移动{+暗色}），完成后播报视觉审查结果" |
| **每轮视审后** | 视觉自查第 N 轮：发现清单（每条带截图文件名与位置）+ 即将返工修复（或无硬伤进入复验） |
| **视觉循环通过** | 视觉自查通过（N 轮）：结论 + 截图存档路径（用户可直接打开验收） |
| 交付 | 交付物清单 + AI 代拟内容逐项声明 + 固化询问 |
| 复用路径入口 | 检测到项目规范 → 只确认一件事 |
| 任何失败 / 降级 | 如实报告 + 降级方案 + 对本次产出的影响 |

> **并发的诚实实现**：聊天运行时无法真正"边等用户回答边跑工具"。做法是**播报先行、工具后跑**——先把含灵感菜单的播报发给用户，再执行搜索；用户正好在工具执行窗口逛灵感站，体感即并发（research Phase B 即此模式）。不得声称"后台并行运行"。

---

## 6. 参考资料索引

各子命令的参考文件与工具索引（路径相对本目录，用途见各文件自身头部）：

| 文件 | 使用场景 |
|------|----------|
| references/palettes.md | theme 子命令 |
| references/font-pairings.md | theme 子命令 |
| references/multi-device-adaptation.md | design Part 11 / review 2.4 / visual-loop Q9（多端适配：转换表+触控差异+移动 bug 陷阱） |
| references/ux-guidelines.md | design / review 子命令 |
| references/styles-catalog.md | design 子命令 |
| references/chart-types.md | design 子命令 |
| references/design-tokens.md | theme / design 子命令 |
| references/macrostructures.md | design 子命令 |
| references/themes.md | design / theme 子命令 |
| references/custom-theme.md | theme 子命令 |
| references/corporate-design-systems.md | research / design 子命令 |
| references/mcp-integration.md | 可选增强配置 |
| references/component-block-catalog.md | design 子命令 |
| references/inspiration-sources.md | research 子命令 |
| references/review-dimensions.md | review 子命令（19 维度中 2.1–2.15 语义维度详情） |
| references/research-protocols.md | research 子命令（搜索源清单/双通道执行步骤/网站Token提取/Study Verb/解构四步） |
| references/theme-presets.md | theme 子命令（10 预设主题完整规格） |
| references/visual-loop.md | design / review / critique 子命令（视觉验证闭环协议） |
| references/craft-polish.md | design / refine 子命令 |
| references/enterprise-landing-anatomy.md | research / design / review 子命令 |
| references/media-craft.md | design / refine 子命令 |
| references/image-text-craft.md | design / refine 子命令 |
| references/design-theory.md | research / design / review 子命令 |
| references/gsap-animation-guide.md | design / animate 子命令 |
| references/anti-ai-slop.md | design / review 子命令 |
| references/composition-contract.md | design / review 子命令 |
| references/state-contract.md | design / review 子命令 |
| references/saturated-lanes.md | review / critique 子命令 |
| references/typography.md | review 子命令 §2.16 |
| references/premium-design-rules.md | design 子命令 |
| references/css-modern-features.md | design 子命令 |
| references/brand-personality-expanded.md | research / design 子命令 |
| references/design-system-template.md | design-context 子命令 |
| references/slop-test.md | review 子命令 |
| references/desktop-patterns.md | design 子命令 |
| references/professional-software.md | design 子命令 |
| references/admin-enterprise-patterns.md | design 子命令 |
| references/token-mapping.md | design 子命令 |
| references/motion-patterns.md | animate 子命令 |
| templates/viewer.html | creative 子命令 |
| templates/generator_template.js | creative 子命令 |
| templates/prompt-templates/react-tailwind.md | design 子命令 |
| templates/prompt-templates/vue-nuxt.md | design 子命令 |
| templates/prompt-templates/html-css.md | design 子命令 |
| templates/prompt-templates/react-native.md | design 子命令 |
| templates/prompt-templates/flutter.md | design 子命令 |
| canvas-fonts/ | creative 子命令 |
| themes/ | theme 子命令 |
| references/design-systems/tdesign.md | design-context / theme 子命令 |
| references/design-systems/ant-design.md | design-context / theme 子命令 |
| references/design-systems/material-3.md | design-context / theme 子命令 |
| references/design-systems/shadcn-style.md | design-context / theme 子命令 |
| scripts/search.py | design 子命令 |
| scripts/audit_integrity.py | 交付前自检 |
| scripts/slop_scan.py | review / critique |
| scripts/render_probe.py | review / critique |
| scripts/apca_contrast.mjs | render_probe --apca |
| scripts/token_lint.py | design / review |
| scripts/visual_diff.py | review（有参考图时） |
| scripts/structure_lint.mjs | design / review |
| scripts/random_draw.py | research（用户说"随便"时） |
| scripts/signature_check.py | design 交付前 + review #12 |
| scripts/composition_check.py | design 交付前 + review #13 |
| scripts/state_check.py | design 交付前 + review #14 |
| rules/gates.json | 交付前自检 |
| rules/stylelint.config.json | structure_lint |
| rules/html-validate.config.json | structure_lint |
| templates/sfd-tools/package.json | 换机器时装结构层 |
| scripts/layout_scan.py | design 交付前 + review §2.15（版面硬伤：字叠/裁切/行高/出界/nowrap 溢出/段高漂移/空视觉，L1-L12） |
| scripts/gates_all.py | 交付前自检（十道门禁统一编排入口：读 rules/gates.json 逐道跑并输出 [PASS]/[FAIL]/[UNAVAIL]/[SKIP]/[N/A] 状态行；--deep 给 layout-scan 加渲染层、--reference 真跑视觉比对） |
| scripts/finish_gate.py | 交付前收工闸（聚合逐轮判定 + 3 轮上限，Claude Code 可挂 hooks.Stop） |
| scripts/run_evals.py | 评测集回归（evals.json 结构/路由/引用三层对账；CI 与交付前可跑） |
| templates/pass-data.example.yaml | 契约字段链全字段的实例样本（research→design 的 pass-data 结构参照；audit 校验其字段覆盖） |
| tests/test_finish_gate.py | 交付前自检 |
| tests/test_gates_all.py | 交付前自检（门禁编排与状态语义契约测试） |
| tests/test_run_evals.py | 评测集回归契约测试 |
| tests/test_layout_scan_rules.py | layout_scan 静态层 L3/L4 豁免契约测试 |
| rules/slop-table.json | review / critique |
| rules/policy.json | 交付前自检 |
| tests/slop_red.html | 门禁自测 |
| tests/slop_clean.html | 门禁自测 |
| tests/token_clean.css | 门禁自测 |
| tests/token_red.html | 门禁自测 |
| tests/design_contract.md | 门禁自测 |
| tests/test_slop_scan.py | 交付前自检 |
| tests/test_token_lint.py | 交付前自检 |
| tests/test_visual_diff.py | 交付前自检 |
| tests/test_render_probe.py | 交付前自检 |
| tests/test_structure_lint.py | 交付前自检 |
| tests/test_audit_gate_red.py | 交付前自检 |
| tests/test_random_draw.py | 交付前自检 |
| tests/test_signature_check.py | 交付前自检 |
| tests/test_composition_check.py | 交付前自检 |
| tests/test_state_check.py | 交付前自检 |

---

## 7. 跨子命令输出一致性规范

各子技能在独立运行时设计哲学差异大（creative 强调大胆创意 vs design 强调可运行代码 vs theme 强调 Token 系统），为避免输出风格割裂，必须遵守以下跨模块一致性规范。

### 7.1 统一术语表

所有子命令必须使用统一的术语，禁止各自定义：

| 术语 | 统一定义 | 来源 |
|------|----------|------|
| 品牌人格 | 设计灵魂的14种人格类型（唯一词表，任何子技能不得自造第二套枚举） | research AI 推导段 + references/brand-personality-expanded.md |
| 情绪板 | 3个关键词描述设计感觉（AI 推导） | research AI 推导段 |
| 视觉论文 | creative 阶段产出的5个方向决策（深化选定方向卡） | subskills/creative/SKILL.md |
| Design Token | 三层架构的 CSS 变量系统 | SKILL.md §4 摘要 + references/design-tokens.md |
| 去AI味 | 15条精确反AI规则（含七宗罪+软规则+抛光规则+内容真实性） | references/anti-ai-slop.md |
| 设计禁忌 | 用户指定的绝对不能出现的元素 | research 问题 4 + references/anti-ai-slop.md §9 |
| 反参考 | 用户明确要避开的方向/品牌/感觉，写入 Design Brief 全程生效 | research 问题 4 |
| 参考距离分级 | 场景决定参考可走多深：Operate 结构借鉴 / Persuade·Experience 原理解构 / Read 结构为主 | subskills/research/SKILL.md |
| 方向卡 | research 第 3 轮呈现的 2-3 张可选方向（真实色值+字体对+布局+签名+取舍），用户选定其一 | subskills/research/SKILL.md 第 3 轮 |
| 方向发散 | 多方向并置呈现让用户选一（已前置到 research 第 3 轮，全场景） | subskills/research/SKILL.md 第 3 轮 + subskills/creative/SKILL.md §0.5 |
| 差异维度 | 判定多方向是否真为不同方向的硬门：配色/排版/布局/材质/动效中至少 2 项显著不同 | subskills/creative/SKILL.md §0.5 |
| 二阶反射 | 品类 + 反参考一起给对手，仍能猜到本次主题与配色 | subskills/review/SKILL.md §0 #11 |
| 结构化随机 | 用户说"随便"时在同等合理候选中做外部抽签，而非默选保守项 | subskills/research/SKILL.md |
| 知识调研（Phase B） | research 的必备显式相位：播报先行（含灵感菜单）+ 双通道搜索（视觉参考/实现方法论）+ 与用户逛站并发，结论落项目级 research-notes.md | subskills/research/SKILL.md |
| 运行播报协议 | 每个相位转换必须播报（五要素），禁止静默工具串；并发 = 播报先行、工具后跑 | 主 SKILL.md §5 |
| 视觉验证闭环 | 渲染→截图→AI 读图深检（视审十三问）→返工→复截图对照循环：零轮通过=违规、结论必须带截图文件名、发现与机检同权、上限 3 轮未达标如实报告 | references/visual-loop.md + design Step 6.5 |
| 完工闸（finish gate） | 收工判定聚合器：逐轮聚合十道闸的退出码，3 轮上限，FAIL 未清零不许宣称完成（不是第十一道检查，是收工层） | 主 SKILL.md §8 + scripts/finish_gate.py + references/visual-loop.md §7 |

### 7.2 阶段间传递格式

子命令串联时，输出必须包含传递给下一阶段的结构化数据块：

```
---pass-to-next---
brand-personality: {品牌人格类型}
mood-board: [{词1}, {词2}, {词3}]
mood-board-derivation: {色相策略 / 字体气质 / 材质 / 动效性格}
anti-references: [{要避开1}, {要避开2}, ...]
reference-distance: {结构借鉴 | 原理解构 | 显式复制}
design-taboos: [{禁忌1}, {禁忌2}, ...]
visitor-intent: {Persuade | Operate | Read | Experience}
business-kind: {software | gaming | tech | product | service | place}   # 生意六类分诊（research 派生）——媒体素材策略（media-craft §2.6）与重效果预算（animate 场景配额）消费此字段
direction-candidates:            # research 第 3 轮方向卡产出（全场景含 B 端）
  - id: {A | B | C}
    movement: {命名运动}
    color-strategy: {策略 + 具体值}
    typography: {性格 + 字体}
    layout: {骨架}
    material: {质感}
    motion: {性格}
    key-tokens: {{--token: value}, ...}
    trade-off: {换来什么 / 牺牲什么}
selected-direction: {A | B | C}  # 用户选定；缺此项时 design 必须停止并退回 creative
interaction-complexity: {static | basic | moderate | complex | app}
                           # research 由页面清单推导的映射值——状态契约的派生依据
signature:                    # 签名识别符（反模板的唯一肯定式检查）
  identifier: {签名识别符一句话}
  expression: {落地方式}
  anchor: {落在哪个组件或位置}
macrostructure: {编号·名称}    # 选定的页面结构（Step 1.5）
composition:                  # 构图契约六要素（Step 1.6，必须逐项落地到代码）
  heading-anchor: {标题锚点}
  body-columns: {正文列数/分布}
  divider: {分隔手段}
  imagery: {图片处理}
  entrance: {入场动效形态}
  focus-hierarchy: {1 | 2 | 3}
states: {loading, empty, error, ...}   # 状态契约声明（Step 1.7，必须与 interaction-complexity 派生表一致且代码里有实现证据）
visual-thesis:
  color-direction: {配色方向}
  typography-direction: {排版方向}
  layout-direction: {布局方向}
  material-direction: {材质方向}
  motion-direction: {动效方向}
---end-pass---
```

**责任划分：**
- `research` 产出 → 品牌人格 + 情绪板（AI 推导）+ 设计禁忌 + 反参考 + 参考距离等级 + 访客意图分类 + **签名线索与签名识别符候选**（第 2 轮）+ **方向卡与选定方向**（第 3 轮）

> 全字段实例样本：`templates/pass-data.example.yaml`（字段链完整参照，audit 对账其与模板的双向一致；真实项目数据由 research 实际产出，勿照抄样本值）。
- `design-context` 产出 → PRODUCT.md + DESIGN.md（设计上下文持久化）
- `creative` 产出 → 视觉论文（5个方向决策，深化 research 选定方向）+（C 端品牌场景）深化方向与用户选定项（**每个方向绑定签名识别符**）
- `theme` 消费 → 品牌人格 + 视觉论文 + 选定方向 + **签名**（产出签名专属 Token），产出 Design Token
- `design` 消费 → Design Token + 品牌人格 + 视觉论文 + 选定方向 + **签名（必须落地到代码）** + 设计禁忌 + 设计上下文，产出可运行代码
- `review/critique` 消费 → 代码 + Design Token + 品牌人格 + 视觉论文 + 情绪板 + 设计禁忌 + 反参考 + 签名 + 设计上下文，产出审查报告

### 7.3 统一输出模板

各阶段输出文件命名规范：

```
output/
├── 01-design-brief.md          # research 产出
├── 02-visual-thesis.md          # creative 产出
├── 03-design-tokens.css         # theme 产出
├── 04-implementation/           # design 产出（HTML/CSS/JS 或框架代码）
├── 05-review-report.md          # review 产出
└── pass-data.yaml               # 阶段传递数据
```

### 7.4 代码输出风格约束

`design` 子命令输出的前端代码必须满足：

| 约束 | 说明 |
|------|------|
| 使用语义化 Design Token | `var(--color-primary)` 而非 `#3b82f6` |
| 输出可独立运行 | 单个 HTML 文件或完整项目目录结构 |
| 包含注释标注设计决策来源 | `/* 品牌人格: 极客工程师 → 等宽字体 */` |
| 引用视觉论文 | 代码头部注释包含视觉论文链接 |
| 不包含 template 脚手架代码 | 禁止 create-react-app 等模板噪声 |

### 7.5 跨模块冲突解决

当子命令之间产出冲突时（如 theme 的预设配色与 creative 的视觉方向不符）：

| 冲突类型 | 解决优先级 | 示例 |
|----------|:---:|------|
| 视觉论文 vs 预设主题 | **视觉论文优先** | creative 指定"暖橙为主色" → theme 不能选"Arctic Frost"（冷蓝） |
| 用户明确偏好 vs 自动推荐 | **用户偏好优先** | 用户选择"Apple 风格" → 所有子命令必须遵循 Apple 设计特征 |
| 可访问性 vs 视觉表达 | **可访问性优先** | 文字对比度不达标 → 必须调整配色，即使偏离视觉论文 |
| 设计禁忌 vs 任何产出 | **设计禁忌一票否决** | 用户说"禁用蓝紫渐变" → 绝对不能出现，即使视觉论文指定 |

---

## 8. 注意事项

### 必须遵守

- ✅ **⚠️ 先调研再设计（铁律）**：路由到 `design` 时，必须先加载 `subskills/research/SKILL.md`，通过 AskUserQuestion 完成 3 轮调研对话（项目级复用场景为单问题确认），再加载 `subskills/design-context/SKILL.md` 初始化设计上下文，产出 Design Brief + PRODUCT.md + DESIGN.md 后才能进入 design 子技能。**无 Design Brief 和设计上下文 = 拒绝执行 design。** 不存在"需求明确可跳过"的例外。
- ✅ **先路由再执行**：不要跳过子命令加载，必须先确定路由并加载对应 SKILL.md
- ✅ **保持 Design Token 一致性**：跨子命令共享同一套 Design Token 系统
- ✅ **阶段自查轻量化 + 终点审查**：中间阶段（research/design-context/creative/theme）结束做关键项自查，**完整 review 在 design 交付后统一执行一次**（基于 impeccable），形成质量闭环而不挤占执行带宽——见 §5 加载预算制度
- ✅ **遵循各子命令的完整工作流**：不要省略步骤，每个步骤都有其目的
- ✅ **输出可运行的代码**：design 子命令输出的代码必须可直接运行
- ✅ **交付前跑十道门禁**（清单见 `rules/gates.json`，门禁集合/顺序/optional 一律以它为准——`gates_all.py` 直接读它，不在脚本里另抄清单）：统一入口 `python ${SKILL_DIR}/scripts/gates_all.py <产物目录或.html> [--complexity 档] [--deep] [--reference 参考图.png] [--apca]` 按序跑全部 10 道（audit-integrity / slop-scan / signature-check / composition-check / state-check / token-lint / structure-lint / render-probe / visual-diff / layout-scan），逐道打印状态行：`[PASS]` exit 0；`[FAIL]` exit 1；`[UNAVAIL]` 必跑闸环境前提不满足（如缺 Playwright，exit 2）**不算通过**；`[SKIP]` 只允许 optional=true 的闸（structure-lint 缺 node/.sfd-tools）；`[N/A]` 条件闸不适用（visual-diff 未给 --reference）。单闸也可独立跑：`slop_scan.py <产物路径>` 静态反 AI 味、`signature_check.py <产物目录>` 签名落地（落点数量与可见性，零落点必失败）、`composition_check.py <产物目录>` 构图契约六要素 + macrostructure 戳记（CSS/HTML 双载体）、`state_check.py <产物目录> --complexity <档位>` 状态契约（声明与 interaction-complexity 派生表一致 + 实现证据，static 豁免）、`token_lint.py <产物>` Token 与 DESIGN.md 对账、`layout_scan.py <页面.html>` 版面硬伤 L1-L12（`--render` 量真渲染矩形，`--viewports` 可扩视口）、`render_probe.py <产物.html>` 对比度/横向滚动/焦点/alt、`node ${SKILL_DIR}/scripts/structure_lint.mjs <产物>` stylelint + html-validate（需项目本地 `.sfd-tools`）、`visual_diff.py check <产物.html> --reference 参考图.png`。**前置依赖（缺啥装啥，别默认环境已配好）**：`pip install playwright && playwright install chromium`（render-probe 与视觉闭环截图）；`pip install pillow numpy`（visual-diff）；`node` + 项目本地 `.sfd-tools`（`cp -r ${SKILL_DIR}/templates/sfd-tools <仓库根>/.sfd-tools && cd <仓库根>/.sfd-tools && npm install --ignore-scripts`，structure-lint）。任一 FAIL/UNAVAIL 视为未完成，不得声称已修好；退出码 2（没扫到东西/参数拼错/环境不可用）同样不算通过。改过门禁脚本本身还要跑 `tests/` 下的契约测试与 `test_audit_gate_red.py`
- ✅ **收工必须过完工闸（finish gate）**：`python ${SKILL_DIR}/scripts/finish_gate.py <产物目录或.html> [--deep] [--reference 图]` 内部调 `gates_all.py` 并解析逐闸状态行——**收工权不往自己嘴里放，看退出码**：exit 0 只给零 FAIL、零 UNAVAIL 的轮次（optional SKIP 与 N/A 会在摘要里点名）；exit 1 继续修复（下一轮 `--round N`）；**最多修 3 轮**，第 3 轮仍有 FAIL/UNAVAIL（exit 3）必须把剩余问题原样呈报用户决策，禁止无限循环磨洋工也禁止硬说"通过"；退出码非 0 却解析不到失败项时 fail closed（同样不许 PASS），gates_all 自身没跑成（exit 2）判定无效不算通过。**运行时强制接入（Claude Code 可选）**：把脚本注册进 `settings.json` 的 `hooks.Stop`（闸没过阻断回合收工，钩子细节以官方文档为准）；TeleAgent 等无钩子运行时按上述退出码纪律执行——收工前必跑、FAIL 必须播报，不因运行时差异豁免。机检绿 ≠ 视觉达标：完工闸只锁机检面，视觉闭环照走（与 visual-loop §5 的 3 轮上限同构）
- ✅ **语义化 Token**：所有颜色、间距、字体使用语义化命名，并用 `token_lint.py` 证明没有未定义引用与死 Token
- ✅ **全网搜索结果必须经过解构优化**：不可直接照搬搜索结果，必须经过解构→分析→融合→优化四步流程
- ✅ **跨领域借鉴**：设计思考不局限于 UI 领域，主动从建筑、时尚、工业设计等领域获取灵感
- ✅ **去 AI 味**：所有设计输出必须经过反 AI 味检查清单，禁止蓝紫渐变、emoji 图标、均匀间距等 AI 味特征开端
- ✅ **交付前视觉闭环**：design 产出后必须至少一轮完整视审（渲染→截图→读图→结论带截图文件名）；复用路径的小改动同样不豁免（至少截首屏一张）；无浏览器环境（缺 Playwright）时渲染层（render_probe / layout_scan --render / 截图）整体不可用——如实播报「渲染层未验证」并给出安装命令（pip install playwright && playwright install chromium），装好后补跑；禁止拿静态检查冒充看过。截图存档 `output/screenshots/` 随交付
- ✅ **项目设计规范优先 + 固化闭环**：项目根存在 DESIGN.md / PRODUCT.md 时，涉及该项目的任何设计 / 优化 / refine / theme / animate 请求，必须先读 DESIGN.md 并以它为风格基准；用户要求偏离既有规范时，明确确认后再执行（见 §3.6）。**design 交付后必须询问是否固化风格**（写入项目根 DESIGN.md / PRODUCT.md）——用户同意后，该项目的后续任务全部走「项目级复用」路径（research 只做单问题确认）

### 禁止行为

- ❌ **跳过需求调研直接设计**：路由到 `design` 时必须先完成 research 调研，必须弹出 AskUserQuestion 对话。违反此规则视为 Skill 执行失败
- ❌ **用全局画像/历史偏好替代调研**：绝对禁止从用户全局画像（user profile）、历史记忆（global memory）、ontology、跨会话持久化数据中提取设计偏好来跳过或填充调研答案。每次设计任务的场景和要求都不同
- ❌ **跳过子命令直接执行**：必须先加载子技能再执行
- ❌ **混合多个方向随意组合**：选择一个方向并坚持
- ❌ **使用原始 hex 值而非语义 Token**：`color: #3b82f6` → `color: var(--color-primary)`
- ❌ **忽略可访问性底线**：对比度、触摸目标、键盘导航不可妥协
- ❌ **省略子命令中的任何步骤**：每个步骤都是质量保证的一部分
- ❌ **输出占位符内容**：所有内容必须是真实、完整、可用的
- ❌ **直接照搬搜索结果**：全网搜索的参考必须经过解构优化，不可原样复制
- ❌ **输出 AI 味设计**：禁止蓝紫渐变按钮、emoji 图标、灰底白卡、均匀间距、无个性排版

