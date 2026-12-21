---
name: super-frontend-design:design
description: |
  UI/UX设计实现模块。艺术方向 + 设计系统 + 三大契约落地（签名/构图/状态）。
  知识库指针化：风格/色板/字体/UX准则/图表/技术栈详情见 references/ 与 scripts/search.py。
  必须先有 Design Brief 和设计上下文（PRODUCT.md + DESIGN.md）才能执行。
  由 super-frontend-design 主入口路由调用。
  合并来源：frontend-design + frontend-skill + frontend-ui + ui-ux-pro-max + web-design-guidelines + shadcn/ui
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, WebFetch, WebSearch
---

# Design — UI/UX 综合设计智能

## 0. 执行前置条件（调研守卫）

> ⚠️ **在执行任何设计工作前，必须通过以下检查：**

### 必须满足（二选一）

| 条件 | 检查方式 |
|------|---------|
| **A. 主工作流传入 Design Brief** | 检查 `pass-data.yaml` 或父代理传递的 Design Brief 是否存在且包含 `brand-personality` 和 `mood-board` 字段 |
| **B. 本 Skill 独立调用时完成最小化调研** | 若独立调用（非主工作流串联），必须先执行最小化调研后再设计 |

### 不满足条件时的行为

**如果 A 和 B 都不满足 → 必须拒绝执行设计，并返回主入口要求先完成 research 阶段。**返回消息说明需先完成调研，并列出三类关键缺口——设计类型（后台 / 落地页 / Dashboard / App）、页面清单与真实内容（要哪些页面？文案和数据从哪来？）、参考与反参考（想参考什么？要避开什么？）——且这些信息来自本次任务的具体需求，不能用历史偏好替代。

### 增量模式入口（对话中途微请求）

> 用户在对话中途说"转不动/动效坏了/截图看看"类碎片（主 SKILL.md §2 微意图路由命中本技能）时：直接进入对应环节——动效类问题走 Step 6.5 视觉闭环（evaluate 实测 + 复截图）；"截图看看"走渲染+截图+读图播报。**不重跑调研**（续接既有 pass-data），改动后照走该环节自检。
### 视觉呈现分级关卡（3D/建模/视频/物理效果类需求必过）

> **为什么有这一关**：实测教训——用户要求"建模 / 做 3D 效果 / 物理动效"，agent 会无声降级成 CSS 几何拼凑的"伪 3D"交付（被用户判定为"应付"）。涉及复杂视觉呈现的诉求与普通静态页面不同：**降级决定权必须交给用户，不能由 agent 静默选择**。

**触发词**：建模 / 3D / 旋转 / 翻转 / 视差 / 物理效果 / 视频背景 / 粒子 / WebGL / 交互动效。

**必须出实现方案对比表让用户选**（示例结构）：

| 路线 | 真实感 | 依赖/前提 | 风险 | 成本 |
|------|--------|----------|------|------|
| A. AI 图生视频拆帧（产品自转→滚动逐帧播放） | 照片级 | 视频 API key | 转速不均需补帧 | 高 |
| B. 程序化渲染序列帧（照片测寸+程序渲染） | 中高 | 无 | 终非照片本身 | 中 |
| C. CSS 3D 几何拼合 | 低（会被看作应付） | 无 | 真实产品场景不可接受 | 低 |

- 每条路线写清**真实感代价**——低真实感路线必须明说"可能不满足你的要求"而不是藏在快里
- 用户未选定前不进入实现；用户选定低配路线 = 显式接受其代价（写进 pass-data）
- **三视图/多视图照片不是旋转素材**：正交视图缺中间角度，硬当帧源只能得到"翻卡片"观感——需要旋转时按上表选路线
### 方向卡检查

`pass-data.yaml` 有 `direction-candidates` 但没有 `selected-direction` → **停止执行**：用户还没在 research 第 3 轮选定方向卡，退回 research 完成选择，不得自行挑一个。

### 全局画像禁令

**绝对禁止**从以下来源自动填充设计参数：
- ❌ 用户全局画像（user profile）
- ❌ 历史偏好记忆（global memory / ontology）
- ❌ 其他会话的风格选择
- ❌ 其他项目的配色方案

每次设计任务的场景、受众、目标都不同，不可复用历史数据。

> **边界**：本禁令针对跨会话 / 跨项目的历史偏好数据；**本项目自己的 DESIGN.md、PRODUCT.md 与现有代码是合法输入**——「按现有风格重构」流程正是以它们为基准（见下方额外前置与主 SKILL.md §3.6）。

### 现有风格重构场景的额外前置

> 若 Design Brief 标记 `refactor-mode: style-audit`（按现有风格重构，见主 SKILL.md §3.6）：
> 除 Design Brief 外，还必须已有**经用户确认的统一设计稿**（项目根 DESIGN.md 已生成、用户已明确确认）。
> 检查 `pass-data.yaml` 的 `spec-confirmed` 字段；缺失或未确认 → **拒绝执行**，返回主入口要求先完成设计稿确认。
>
> ⚠️ 呈现设计稿这一步不可跳过——即使用户提前说"直接改不用看了"，也必须先呈现设计稿并请求明确确认。这是防止重构盲改的最后一道闸。

### 复用阶梯与捷径注释（改现有项目代码时，v2.29 吸收 Ponytail）

> 防的是"过度生成"：顺手加没人要的包装层、重写项目里已有的组件、把"改个按钮"扩散成"重构半页"。质量优先 ≠ 全面重写——能停在第一级就没必要下到第二级。

**动手改现有代码前，停在第一个能用的层级**（逐级下降，不跳级）：

| 层级 | 动作 | 例 |
|---|---|---|
| 1 | **只改被要求的**——顺手加戏、没被要求的重构、"顺便优化"一律跳过（发现真问题记入报告留给用户决定） | 改按钮色就是改 `--color-primary`，不动间距不动结构 |
| 2 | **复用项目已有组件/类**——项目里有 Button/Card/Tag 就用，不另起一套 | 项目已有 `.chip`，新标签用它而不是新写 `.tag` |
| 3 | **用生态现成的**——组件库/工具类已有的能力不手写 | 有 lucide-react 就不手画 svg |
| 4 | **才写新代码**——且新代码入乡随俗（同 Token/同命名风格/同目录约定） | 前三级都不存在时才新建 |

改前必看：这个组件/样式被谁引用（改 class 名前 grep 引用点）；DESIGN.md/PRODUCT.md 的既定约束优先于自己的"更好方案"。

**捷径注释（shortcut note）**：本次交付里**故意走的捷径**（临时占位/降级实现/明知待补）必须在代码处留一行注释说明"这是捷径 + 什么条件下该回来补"（`/* shortcut: 临时用静态数据，接入真接口后重写此处 */`），并在交付播报里列出——不留捷径注释的捷径 = 埋雷。

---

## Part 1: 艺术方向与高级设计

### 核心原则：选择方向并坚持

目标：交付感觉刻意、高级、当代的界面。默认追求获奖级构图——一个大创意、强视觉、精简文案、严谨间距、少量令人难忘的动效。

### 设计工作流（从 Design Brief 提取，禁止自填）

> ⚠️ 以下 5 点必须从 Design Brief（或 pass-data.yaml）中**提取答案**，禁止自行判断或猜测。如果 Design Brief 中某字段缺失，必须向上游（research 阶段）请求补充，而非自行填充。

1. **目的** → 读取 Design Brief「基本信息·核心目标」字段
2. **受众** → 读取 Design Brief「基本信息·目标受众」字段
3. **情感基调** → 读取 Design Brief「设计灵魂·品牌人格」字段（14 种之一）
4. **视觉方向** → 读取 Design Brief「风格系统·视觉风格」字段 + 方向卡（research 第 3 轮选定）与 creative 深化的视觉论文
5. **一个用户应记住的事** → 从情绪板 3 个关键词与签名识别符中提炼

### Block 类型匹配

> 加载 `references/component-block-catalog.md`，根据 Design Brief 的页面清单匹配需要的 Block 类型。

| 用户场景关键词 | 自动匹配的 Block |
|--------------|-----------------|
| "落地页" / "官网" / "landing page" | Hero + Features + CTA + Footer |
| "SaaS" / "定价页" | Hero + Features + Pricing + CTA |
| "后台" / "管理系统" / "admin" | Navigation + Data Tables + Forms + Cards |
| "Dashboard" / "仪表盘" | Navigation + Cards + Data Tables |
| "App" / "移动端" | Navigation + Cards + Forms |
| "博客" / "内容" | Hero + Blog Sections + Cards |

### 工作模型（从上游输入组装，禁止自行创作）

- **视觉论文 (visual thesis)** → 从 `pass-data.yaml` 的 `visual-thesis` 字段组装（creative 子技能产出）
- **内容计划 (content plan)** → 从 Design Brief「页面与内容·页面清单」组装，不自行决定需要什么区块
- **交互论文 (interaction thesis)** → 从 Design Brief「交互需求」字段 + 品牌人格推导，非自行创意

每个区块获得一个职责、一个主导视觉想法、一个主要收获或行动。

### 美丽默认值

- 从构图开始，而非组件
- 偏好全出血 hero 或全画布视觉锚点
- 让品牌或产品名称成为最响亮的文字
- 保持文案短到几秒内可扫描
- 在添加装饰之前，先使用留白、对齐、缩放、裁剪和对比
- 限制系统：默认 display + body 两族字体，第 3 族仅限一个功能性 register 且不超过 2 处 slot；默认一种强调色
- 默认无卡片布局。使用区块、列、分隔线、列表和媒体块
- 将第一视口视为海报，而非文档

### 落地页规则

默认序列：**Hero（品牌/承诺/CTA/一个主导视觉）→ Support（一个具体功能/优惠/证明点）→ Detail（氛围/工作流/产品深度）→ Final CTA**。

**Hero 规则：**
- 只有一个构图；全出血图片或主导视觉平面
- 规范全出血规则：hero 必须边到边运行，没有继承的页面沟槽、框架容器或共享 max-width；只约束内部文本/行动列
- 品牌第一、标题第二、正文第三、CTA 第四
- 默认不要 hero 卡片、统计条、logo 云、药丸汤或浮动仪表板
- 桌面标题保持约 2-3 行，移动端一目了然
- 保持文本列窄并锚定到图像的平静区域；图上文字必须保持强对比度和清晰的点击目标

**视口预算：**
- 首屏包含 sticky/fixed 头部时，该头部计入 hero；组合高度必须在常见桌面和移动尺寸的初始视口内
- 使用 `100vh`/`100svh` hero 时，减去持久 UI chrome（`calc(100svh - header-height)`）或叠加 header 而非堆叠

**检验：** 如果移除图片后第一视口仍然有效，图片太弱。如果隐藏导航后品牌消失，层级太弱。

### App UI 风格（根据品牌人格自适应，禁止硬编码）

> ⚠️ App UI 风格必须从 Design Brief 的品牌人格推导，**禁止**所有场景都默认使用 Linear 风格。完整人格详解见 references/brand-personality-expanded.md。

| 品牌人格 | App UI 基调 | 特征 |
|----------|-----------|------|
| 极客工程师 | **Linear 风格克制** | 暗色为主、极简线条、等宽字体、Command+K 感、功能即设计 |
| 优雅艺术家 | **精雕细琢** | 圆角柔和的卡片、精致阴影层次、衬线字体点缀、艺术感微交互 |
| 活力创业者 | **明亮大胆** | 强品牌色、大圆角、弹性动效、积极向上的氛围 |
| 权威专家 | **紧凑专业** | 数据密集、清晰表格、稳重配色、功能优先 |
| 温暖朋友 | **友好柔和** | 暖色调、圆润形状、亲和力文案、手写感元素 |
| 叛逆先锋 | **粗野实验** | 不对称布局、高对比、打破常规、原始感 |
| 极简主义者 | **Ultra-minimal** | 黑白为主、几乎无装饰、极致留白、单一字体 |
| 创意总监 | **实验大胆** | 撞色拼接、非传统布局、Split Screen、大字体混搭 |
| 数据驱动 | **数据至上** | Dashboard 风格、KPI Cards、Chart Grid、冷色调数据色板 |
| 奢华高端 | **极致奢华** | 大幅 Hero、Serif 标题、黑白金配色、戏剧性排版 |
| 环保自然 | **自然有机** | 大地色调、有机形状卡片、柔和过渡、自然图片 |
| 游戏品牌 | **沉浸电竞** | 暗色沉浸、霓虹 Glow、粒子效果、排行榜 |
| 教育品牌 | **清晰友好** | 明亮安全色、大字体、进度指示器、可访问性优先 |
| 金融科技 | **可靠精确** | 深蓝+深绿、数据表格、金额格式化、稳重配色 |

**未指定品牌人格时**：不允许假设默认值，必须向上游请求品牌人格。

**通用 App UI 组织原则：** 主要工作区、导航、次要上下文或检查器、一个清晰的强调色用于行动或状态。**避免：** dashboard-card 马赛克、每个区域上的粗边框、常规产品 UI 背后的装饰渐变、多个竞争的强调色、不改善扫描的装饰性图标。如果面板可以在不丢失含义的情况下变为普通布局，移除卡片处理。

### 图像规则

图像必须做叙事工作：至少一张强有力、真实的场景摄影（而非抽象渐变或假 3D）；选用/裁剪具有稳定色调区域的图用于文字；不用带嵌入标牌/logo/排版杂乱的图；多个时刻用多张图而非拼贴；第一视口需要真实视觉锚点，装饰性纹理不够。**图像选型/裁剪/处理手法全库 → `references/media-craft.md` §2（页面含媒体元素时按其手法实施，imagery 契约落地证据从该手册取）。**

### 文案原则

- 用产品语言写作，而非设计评论；让标题承载含义；支持文案通常应是一句短句
- 削减区块间的重复；不在 UI 中包含提示语言或设计评论
- 给每个区块一个职责：解释、证明、深化或转化
- **如果删除 30% 的文案能改善页面，继续删除**

### 产品 UI 的实用文案

当工作是仪表板、应用界面、管理工具或操作工作区时，默认使用实用文案而非营销文案：
- 优先方向、状态和行动；从工作表面本身开始（KPI、图表、过滤器、表格），除非用户明确要求，不引入 hero 区块
- 区块标题说明区域是什么或用户可以在那里做什么（好："Selected KPIs""Plan status"；避免：渴望型 hero 行、隐喻、活动语言）
- **试金石检查**：如果操作员只扫描标题、标签和数字，他们能立即理解页面吗？

### 动效（艺术方向）

为视觉主导的工作交付至少 2-3 个有意动效：hero 入场序列、一个滚动链接/sticky/深度效果、一个 hover/reveal/布局过渡；偏好 Motion (motion/react) 于简单场景（区块 reveal / 布局过渡 / 滚动链接 opacity·translate·scale / sticky 叙事 / 菜单抽屉模态存在感）；动效规则——录屏可注意、移动端流畅、快且克制、全页一致、仅装饰性则移除。

**动效库选择规则表（7 场景→首选矩阵）与 GSAP 性能规范（transform 层 60fps / autoAlpha / stagger / prefers-reduced-motion）→ `references/gsap-animation-guide.md` §1「何时选择 GSAP vs Motion」**——Step 2.5 动效规划时读。

### 反模式

- 默认无卡片、无 hero 卡片；当简报要求全出血时，无框式或居中列 hero
- 每个区块不超过一个主导想法；标题不应压过品牌
- 无填充文案；除非文本位于平静、统一的一侧，否则无分屏 hero
- 字体族默认两族（display + body）；第 3 族只允许承担一个功能性 register 且不超过 2 处 slot
- 不超过一种强调色

**拒绝这些失败：** 通用 SaaS 卡片网格作为第一印象 / **hero 对半分栏（左图右文五五开——呆板对称图文两张皮，改 58/42 错位+透明底前提，见 image-text-craft §3.6）** / 白底照片直贴深色页（先过 media-craft §2.5 底色适配三选一：去底/画布框/整页配色跟图走） / 美丽图像但品牌存在感弱 / 强标题但无明确行动 / 文本背后繁忙的图像 / 重复相同情绪声明的区块 / 无叙事目的的轮播 / 由堆叠卡片而非布局构成的 App UI。

### Litmus 检查

品牌在第一屏无可误认？有强视觉锚点？仅扫描标题可理解页面？每个区块只有一个职责？卡片真的必要？动效改善层级或氛围？移除装饰性阴影后仍高级？

---

## Part 2: 风格与设计系统

> 工艺层（色彩压注三策略 / display 字体打法 / 间距节奏）见 `references/craft-polish.md`——Step 5 代码生成前过一遍其 §1-§4。
> 媒体层（背景视频 / 图片处理库 / AI 配图通道 / 图标体系 / 性能纪律）见 `references/media-craft.md`——页面含媒体元素时按其手法实施。
> 理论层（构图/色彩/排版/光影材质/空间立体/动效的**原理→参数推导**）见 `references/design-theory.md`——新场景从其 §0 四步框架推导，**每个非常规决策标注理论出处**，review 核对推导链。
> 图文层（文字压图/编辑风构图/海报化段）见 `references/image-text-craft.md`。
> 现代特性层（19 项落地模板：clamp/滚动驱动动画/View Transitions/@starting-style/anchor 定位/field-sizing/可定制 select/details 互斥/text-box/注册自定义属性）见 `references/css-modern-features.md`——**实现任何 UI 交互/转场/布局前先过一遍该文件**：能原生 CSS 解决的不写 JS，能 `@starting-style` 入场的不用 JS 弹层，能 anchor 定位的不引 Popper。
>
> **外部官方指南通道（modern-web-guidance，在线检索·深接入）**：以上文件覆盖不到的现代 Web 实现细节，走 GoogleChrome/modern-web-guidance CLI 检索官方最佳实践（三命令：`npx modern-web-guidance@latest search "<场景关键词>"` 搜索相关指南；`npx modern-web-guidance@latest retrieve "<guide-id>"` 取完整指南进上下文；`npx modern-web-guidance@latest legacy-scan <代码目录>` 扫描既有代码的过时模式——重构场景用）。
> 来源：Chrome/Edge/Firefox/MDN 四方联合维护、262 特性 + 204 实战用例、Apache-2.0。**触发时机**：设计实现遇到本文件库没有的 API/交互形态（如 built-in AI、Speculation rules、INP 诊断）；重构场景扫过时模式。**诚实降级**：网络不可用或 npx 失败时如实说明"官方指南通道不可用，改用内置 css-modern-features.md"，禁止静默跳过装作查过。

### 风格选择规则（优先级表）

| 优先级 | 规则 | 说明 |
|--------|------|------|
| 1 | `style-match` | 风格匹配产品类型（`python scripts/search.py styles <关键词>` 检索 styles-catalog.md） |
| 2 | `consistency` | 所有页面使用相同风格 |
| 3 | `no-emoji-icons` | 使用 SVG 图标（Heroicons、Lucide），不用 emoji |
| 4 | `color-palette-from-product` | 从产品/行业选择调色板（`python scripts/search.py palettes <行业>`） |
| 5 | `effects-match-style` | 阴影、模糊、圆角与所选风格对齐 |
| 6 | `platform-adaptive` | 尊重平台习惯（iOS HIG vs Material） |
| 7 | `state-clarity` | hover/pressed/disabled 状态视觉上区分但保持风格一致 |
| 8 | `elevation-consistent` | 一致的 elevation/shadow 刻度 |
| 9 | `dark-mode-pairing` | 同时设计 light/dark 变体 |
| 10 | `icon-style-consistent` | 整个产品使用一个图标集 |
| 11 | `system-controls` | 偏好原生/系统控件，仅在品牌需要时自定义 |
| 12 | `primary-action` | 每个屏幕只有一个主要 CTA |
| 13 | `blur-purpose` | 模糊表示背景消除，而非装饰 |

**风格清单**：50+ 风格与选择决策见 `references/styles-catalog.md`（不在此内联重复——检索用 `python scripts/search.py styles <关键词>`）。

### 内置设计系统预设（style-match 的起点）

`references/design-systems/` 下有四个 Token 级预设（9-section DESIGN.md 格式，见 design-context §5）。命中场景时优先以对应预设为种子，再经方向卡校准品牌色与字体：

| 场景信号 | 推荐预设 |
|---------|---------|
| 腾讯生态 / 全栈含小程序 / 求稳的 B 端 | `design-systems/tdesign.md` |
| React 中后台 / B 端模式最全诉求 | `design-systems/ant-design.md` |
| 消费级移动端 / 跨端 / 动效表达诉求 | `design-systems/material-3.md` |
| 开发者工具 / SaaS 控制台 / 现代轻量 | `design-systems/shadcn-style.md` |

> 预设只是种子不是结论：品牌色/字体/禁忌以 Design Brief 为准；预设与方向卡/视觉论文冲突时视觉论文优先（跨模块冲突规则见主 SKILL.md §7.5）。

---

## Part 3: 色彩系统

### 色彩规则

| 规则 | 说明 |
|------|------|
| `color-semantic` | 定义语义色彩 token（primary、secondary、error、surface、on-surface），组件中不用原始 hex |
| `color-dark-mode` | 暗色模式用去饱和/更浅色调变体，而非反转；单独测试对比度 |
| `color-accessible-pairs` | 前景/背景对满足 4.5:1 (AA) 或 7:1 (AAA) |
| `color-not-decorative-only` | 功能色必须包含图标/文本；避免仅色彩含义 |
| `contrast-readability` | 浅色背景上使用深色文本（slate-900 on white） |

### 色彩语义系统

语义角色清单（primary / secondary / accent / destructive / success / warning / info / background / foreground / muted / border / card / popover / ring / input / surface / on-surface）及其映射关系 → `references/design-tokens.md` §三语义 Token 映射表。产出 Token 系统时读该节；组件样式只引用语义层。

### 暗色模式对比规则

暗色用去饱和/更浅色调变体而非反转；对比度单独测试；`color-scheme: dark` 在 `<html>`；`<meta name="theme-color">` 匹配背景；原生 `<select>` 显式声明颜色（Windows 暗色）。**完整覆盖规则与代码 → `references/design-tokens.md` §六暗色模式适配。**

**调色板检索**：161 个色板按产品类型分类见 `references/palettes.md`（`python scripts/search.py palettes saas` / `python scripts/search.py palettes --id P-001`）。完整 Token 架构见 `references/design-tokens.md` 与 `references/token-mapping.md`（跨平台输出 SwiftUI/Compose/WinUI 3/Tailwind v4）。

---

## Part 4: 排版与字体

### 排版规则

| 规则 | 说明 |
|------|------|
| `line-height` | 正文 1.5-1.75 行高 |
| `line-length` | 每行 65-75 字符（移动端 35-60） |
| `font-pairing` | 匹配标题/正文字体个性 |
| `font-scale` | 一致字号刻度（如 12 14 16 18 24 32） |
| `weight-hierarchy` | 粗体标题 600-700、常规正文 400、中等标签 500 |
| `number-tabular` | 数据列、价格和计时器用 tabular 数字 |

### 排版系统规则

正文最小 16px（避免 iOS 自动缩放）；标题 `text-wrap: balance`/`text-pretty` 防孤行；数据列 `font-variant-numeric: tabular-nums`；省略号用 `…` 字符；弯引号；`10&nbsp;MB`/`⌘&nbsp;K` 不间断空格；加载态以 `…` 结尾。**行长/行高/字重完整刻度 → `references/typography.md`；字体配对检索 → `python scripts/search.py fonts <气质>`。**

**字体配对检索**：57 配对按类别见 `references/font-pairings.md`（含中文衬线/无衬线/日韩混排类别）。`python scripts/search.py fonts elegant` 按气质检索；display 字体打法与 canvas-fonts 目录见 `references/craft-polish.md`。

---

## Part 5: UX 准则

### 可访问性（CRITICAL——必须满足）

| 规则 | 说明 |
|------|------|
| `color-contrast` | 最小 4.5:1 对比度（大文本 3:1） |
| `focus-states` | 可见焦点环（交互元素 2-4px） |
| `alt-text` | 描述性 alt 文本 |
| `aria-labels` | 仅图标按钮需要 aria-label |
| `keyboard-nav` | Tab 顺序匹配视觉顺序，完整键盘支持 |
| `form-labels` | label with for 属性 |
| `skip-links` | 跳到主内容 |
| `heading-hierarchy` | 顺序 h1→h6 不跳级 |
| `color-not-only` | 不仅通过颜色传达信息 |
| `reduced-motion` | 尊重 prefers-reduced-motion |
| `escape-routes` | 模态和多步流程提供取消/返回 |

### 其他准则域（要点速览）

触摸（44×44pt / 48×48dp；`touch-action: manipulation`；按压反馈）·性能（WebP/AVIF+srcset；尺寸声明防 CLS；`font-display: swap`；>50 项列表虚拟化；>300ms 骨架）·布局（永不禁缩放；移动优先；4pt/8dp 间距；分层 z-index；无横向滚动）·动画（微交互 150-300ms；仅 transform/opacity；永不 `transition: all`；可中断）·表单（可见标签；错误内联；永不阻止粘贴）·导航（URL 反映状态；破坏性操作需确认）。**完整 99 条准则按需检索 `references/ux-guidelines.md`（`python scripts/search.py ux accessibility`）**；审查反模式清单见 Part 9 与 review 子技能。

---

## Part 6: 图表类型

25 种图表类型（折线/柱状/堆叠/面积/饼/环形/散点/雷达/热力/树形/桑基/漏斗/甘特/箱线/瀑布/旭日/和弦/力导向/地图/仪表盘等）的适用场景与推荐库见 `references/chart-types.md`（检索用 `python scripts/search.py charts line`）。

---

## Part 7: 技术栈

### 栈速查表（模板在 templates/prompt-templates/）

| 栈 | 关键要点 | 模板 |
|----|---------|------|
| React / Next.js | Next.js 15+ App Router、React 19、Tailwind v4、shadcn/ui、Motion/GSAP、Recharts | `templates/prompt-templates/react-tailwind.md` |
| Vue / Nuxt | Nuxt 3+ Composition API、Tailwind/UnoCSS、Radix Vue、Pinia | `templates/prompt-templates/vue-nuxt.md` |
| Svelte / SvelteKit | Svelte 5 runes、shadcn-svelte、LayerCake | — |
| 纯 HTML/CSS/JS | 语义 HTML5、CSS Grid/Flex、自定义属性、Container Queries、@layer | `templates/prompt-templates/html-css.md` |
| Flutter | Material 3、Provider/Riverpod、fl_chart | `templates/prompt-templates/flutter.md` |
| React Native | Expo、NativeWind、Reanimated、Gesture Handler | `templates/prompt-templates/react-native.md` |
| SwiftUI | iOS 17+、@Observable、Swift Charts、SF Symbols | `templates/prompt-templates/swiftui.md` |
| Tailwind v4 | `@theme` 替代 config、OKLCH、三层 token、`@custom-variant dark` | — |
| Electron | Electron 33+、React/Vue 前端、contextIsolation + preload | `templates/prompt-templates/electron.md` |
| Tauri | Tauri v2（Rust 后端 + Web 前端）、~3MB | `templates/prompt-templates/tauri.md` |
| PySide6 / Qt | Python 3.11+、QSS、QPropertyAnimation | `templates/prompt-templates/pyside6.md` |

### 国内企业级组件库（B 端推荐）

B 端场景优先选企业级组件库——表格、表单、上传、日期选择等重组件不自研。Token 定制一律走库的官方变量入口，禁止散弹式 CSS 覆盖：

| 组件库 | 技术栈 | Token 定制入口 | 设计人格 |
|--------|--------|---------------|---------|
| **TDesign**（腾讯） | React / Vue3 / 移动端 / 小程序 / Flutter 全栈 | CSS 变量 `--td-*` + LESS 编译期变量 | 稳固务实，中庸克制 |
| **Ant Design**（蚂蚁） | React（antd 5.x） | ConfigProvider `theme.token` + `cssVar: true` | 企业级确定性，B 端模式最全 |
| **Element Plus** | Vue 3 专属 | SCSS 变量 + CSS 变量 `--el-*` | Vue 生态 B 端事实标准 |
| **Arco Design**（字节） | React + Vue3 | Less 变量 + CSS 变量 | 字节系中后台，暗色成熟 |

**对接四条**：① 库的原生变量视为**原始 Token 层**；② `:root` 建语义映射 `--color-primary: var(--td-brand-color)`，产物只引用语义层；③ 主题定制只改库的 Token 入口，不写全局覆盖补丁；④ 自定义样式的颜色与字号必须走 `var()`（structure_lint 的 strict-value 照常生效）。

---

## Part 8: shadcn/ui 组件

**原则**：复制即拥有（组件在代码库中，非 npm 包）；基于 Radix UI 原语；Tailwind 样式；TypeScript 优先；组合模式（复合组件）优于配置。

**关键规则**：
- `cn()` 合并类（clsx + tailwind-merge）；主题走 CSS 变量（OKLCH）；新 `Field` 组件做字段布局（标签/输入/描述/错误）
- 表单：`autocomplete` + 有意义 `name`；正确 `type`/`inputmode`；永不阻止粘贴；标签可点击；提交期间 spinner；错误内联字段旁
- 图标：一个图标集（Lucide React 推荐）；图标按钮 `aria-label`；装饰性图标 `aria-hidden="true"`
- 覆盖层：Dialog 焦点陷阱 + ESC + `overscroll-behavior: contain`；Sheet/Drawer 边缘滑动；Popover 点击外关；Command Palette 键盘导航

**组件选择参考**：

| 需求 | 推荐组件 |
|------|----------|
| 按钮 | Button（default/destructive/outline/secondary/ghost/link） |
| 卡片 | Card + Header/Title/Description/Content/Footer |
| 对话框 | Dialog + Trigger/Content/Header/Footer |
| 表单字段 | Field + Label/Input/Description/Error |
| 数据表格 | Table + Header/Body/Row/Head/Cell |
| 导航 | NavigationMenu、Tabs、Breadcrumb、Menubar |
| 反馈 | Alert、Toast (Sonner)、Progress、Skeleton |
| 覆盖层 | Dialog、Sheet、Popover、Tooltip、HoverCard |
| 命令面板 | Command + Input/List/Item/Group |

**CLI**：`npx shadcn@latest init / add button card dialog`（仅在支持 npx 的网络环境可用；不可用时按官方源码手工复制组件到 `components/ui/` 并读取 `components.json` 配置——style/tailwind/aliases/iconLibrary/baseLib）。

---

## Part 9: 设计自检反模式清单

> 完整审查规范内置 `references/ux-guidelines.md`（99 条）与 review 子技能——**本地即用，无网络依赖**。设计时按下列硬红线自检：

- `user-scalable=no` / `maximum-scale=1` 禁缩放；`onPaste`+`preventDefault`；`transition: all`
- `outline-none` 无 focus-visible 替代；内联 `onClick` 导航无 `<a>`；`<div>`/`<span>` 带点击处理（应为 `<button>`）
- 图像无尺寸；大数组 `.map()` 无虚拟化；表单输入无标签；图标按钮无 `aria-label`
- 硬编码日期/数字格式（应用 `Intl.*`）；`autoFocus` 无明确理由

---

## Part 10: CLI 检索工具（真实接口）

> 本节是 references 知识库的检索入口，全部命令已实测可用（无网络依赖）：

```bash
# 检索设计数据
python scripts/search.py palettes saas              # 按关键词搜色板
python scripts/search.py palettes --id P-001        # 按 ID 查色板
python scripts/search.py fonts elegant             # 按气质搜字体配对
python scripts/search.py ux accessibility           # 搜 UX 准则
python scripts/search.py styles glassmorphism       # 搜设计风格
python scripts/search.py charts line                # 搜图表类型
python scripts/search.py tokens color               # 搜 Design Token 规范

# 生成设计系统推荐（Step 2 使用）
python scripts/search.py design-system saas          # 产品类型：saas/e-commerce/dashboard/fintech/health/education/gaming/creative/portfolio
```

**使用纪律**：检索结果只取需要的条目，不整文件读入上下文（加载预算制度见主 SKILL.md §5）。

---

## Part 11: 移动端要点

| 原则 | 说明 |
|------|------|
| 拇指友好 | 主要操作区在屏幕下半部 |
| 触摸目标 | 44×44pt（iOS）/ 48×48dp（Android） |
| 手势优先 | Swipe/Pinch/Long Press 替代悬停 |
| 安全区 | `env(safe-area-inset-*)` 适配 Notch/Dynamic Island/手势条 |
| 网络降级 | 弱网 gracefully degrade；竖屏为主 |

> **多端适配 ≠ 自适应窗口**：组件级桌面→移动转换（12 类转换模式表）、触控习惯差异、移动特有 bug 陷阱（100vh 地址栏 / fixed 键盘错位 / 安全区 / 双击缩放 / hover 悬挂 / sticky 失灵 / 输入缩放）→ `references/multi-device-adaptation.md`——移动端布局不是"塞得下"是"该是什么"：每个桌面组件过一次转换表再交付。基础项（触摸目标/安全区/手势表/组件规范）→ `references/ux-guidelines.md` 触摸节与 `references/desktop-patterns.md`；交付前 §5 执行清单逐项过，机器面由 layout_scan 渲染层双视口（1280×800 + 390×844）实测。

---

## Part 12: 桌面应用模式（Electron/Tauri/PySide6/SwiftUI）

> 完整桌面 UI 模式库见 `references/desktop-patterns.md`（10 模式），专业软件分析见 `references/professional-software.md`（11 款）。

**桌面 vs 网页核心差异**：多窗口/浮动面板/分屏；鼠标+键盘为主；快捷键是核心交互；系统集成（文件/剪贴板/托盘）；持久状态（窗口位置记忆）。

**核心 UI 模式**：Command Palette（⌘K/Ctrl+K）、三栏布局（侧栏+工作区+面板）、主侧栏、浮动面板 Inspector、系统托盘、多窗口、分屏、自定义标题栏、状态栏、文件对话框、拖放。

**技术栈 → 模板路由**：

| 用户说 | 路由到模板 |
|--------|-----------|
| "Electron 桌面应用" / "Node.js 桌面" | `templates/prompt-templates/electron.md` |
| "Tauri 桌面应用" / "Rust 桌面" | `templates/prompt-templates/tauri.md` |
| "PySide6" / "Qt 桌面应用" | `templates/prompt-templates/pyside6.md` |
| "SwiftUI" / "iOS 原生应用" / "macOS 应用" | `templates/prompt-templates/swiftui.md` |
| "桌面应用美化/重构" | 同上 + `references/professional-software.md` |

**跨平台 Design Token 映射**：见 `references/token-mapping.md`（CSS / SwiftUI / Compose / WinUI 3 / Tailwind v4 五端输出）。

---

## Part 13: 专业软件设计模式参考

> 完整分析见 `references/professional-software.md`（11 款专业软件的模式卡 + 产品类型→优先参考速查表：设计工具→Figma（无限画布+检查器）、代码编辑器→VS Code（Command Palette+三栏）、知识管理→Notion（块编辑器，次选 Figma）、任务管理→Linear（键盘优先+极简暗色，次选 Notion）、浏览器→Arc（空间导航+分屏）、AI IDE→Trae（对话×画布双栏，次选 VS Code）、音视频→DaVinci Resolve（页面化工作区）、3D→Blender（快捷键驱动）、终端→Warp（块化输出）、通用效率→Linear+VS Code）。命中产品类型时读对应条目。

---

## Part 14: 工作流（核心执行序列）

### Step 0: 需求确认

主入口 research 已完成则跳过；否则确认：设计目标/受众/功能需求/交互需求/风格（方向卡）/技术约束是否齐全。**参考搜索**：内置知识不足时触发全网搜索（协议见 research 子技能 Phase B「双通道搜索」——含诚实降级纪律：搜索失败如实播报并降级内置）。

### Step 1: 确定设计方向

- **必须接收输入**：Design Brief 的「设计灵魂」（品牌人格、情绪板、设计禁忌）+ 方向卡（research 第 3 轮选定）与 creative 的「视觉论文」
- **（按现有风格重构流程）**：视觉论文以统一设计稿（DESIGN.md）为准；实施基准 = 统一设计稿 + 统一方案里的「不一致点清单」
- 明确目的、受众、情感基调；写下视觉论文、内容计划、交互论文
- **禁忌检查**：确认设计方向没有触碰 Design Brief 中的任何设计禁忌

#### 方向来源约束

> 方向卡在 research 第 3 轮已由用户选定（全场景）。design 必须**沿用该方向**，不得重新发散、不得绕过用户选择自行改方向。creative 在 Persuade/Experience 场景对选定方向做过深化（完整视觉论文），Operate/Read 直接沿用。

| 情形 | design 的动作 |
|------|--------------|
| `pass-data.yaml` 有 `selected-direction` | 读取该方向作为唯一依据；视觉论文必须与之一致。不一致 → 🔴 报错，退回 creative |
| 有 `direction-candidates` 但无 `selected-direction` | ⛔ **停止**：用户还没选方向卡，退回 research 完成选择，不得自行挑一个 |
| 按现有风格重构流程 | 基准是统一设计稿，不适用本节 |

**擅自换方向 = 严重违规**：绕过用户选定的方向去微调参数（换几个色值、改个圆角）不叫迭代，叫换了个方向但没告知用户。

#### 签名落地（不可跳过）

> **为什么在 design 阶段做**：签名识别符从 research 挖出、在方向卡绑定到方向，但**方向只是意图，代码才是交付物**。如果签名没有在代码里真正出现，这次设计就退回成了"漂亮但可替换"的模板。design 是唯一能把签名变成可见像素的阶段。

**输入**：`pass-data.yaml` 的 `signature` 字段（方向卡选定方向时写入）。

| 情形 | design 的动作 |
|------|--------------|
| 有 `signature`（identifier + expression + anchor） | **必须落地**：在 `anchor` 指定的位置实现 `expression` 描述的签名，并在该处代码加 `/* signature: {identifier} */` 标记注释 |
| 字段缺失 | ⛔ **停止**：签名是反模板的唯一原料，缺失说明调研没做完。退回 research 补签名线索 |

**落地要求（3 条硬约束）**：

1. **标记注释必写**——签名落点处必须有 `/* signature: {identifier} */`，这是机器可判定的锚点（`scripts/signature_check.py` 靠它验收）
2. **至少 1 处**——签名可以有多个落点，但**零落点等于没做**
3. **可见性自检**——落点必须让"不认识本项目的人"能认出这是哪个产品。落在一个没人注意的角落（如 footer 版权行）不算数

**签名落点选择表**：

| 签名形态 | 首选落点 | 次选落点 |
|---------|---------|---------|
| 术语 / 黑话 | 首屏标题区、品牌词出现处 | 导航栏、CTA 文案 |
| 老用户才懂的交互 | 该交互本身的反馈态 | 关键操作按钮 |
| 独有数据 / 指标 | 指标区（用专属图表形态） | 概览卡、Hero 数字 |
| 独有动作 / 流程 | 流程指示器（进度带/步骤轴） | 提交区、空状态 |
| 独有文案语气 | 标题排版节奏 + 全站语气 | CTA、错误提示 |

**落地自检（写完代码后逐条回答）**：

- [ ] 签名在代码里真的出现了吗？（不是只在文档里说了）
- [ ] 标记注释写了吗？
- [ ] 陌生人截屏后能认出这是哪个产品吗？
- [ ] 落点在视觉焦点区吗（不是藏在页脚）？

### Step 1.5: Macrostructure 选择

> 加载 `references/macrostructures.md`，根据 Design Brief 的场景关键词自动匹配 Macrostructure。

**Domain→Macrostructure 路由表**（场景关键词 → 推荐 3 种结构，覆盖落地页/SaaS/后台/作品集/博客/电商/发布会/FAQ/字体/组件库/流程/数据/地图/平台等全部场景 + fallback）→ `references/macrostructures.md` 开头「Domain → Macrostructure 路由表」——本步骤已要求加载该文件，直接用其路由表，不在此复写。

**选择规则**：从推荐的 3 种中任选 1 种作为主结构；禁止同一项目连续使用相同 Macrostructure；用户无明确偏好选第 1 推荐；选定结构记录到 `pass-data.yaml` 的 `macrostructure` 字段。

#### Step 1.6: 构图契约落地（不可跳过）

> **为什么有这一步**：选了 macrostructure 不等于做出了那个结构——macrostructures.md 每个结构定义了六要素，但从未被强制落地。结果是"结构名对了、结构没做"，产出仍是"标题居中 + 三列卡片 + 淡灰分隔"。

**加载** `references/composition-contract.md`。**输入**：`pass-data.yaml` 的 `macrostructure` 字段（Step 1.5 选定）——有则**必须落地六要素**并写入 `composition` 字段；无则 ⛔ **停止**：回到 Step 1.5 选定结构。

**落地 3 条硬约束**：

1. **六项必须全写**——缺任一项视为未落地。六要素字段定义（heading-anchor / body-columns / divider / imagery / entrance / focus-hierarchy）与逐项落地判据 → `references/composition-contract.md`
2. **必须写进代码**——与 macrostructure stamp 同文件同区，**逐字段独立一条注释**（六条，勿连写成一行）：有独立 CSS 写 **CSS 顶部**（`/* composition: heading-anchor=各模块内 */` 等六行）；Tailwind / 单文件 HTML 写 **HTML 注释**（`<!-- composition: heading-anchor=值 -->` 六条）——门禁两种载体都认；Vue SFC 双载体可混用，同一要素只声明一次（重复取首见）。**值必须纯**：`focus-hierarchy=1` 合法、`focus-hierarchy=1（说明）` 判非法——说明文字另起普通注释（dogfood 实录：连写只解析出 1/6、带说明值判非法、states 带说明产伪 token）
3. **声明必须与实现一致**——标记只是对账锚点不是通行证：声明"负间距/留白"就得真有负 margin 或大间距；声明 `单栏 65ch` 就得有量级约束；声明 `focus-hierarchy=1` 首屏就不得有两个同级焦点

**视觉重心（focus-hierarchy）取值唯一依据**：`1`=首屏唯一焦点（Marquee Hero / Stat-Led / Photographic / Manifesto / Type Specimen）；`2`=主焦点+次焦点区（Bento Grid / Workbench / Split Studio / Feature Stack / Narrative Workflow）；`3`=三级焦点（Catalogue / Ecosystem Index / Portfolio Grid / Component Playground）。层级由 macrostructure 决定不由内容决定——选 Stat-Led 就必须让巨型数字成为唯一焦点；**同屏同级焦点 ≤ 1**；B 端 Operate 默认 `3`（信息密度是优点）但仍需声明。

**落地自检**：六项全写且值取自选定结构？六行标记进代码？声明与实现逐项对得上（对照 composition-contract §3.2 判据表）？首屏同级焦点 ≤ 1？视觉重心落点与 `heading-anchor` 声明一致？

#### Step 1.6.5: 极端文案压力测试（不可跳过，v2.29 吸收 taste-skill check.mjs）

> **为什么有这一步**：正常文案下优雅的布局，遇到真实世界就崩——标题比预想长一倍、按钮文案换语言变长、用户名 30 个字符。方向卡/结构是在"理想文案"下选的，不是在"最坏文案"下验的。

**写正式标记前，拿极端值过一遍选定结构**（脑内推演 + 写入后 layout_scan 实测双保险）：

| 压力项 | 极端值 | 看什么 |
|--------|--------|--------|
| 主标题 | 预期文案 ×2 长度（或 40+ 汉字） | 折行后是否破坏构图焦点（focus-hierarchy 是否仍成立）；字号阶是否被迫反常 |
| 副标题/正文首段 | 超短（4 字）与超长（120 字） | 超短不塌陷、超长不撑爆 hero 定高 |
| CTA 按钮文案 | 双行长度（如"免费开始 14 天试用，无需信用卡"） | 不撑破按钮 min-width；图标位不被挤丢 |
| 列表/表格首列 | 占位数据 ×2（最长公司名/最长标签） | 不换行成两行碎块；nowrap 是否溢出容器（L8） |

**不过压的表现**：构图声明依赖"标题只有一行"才成立（focus-hierarchy=1 但长标题后 hero 挤成两屏）；强调色 min-width 卡死导致按钮文案截断（L2）。过不了 → 回 Step 1.5 换更鲁棒的结构或调整约束，**不硬写**——真实文案永远比 mock 长。

#### Step 1.7: 状态契约落地（不可跳过）

> **为什么有这一步**：实测验证过——完全通过 slop_scan / token_lint / signature_check / composition_check 的页面，可以没有任何加载/空/错误态。**门禁全绿，交付物仍然只能演示 happy path**：把接口关掉、数据清空、网络断掉，用户看到一块空白。

**加载** `references/state-contract.md`。**输入**：`pass-data.yaml` 的 `interaction-complexity` 字段（research 由页面清单推导）——存在则按派生表确定必须声明的状态集，落地实现并写入 `states` 字段；缺失但页面明显有异步数据 → 自行判定档位并标注 `[档位自判，research 未提供]` 回报上游；`static` → **豁免**（静态营销页无异步数据，不要求 `/* states: */`）。

**派生表**（复杂度 → 必须声明）：`static` 无（豁免）；`basic` error、success；`moderate` loading、empty、error；`complex` loading、empty、error、no-permission；`app` loading、empty、error、success、no-permission。

**落地 3 条硬约束**：

1. **声明必须与派生表一致**——`moderate` 只声明 `loading` 一个也算没落地
2. **必须写进代码**——载体同构图契约（CSS 顶部或 HTML 注释）：`/* states: loading,empty,error */`——标记内只写状态名（v2.31 起解析器剥括号注解，但说明仍应另起注释）
3. **声明的状态必须有实现证据**——标记不是通行证。`state_check.py` 逐状态找证据（类名 / `data-state` / 文案），找不到就 FAIL。**不要为了过门禁堆标记**：写了声明但代码里没有任何加载态实现，比不写更糟——它让门禁从"防漏"退化成"看会不会抄"

**落地自检**：派生表要求的状态都声明了？每个声明状态有实现证据（骨架屏 / 空态文案 / 重试入口）？骨架屏占位与真实内容对位、内容回来不跳版？错误态说清"发生了什么 + 能做什么"？筛选无结果与数据为空是分开的两个空态（前者提示"换个筛选条件"）？

### Step 2: 生成设计系统

- `python scripts/search.py design-system <产品类型>` 生成推荐（产品类型：saas / e-commerce / dashboard / fintech / health / education / gaming / creative / portfolio）
- 选择调色板（`python scripts/search.py palettes <行业>`，Part 3 规则）
- 选择字体配对（`python scripts/search.py fonts <气质>`，Part 4 规则）
- 设计系统写入 output/（持久化到 DESIGN.md 契约）

### Step 2.5: GSAP 动效规划

> 加载 `references/gsap-animation-guide.md`，根据设计方向规划动效；桌面端动效方案见 `references/motion-patterns.md`。

1. 判断动效复杂度：简单入场/退出 → Motion；复杂时间轴/滚动/SVG → GSAP
2. 从动效库选择规则表（Part 1 动效章节）选定方案
3. 规划动效序列：入场、滚动触发、交互反馈
4. 确认无障碍：`prefers-reduced-motion` 支持
5. 选定动效方案记录到 `pass-data.yaml` 的 `animations` 字段

### Step 3: 应用 UX 准则

按 Part 5 优先级应用：CRITICAL 必须满足，HIGH 应满足，MEDIUM/LOW 推荐满足。完整 99 条按需检索 `references/ux-guidelines.md`。

### Step 4: 选择技术栈

按 Part 7 速查表确定目标栈，加载对应 `templates/prompt-templates/` 模板；B 端场景按「国内企业级组件库」小节选库。

### Step 4.5: Pre-emit 6 轴自评

> 在 Step 5 代码生成之前进行 6 轴 Pre-emit 自评（来自 references/slop-test.md）。

1. **Philosophy** — 是否有清晰设计哲学？每个视觉决策有理由？
2. **Hierarchy** — 视觉层次清晰？最重要的内容最突出？
3. **Execution** — 实现质量：代码整洁、无硬编码、语义化、可访问？
4. **Specificity** — 针对具体场景定制？还是通用模板？
5. **Restraint** — 克制？无过度装饰/动效/颜色？
6. **Variety** — 与之前输出相比有结构/布局/交互多样性？

**通过条件**：任一维度 < 3 分 → 返回 Step 1 重选 Macrostructure/风格；总分 < 24 → 返回 Step 1 重新规划；总分 ≥ 24 → 进入 Step 5。

### Step 5: 构建与审查（执行级约束）

**代码生成时必须遵守，违反任何一条必须重写：**

1. **视觉论文引用**：每个主要组件的代码注释引用视觉论文的一个具体决策（如 `/* 配色方向：冷峻，使用深蓝而非蓝紫渐变 */`）
2. **非对称布局优先**：默认非对称，仅功能需要时对称
3. **无模板检测**：生成后自检——像"又一个 SaaS 模板"（卡片网格、居中大标题、灰底白卡）必须重写
4. **设计禁忌检查**：对照 Design Brief 逐项检查，触碰必须重写
5. **品牌人格体现**：代码必须体现品牌人格（"叛逆先锋"有打破常规布局，"优雅艺术家"有精致细节）
6. **情绪板验证**：用情绪板 3 个关键词描述生成的界面，不匹配则调整
7. **字体必须有个性**：不能只用 Inter 或系统默认，至少一个有性格的字体（`python scripts/search.py fonts <气质>` 检索）
8. **输出质量门限**：必须能通过 review 子技能的 8/10 分标准（所有维度 ≥ 8 分）
9. **现代特性优先**：交互/转场/布局实现前先过 `references/css-modern-features.md`（19 项）——原生 CSS 能做的不写 JS（View Transitions 替代转场库、anchor 替代 Popper、@starting-style 替代 JS 弹层、field-sizing 替代 auto-resize、details[name] 替代互斥 JS）；该文件没有的形态走 modern-web-guidance CLI 检索

**执行播报（进入 Step 5 时发给用户）**：进入设计实现：以「{选定方向的命名运动}」为基准，落实三样契约（签名 / 构图 / 状态），完成后跑十道门禁并逐项播报结果。

**门禁结果播报（十道门禁跑完后）**：如实播报——PASS 清单简列；任何 FAIL 项列出 + 说明修复动作 + 修复后复跑结果。禁止只报绿不报红、禁止静默修复（见主 SKILL.md §5「运行播报协议」；任一退出码非 0 不得声称已修好）。

### Step 6: 交付前检查清单

**基础质量（详表见 review §4）**：品牌首屏无可误认 / 强视觉锚点 / 扫描标题可理解 / 对比度 ≥ 4.5:1 / 焦点状态齐全 / reduced-motion 尊重 / 移动端无横向滚动 / 语义 Token / 触摸目标 ≥ 44×44px。

**设计灵魂检查（不可跳过）：**
- [ ] **品牌人格体现**：这个设计看起来像"极客工程师"还是"优雅艺术家"？看不出来，重写
- [ ] **情绪板匹配**：用情绪板的 3 个词描述这个界面，是否匹配？
- [ ] **设计禁忌检查**：触碰了任何禁忌？（蓝紫渐变/emoji/灰底白卡/卡片堆砌/标准Hero）
- [ ] **模板检测**：像"又一个 SaaS 模板"？是，重写
- [ ] **字体个性**：至少一个有性格的字体？不能全是 Inter/系统默认
- [ ] **非对称检查**：布局至少一个非对称元素？不能全是居中对齐/等宽卡片
- [ ] **视觉论文追溯**：代码中的主要决策能否追溯到方向卡/视觉论文的 5 个方向？
- [ ] **签名已落地**：`/* signature: */` 标记注释是否存在？落点在视觉焦点区？陌生人截屏能认出是哪个产品吗？（零落点 = 交付模板）
- [ ] **构图契约已落地**：六项 `composition:` 标记齐全？声明与代码实际行为逐项对得上？首屏同级焦点 ≤ 1？
- [ ] **状态契约已落地**：`/* states: */` 标记与 `interaction-complexity` 派生表一致？每个声明状态有实现证据？（把接口关掉、数据清空、网络断掉，页面还剩下什么？）
- [ ] **工艺层已过**：色彩压注策略已选并写进 DESIGN.md？display 字体非 Inter 系？间距节奏非均匀？（`references/craft-polish.md` §1-§4）
- [ ] 无反模式（见 Part 9）？Design Brief 已确认？全网搜索参考已解构优化（非直接照搬）？Design Token 系统已应用？跨领域借鉴已考虑？

**交付播报与固化询问（不可跳过）：**
- [ ] **交付播报**：交付时播报交付物清单 + AI 代拟内容逐项声明（Design Brief 里标 [AI 代拟] 的项）+ 固化询问——见主 SKILL.md §5「运行播报协议」
- [ ] **询问用户是否把本次风格固化为项目设计规范**（写入项目根 DESIGN.md / PRODUCT.md）——用户同意后，该项目的后续设计/优化请求走「项目级复用」路径（research 只做单问题确认），且按主 SKILL.md §8「项目设计规范优先」执行
- [ ] **（现有风格重构流程）已询问用户是否固化风格**：同上，见主 SKILL.md §3.6

### Step 6.5: 视觉验证闭环（不可跳过——渲染 → 截图 → AI 读图深检 → 返工 → 复截图对照）

> **为什么有这一步**：前端开发最大的痛点是「看不见效果」。十道门禁全是文本/数值级检查——静态扫描查代码模式、render_probe 量数字，**没有任何环节真的看过页面**。构图契约、签名可识别性、饱和赛道这些判断全靠脑内模拟。本闭环让 AI 在交付前亲眼看到自己的产出。

**执行**：按 `references/visual-loop.md` 完整协议执行——§1 渲染分级（单 HTML→file:// 直截；项目→起 dev server；桌面应用与无浏览器情形诚实降级并播报）；§2 最小截图集（桌面 1280×800 全页 + 移动 390×844 全页 + 暗色变体 + 契约状态页）落盘 `output/screenshots/round{N}-{view}.png`；§4 视审十三问（气质对卡 / 构图对契约 / 人格对表 / 签名可见性 / 层次 / 留白 / 色彩观感 / 情绪板验证 / 移动非缩放 / 状态视觉）；§6 缺陷模式速查做读图弹药。

**循环纪律（5 条硬规则）**：
1. **零轮通过 = 违规**——至少一轮完整视审；视审结论必须引用具体截图文件名，**没有截图文件名的"检查过了"视为未执行**
2. 发现进 rework-tasks（带 `evidence: round{N}-{view}.png @ 位置描述`），与机检发现同权
3. 修复必须复截图对照——改了代码不重截 = 该轮无效（不许修你看不见的东西）
4. 上限 3 轮：第 3 轮仍有硬伤 → 带截图如实报告差距，用户决策
5. 最终轮截图随交付存档——交付即"看得见"

**播报三时点**（主 SKILL.md §5）：循环开始（"正在渲染截图自查（桌面+移动），完成后播报视觉审查结果"）→ 每轮发现（清单带截图名 + 即将返工）→ 循环通过（轮次 + 结论 + 存档路径）。

**Step 6 检查清单的执行顺序**：先过 Step 6 清单与十道门禁（机器面）→ 再走本闭环（视觉面）→ 都绿才进入交付播报。两面的发现同权进返工。

---

## Part 15: B 端/企业软件设计模式

> 用户需求命中「后台 / admin / 管理系统 / ERP / CRM / 中台 / 运营平台 / 内部工具 / 数据表格 / 审批流 / 权限」时，加载 `references/admin-enterprise-patterns.md` 获取完整模式库。交互品质基准参考 Part 13（Linear / Notion 的键盘优先与信息密度）。

**B 端执行要点（与 C 端工作流的差异）：**

1. **模式复用优先**：B 端靠用户肌肉记忆，布局用 admin-enterprise §9 的四个模板起步，不做结构创新；创新空间留给微交互、空态文案与任务编排
2. **效率三件套必做**：筛选条件进 URL、批量操作接任务中心、表格列配置可持久化
3. **五态纪律**：列表页的首次/空结果/加载/失败/无权限五个状态缺一不可（§8）
4. **视觉收敛**：正文 14px 主导、中性色主导、动效只做 150-250ms 状态反馈；禁止把营销页的 Hero/渐变/大字搬进后台（§10 差异表）
5. **门禁照常**：反 AI 味与 Token 纪律不因 B 端豁免，交付前十道门禁照跑

B 端场景优先考虑企业级组件库（Part 7「国内企业级组件库」小节），Token 定制入口与反 AI 味注意点见该小节。
