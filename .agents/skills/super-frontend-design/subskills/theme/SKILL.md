---
name: super-frontend-design:theme
description: |
  主题与品牌系统模块。支持10个预设主题+自定义主题生成+品牌规范应用，输出完整 Design Token 系统（CSS变量）。
  消费 creative 阶段的视觉方向和 design-context 的品牌偏好，产出 design 阶段可直接使用的 Token 定义。
  由 super-frontend-design 主入口路由调用。
  合并来源：brand-guidelines + theme-factory
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
---

### 0. 执行前置条件（调研守卫）

> ⚠️ **完整工作流模式下**：必须接收 research 的品牌人格/情绪板 和 creative 的视觉论文。Token 必须从这两者推导，禁止从预设直接复制。

| 条件 | 检查方式 | 不满足时的行为 |
|------|---------|---------------|
| 品牌人格存在 | 检查 `pass-data.yaml` 的 `brand-personality` 字段 | **拒绝从预设主题中选择**，向上游请求品牌人格 |
| 视觉论文存在 | 检查 `pass-data.yaml` 的 `visual-thesis` 字段 | Token 推导时标注「基于风格偏好推导，非视觉论文」 |
| 独立调用 | 非主工作流串联 | **必须询问最小化场景**（用途/行业/风格偏好），禁止从全局画像填充 |

### 全局画像禁令

- ❌ 不从用户全局画像提取「喜欢什么颜色」
- ❌ 不从历史记忆提取「上次选了什么主题」
- ❌ 不从 ontology 提取品牌偏好
- 每次主题选择必须基于本次任务的上下文

---

### 1. 概述

主题系统是 super-frontend-design 的核心子技能之一，负责为任何制品（网站、应用、文档、幻灯片、报告等）提供一致的视觉风格和品牌规范。

**定位：**
- 为所有前端制品提供统一的视觉语言
- 通过 Design Token 系统实现主题的可移植性和一致性
- 支持预设主题快速应用和自定义主题灵活生成

**合并来源：**
- `brand-guidelines`：品牌规范应用，特别是 Anthropic 品牌色彩和排版系统
- `theme-factory`：主题工厂，10 个预设主题和自定义主题生成能力

**核心能力：**
- 10 个精心设计的预设主题，覆盖常见设计风格
- Anthropic 官方品牌规范完整支持
- 自定义主题生成引擎
- 三层 Design Token 架构输出
- 暗色模式自动适配

**关键约束（反安全默认）：**
- **禁止从预设主题直接复制**：Token 必须从 creative 子技能的「视觉论文」推导，每个 Token 必须说明它如何体现了视觉论文的 5 个方向（配色、排版、布局、材质、动效）
- **禁止安全配色**：如果视觉论文指定"冷峻"，不能用默认的蓝色；如果指定"温暖"，不能用默认的橙色
- **字体必须体现品牌人格**：不能默认使用 Inter，必须从 `scripts/search.py fonts` 中选择与品牌人格匹配的字体
- **Token 命名必须语义化**：`--color-primary` 不够，应使用 `--color-brand-warm` 或 `--color-accent-rebel` 等体现品牌性格的命名
- **项目规范优先**：目标项目存在 `DESIGN.md` 时，先读取既有 Token 为基准；预设/新配色与既有规范冲突时，先与用户确认，不默默覆盖

---

### 2. 预设主题参考（仅供参考 — 不可直接复制）

> ⚠️ **预设主题仅供概念参考，不直接使用。**
> 实际应用的 Token 必须从 creative 子技能的「视觉论文」的 5 个方向（配色/排版/布局/材质/动效）推导生成。
> 仅在以下情况可参考预设：(1) 用户明确说"给我推荐几个主题看看"；(2) creative 产出偏差需要验证方向。

**10 个预设主题名索引**（完整色彩调色板 11 角色 hex + 字体配对 + 视觉特征 → `references/theme-presets.md`，需要主题详情时读对应小节）：

| # | 主题 | 一句话气质 | 适合场景 |
|---|------|-----------|---------|
| 1 | Ocean Depths | 专业沉稳的海洋主题 | 企业级应用、金融平台、数据仪表板 |
| 2 | Sunset Boulevard | 温暖活力的日落色彩 | 创意机构、生活方式品牌、餐饮 |
| 3 | Forest Canopy | 自然踏实的大地色调 | 环保品牌、健康产业、教育平台 |
| 4 | Modern Minimalist | 干净当代的灰度 | 科技公司、SaaS 产品、设计工作室 |
| 5 | Golden Hour | 丰富温暖的秋季调色板 | 奢侈品品牌、高端酒店、文化机构 |
| 6 | Arctic Frost | 清凉爽脆的冬季灵感 | 健康科技、清洁能源、冬季运动 |
| 7 | Desert Rose | 柔和精致的尘土色调 | 美容护肤、室内设计、婚礼策划 |
| 8 | Tech Innovation | 大胆现代的科技美学（唯一默认深色背景） | AI/ML 产品、开发者工具、加密货币 |
| 9 | Botanical Garden | 清新有机的花园色彩 | 有机食品、瑜伽健身、心理健康 |
| 10 | Midnight Galaxy | 戏剧性的宇宙深色调（第二个默认深色） | 游戏平台、音乐流媒体、创意展示 |

> **企业级设计系统预设**：除上述 10 个风格主题外，`references/design-systems/` 还有 tdesign / ant-design / material-3 / shadcn-style 四个 Token 级预设（9-section DESIGN.md 格式）。B 端场景或用户点名某个设计系统时，以对应预设为 Token 推导的参照系——同样禁止直接复制，品牌色以 Design Brief 与视觉论文为准（详见 design 子技能 Part 2）。

---
### 3. 品牌规范（用户提供品牌资产时）

当用户提供品牌规范（品牌色 / 品牌字体 / logo 用法 / VI 手册）时，映射为 Design Token 而非硬编码：

| 品牌资产 | Token 映射规则 |
|---------|---------------|
| 品牌主色 | `--color-primary` 及其 hover/active 梯度（梯度按明度推，不用固定百分比变亮变暗） |
| 辅助色 | `--color-secondary`；成功/警告/错误语义色按品牌可读性调整 |
| 品牌字体 | `--font-display`（标题）与 `--font-body`（正文）；单字体族时按字号 + 字重分层 |
| logo | 安全间距四周预留净空（无规定时 ≥ logo 高度的四分之一），不拉伸变形、不改色 |
| 强调色 | 主 CTA / 选中态 / 进度专用；多个强调色不放在同一视觉层级 |

**两条纪律**：
- 品牌色对比度不达标时，该色只用于大面积装饰与图形，不用于文字承载——文字用品牌色的深/浅变体
- 品牌规范与本 Skill 规则冲突（对比度 / 触摸目标 / 焦点可见）时，**可访问性优先**，并向用户报告偏差项

---

### 4. 自定义主题生成

#### 4.1 生成流程

当预设主题无法满足需求时，启动自定义主题生成：

1. **收集输入**：询问用户以下信息
   - 期望的设计风格/氛围（如：温暖、专业、活泼、极简）
   - 品牌色（如有，提供 hex 值）
   - 目标受众
   - 制品类型（网站、应用、文档等）
   - 是否需要暗色模式

2. **生成调色板**：基于用户输入，生成完整调色板
   - 从品牌色推导 Primary
   - 基于色彩理论推导 Secondary、Accent、Highlight
   - 确保所有色值满足 WCAG AA 对比度要求
   - 生成语义色（Success/Warning/Error）

3. **选择字体配对**：
   - 基于风格关键词匹配字体
   - 确保标题字体和正文字体形成对比
   - 优先选择 Google Fonts 可用字体
   - 默认两族（display + body）；第 3 族只允许承担一个功能性 register（等宽用于代码/数字，或 wordmark），且全页出现不超过 2 处 slot

4. **定义视觉特征**：
   - 圆角大小（0px 锐利 → 16px 柔和）
   - 阴影强度（无 → 重）
   - 间距密度（紧凑 → 宽松）

5. **审核展示**：向用户展示生成的主题，等待确认

#### 4.2 主题命名规范

自定义主题命名遵循以下规则：
- 使用英文，PascalCase 格式
- 名称应反映主题的视觉特征
- 格式：`[形容词] [名词]`
- 示例：`Coral Reef`、`Urban Steel`、`Vintage Paper`

#### 4.3 生成后审核

向用户展示以下信息，等待确认后才应用：
- 完整调色板（含色值和用途说明）
- 字体配对（含预览效果）
- 视觉特征描述
- 暗色模式版本（如适用）
- Design Token 预览

用户可以：
- 确认应用
- 请求调整特定色值
- 请求更换字体
- 请求重新生成

---

### 5. Design Token 输出规范

#### 5.1 三层 Token 架构（要点）

**原始 Token（Primitive）** → 直接映射具体值，命名不含语义（`--color-blue-800`、`--spacing-4`、`--radius-lg`）｜**语义 Token（Semantic）** → 引用原始 Token + 承载语义（`--color-primary: var(--color-blue-800)`、`--font-heading`、`--border-color-focus`），组件引用的唯一层｜**组件 Token（Component）** → 绑定具体组件（`--button-primary-bg`、`--card-radius`、`--input-focus-border`）。

**纪律**：三层各司其职——组件样式只引用组件/语义 Token；暗色模式只覆盖语义层（原始层不动）；品牌色变化只改原始层映射。

**完整三层 CSS 示例（原始 11 类 / 语义 4 类 / 组件 5 类全量代码块）、语义映射表、命名规范** → `references/design-tokens.md`（§一架构说明、§二原始定义、§三语义映射、§四组件示例、§五 CSS 模板、附录命名规范）。产出 Token 系统前读该文件对应章节。

#### 5.2 暗色模式适配（要点）

覆盖语义 Token 而非反转颜色（原始 Token 不变）；文本对比度单独验证（不假设亮色对比自动适用）；`color-scheme: dark` 在 `<html>`；`[data-theme="dark"]` 手动切换 + `prefers-color-scheme` 自动响应双轨。**完整覆盖代码模板 + JS 切换实现 + 设计原则** → `references/design-tokens.md` §六。

#### 5.3 语义化命名规范（要点）

`--{类别}-{角色}-{状态}` 格式（`--color-primary-hover`）；状态关键词 hover/active/focus/disabled；尺寸关键词 xs/sm/md/lg/xl；**体现品牌性格的命名**（`--color-brand-warm`、`--color-accent-rebel`）——见 §0 关键约束。**完整命名格式与关键词表** → `references/design-tokens.md` 附录。
### 6. 主题应用流程

主题应用遵循严格的交互流程，确保用户始终拥有控制权：

#### 步骤 1：从视觉论文推导 Token（默认流程）

1. **读取视觉论文**：从 `pass-data.yaml` 读取 creative 子技能产出的 `visual-thesis`（含 5 个方向）
2. **（C 端品牌场景）读取选定方向**：若 `pass-data.yaml` 有 `selected-direction`，该方向的 `key-tokens` 是用户**明确选定**的锚点——Token 推导必须与其一致；视觉论文与选定方向冲突时，以选定方向为准并标注偏差（冲突说明设计方向漂了，需回报上游）
3. **读取签名**：若 `pass-data.yaml` 有 `signature` 字段，其 `expression` 描述了签名需要的视觉资源，据此推导签名专属 Token（见下方第 5 条）
3. **Token 推导**：
   - 配色方向 → 主色/辅助色/强调色/中性色
   - 排版方向 → 标题字体/正文字体/字号阶乘
   - 布局方向 → 间距密度/网格系统/构图模式
   - 材质方向 → 圆角/阴影/边框/透明度
   - 动效方向 → 过渡时长/缓动函数类型
4. **每个 Token 必须标注推导来源**：如 `--color-primary: #XXXXXX（来自视觉论文·配色方向·冷峻蓝）`；C 端场景的选定方向 Token 标注为 `--color-primary: #XXXXXX（来自选定方向 A·关键 Token）`
5. **签名专属 Token**：若 `pass-data.yaml` 有 `signature` 字段，签名的落地方式可能需要**专用 Token**（如"术语用等宽字体独立成版式单元"→ 需要 `--font-mono` + `--tracking-term`；"指标用条带承载"→ 需要 `--metric-strip-height`）。这类 Token 标注为 `--font-mono: "Xxx"（来自签名·术语版式化）`
   - **规则**：签名专属 Token 是**增量**，不得覆盖视觉论文推导出的主 Token；签名专属 Token 至少 1 个，命名为语义化且带签名语义（如 `--signature-*`）

#### 步骤 2（可选）：向用户展示主题参考

> 仅在用户明确询问"有哪些主题推荐"或 creative 产出偏差时触发。

当用户请求参考时，展示以下预设主题概览（仅名称+场景+关键词，不展示完整色值以保持视觉论文优先）：
```
🎨 可参考主题方向：

1. 🌊 Ocean Depths — 深海专业风（企业/金融/数据）
2. 🌅 Sunset Boulevard — 日落活力风（创意/生活/餐饮）
3. 🌲 Forest Canopy — 森林自然风（环保/健康/教育）
4. ⬜ Modern Minimalist — 极简当代风（科技/SaaS/设计）
5. ✨ Golden Hour — 黄金经典风（奢侈/酒店/文化）
6. ❄️ Arctic Frost — 冰雪纯净风（健康科技/清洁能源）
7. 🌸 Desert Rose — 沙漠柔和风（美容/设计/婚礼）
8. 🚀 Tech Innovation — 科技前卫风（AI/开发工具/加密）
9. 🌿 Botanical Garden — 植物清新风（有机/瑜伽/心理）
10. 🌌 Midnight Galaxy — 宇宙戏剧风（游戏/音乐/创意）
```

#### 步骤 3：从视觉论文推导（核心步骤）

- 明确询问用户选择哪个主题
- 如果用户描述了风格偏好但未指定主题，推荐最匹配的预设主题
- 如果用户需求超出预设范围，引导进入自定义主题生成流程

#### 步骤 4：展示 Design Token 并等待用户确认

> ⚠️ **这是用户唯一可以拦截和调整 Design Token 的关口。**
> theme 产出后、design 开始前，必须暂停并请求用户确认。

**向用户展示：**
```
🎨 基于您的品牌人格「{品牌人格}」和视觉论文推导的 Design Token：

| Token | 值 | 推导来源 |
|-------|-----|---------|
| --color-primary | {hex} | 视觉论文·配色方向·{关键词} |
| --color-accent | {hex} | {来源} |
| --font-display | {字体} | 视觉论文·排版方向·{关键词} |
| --font-body | {字体} | {来源} |
| --radius-base | {X}px | 视觉论文·材质方向·{关键词} |
| --space-base | {X}px | 视觉论文·布局方向·{关键词} |

签名专属 Token（如有）：
| --signature-* | {值} | 签名·{签名形态} |

暗色模式：{是/否} — {策略}

❓ 这个方案符合你的预期吗？
   - 「确认」→ 进入 design 阶段
   - 「调整配色」→ 请告诉我你想要的方向
   - 「调整字体」→ 请告诉我你偏好的字体风格
   - 「重新推导」→ 回到 creative 阶段重新评估
```

**用户确认后才继续：**
- 用户说"确认" / "可以" / "继续" → 写入 pass-data.yaml，进入 design
- 用户提出调整 → 修改对应 Token，重新展示，再次确认
- 用户说"重新推导" → 回 creative 阶段

#### 步骤 5：应用主题

- 将主题的 Design Token 注入到制品的 CSS 中
- 确保所有组件使用语义 Token 而非硬编码值
- 应用字体（通过 Google Fonts CDN 或本地字体）
- 应用暗色模式变体（如适用）

#### 步骤 6：输出 Design Token

- 生成完整的 Design Token CSS 文件
- 包含三层 Token（原始 → 语义 → 组件）
- 包含暗色模式适配
- 提供可复制粘贴的 CSS 代码块

---

### 7. 资源

#### 7.1 主题数据文件

主题数据存储在 `themes/` 目录下，每个主题一个 Markdown 文件（10 个，与 references/theme-presets.md 同构的完整规格）：

```
themes/
├── ocean-depths.md
├── sunset-boulevard.md
├── forest-canopy.md
├── modern-minimalist.md
├── golden-hour.md
├── arctic-frost.md
├── desert-rose.md
├── tech-innovation.md
├── botanical-garden.md
└── midnight-galaxy.md
```

> 主题查询优先走 `references/theme-presets.md`（带目录索引）；themes/ 的 .md 为分散副本（历史遗留，内容同构）。
> ⚠️ 历史警示：以下两项文件不存在，勿引用——`anthropic-brand.json`、`theme-showcase.pdf`（展示主题改用 theme-presets.md 的色板表）。
#### 7.2 主题视觉展示

（此文件历史上不存在——向用户展示主题用 `references/theme-presets.md` 的色板/字体表，勿声称有 PDF 预览。）每个主题展示：
- 色彩调色板色块
- 字体配对预览
- 组件样式预览（按钮、卡片、输入框）
- 暗色模式预览

#### 7.3 字体资源

所有预设主题使用的字体均来自 Google Fonts：
- 加载方式：`<link>` 标签或 `@import`
- 回退字体栈：`system-ui, -apple-system, sans-serif`
- 字体显示策略：`font-display: swap`
