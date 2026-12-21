# Research Protocols — 调研配套协议（搜索源 / Token 提取 / 结构解构 / 参考优化）

> **用途**：research 子技能的四个配套协议集中存放于此。research/SKILL.md 保留执行时机与入口判定；执行协议细节时按需读对应小节。
> 全部协议受「参考距离分级」与「诚实降级纪律」约束（见 research/SKILL.md）。

## 目录

| 协议 | 小节 | 何时读 |
|------|------|--------|
| 搜索源清单与关键词构建 | §1 | Phase B 双通道搜索执行时 |
| 任意网站品牌 Token 提取流程 | §2 | 用户提供任意 URL 作参考时 |
| 任意网站 Macrostructure+Theme 提取（Study Verb） | §3 | 用户需要分析参考站结构特征时 |
| 参考解构与综合优化（4 步） | §4 | 搜索结果到手后、注入 Brief 前 |
| 跨领域设计借鉴 | §5 | 方向卡生成前找差异化灵感时 |
| 现有风格审计模式四步 | §6 | 用户要求按现有风格重构/统一风格/去 AI 味时 |
| Design Brief 模板与 DESIGN.md 映射 | §7 | 调研收尾产出 Brief 与 design-system.md 时 |
| 场景 × 动效推荐映射 | §8 | AI 推导段推导动效方向/粒子/节奏时 |

---

## 1. 搜索源清单与关键词构建

### 1.1 视觉参考通道站点表（找设计作品/界面截图/组件模板）

| 来源 | 搜索方式 | 能找到什么 |
|------|----------|-----------|
| Dribbble | `site:dribbble.com {关键词}` | UI 截图、按钮样式、卡片设计、配色方案 |
| Behance | `site:behance.net {关键词}` | 完整项目案例、品牌设计系统 |
| Awwwards | `site:awwwards.com {关键词}` | 获奖网站、前沿布局 |
| Mobbin | `site:mobbin.com {关键词}` | 真实 App 截图、移动端 UI 模式 |
| CollectUI | `site:collectui.com {关键词}` | 按组件分类的 UI 截图（登录页/404/设置页等） |
| Pageflows | `site:pageflows.com {关键词}` | 用户流程截图、交互模式 |
| Refero | `site:refero.design {关键词}` | 真实 Web App 截图 |
| Godly | `site:godly.website {关键词}` | 精选高设计质量网站 |
| Siteinspire | `site:siteinspire.com {关键词}` | 按风格分类的设计参考 |
| Landingfolio | `site:landingfolio.com {关键词}` | 落地页截图 |
| CSS Design Awards | `site:cssdesignawards.com {关键词}` | CSS 技术实现案例 |
| Uigarage | `site:uigarage.net {关键词}` | 按日更新的 UI 设计截图 |
| CallToInspiration | `site:calltoinspiration.com {关键词}` | UI 组件细节截图 |
| Httpster | `site:httpster.net {关键词}` | 当代网站设计参考 |
| Cult UI | `site:cult-ui.com {关键词}` | 高级动效组件、金属/玻璃材质按钮、Apple设备mockup |
| Motion Examples | `site:motion.dev/examples {关键词}` | Motion库动画示例、spring物理动画、scroll动画 |

### 1.2 视觉参考通道禁搜表（只约束视觉通道——文章源找不到实际 UI 模板）

| 禁止搜索 | 原因 |
|----------|------|
| `site:medium.com` | 博客文章，没有 UI 截图 |
| `site:smashingmagazine.com` | 设计理论文章 |
| `site:dev.to` | 开发者博客，不是设计作品 |
| `site:css-tricks.com` | CSS 教程，不是实际 UI |
| `site:freecodecamp.org` | 编程文章 |
| `site:uxdesign.cc` | UX 理论博客 |
| `site:blog.logrocket.com` | 技术文章 |
| `site:ui.dev` | 教程文章 |
| `site:web.dev` | 性能/SEO 文章，不是 UI 设计 |
| 任何其他博客/文章/教学类网站 | 视觉通道找的是设计作品，不是文章 |

### 1.3 实现方法论通道站点表（找开源方案与方法论——文章源在本通道合法）

| 来源 | 搜索方式 | 能找到什么 |
|------|----------|-----------|
| GitHub | `<场景> landing page template` site:github.com / `<功能> awesome` | 开源方案、组件库、模板仓库、awesome 聚合 |
| 官方文档 | `site:tailwindcss.com <功能>` / `site:ui.shadcn.com <组件>` / `site:gsap.com <效果>` | 组件用法、集成最佳实践 |
| 技术博客 | `site:web.dev <主题>` / `site:css-tricks.com <主题>` / `site:smashingmagazine.com <主题>` | 布局/性能/动效实现方法论 |
| 组件生态 | `<功能> npm package` / `<场景> component library` | 成熟组件方案（记录 NPM 维护状态与许可） |

### 1.4 搜索后强制步骤

```
Step A: 关键词搜索
  ├── 从 Design Brief 提取关键词（产品类型 + 页面类型 + 风格）
  ├── 用 site:设计作品平台 限定搜索
  └── 同时搜索 3-5 个设计作品平台

Step B: 打开搜索结果（WebFetch）
  ├── 对每个搜索结果，用 WebFetch 打开具体页面
  ├── 目标：看到真实的 UI 截图、组件样式、配色方案
  └── 不看：纯文字文章、博客帖子、教程（被拦截则如实报告并降级）

Step C: 提取具体设计资产
  ├── 按钮样式：截图中的按钮颜色/圆角/阴影/悬停效果
  ├── 卡片设计：卡片圆角/阴影/内边距/边框
  ├── 表单布局：标签位置/输入框样式/错误状态
  ├── 表格风格：表头颜色/行交替色/边框/分页器
  ├── 导航模式：侧边栏/顶栏/标签页/面包屑
  ├── 配色提取：主色/强调色/背景色/文字色的 hex 值
  ├── 字体识别：标题字体/正文字体/字号层级
  └── 间距节奏：section 间距/card padding/元素间距

Step D: 解构分析（4 步流程，见 §4）
```

### 1.5 搜索关键词构建模板

```
{产品类型} + {页面类型} + {具体组件} + {年份}

✅ 正确示例（能找到具体 UI）：
- "admin dashboard table filter card" → site:dribbble.com
- "backend form validation input style" → site:collectui.com
- "data table pagination checkbox dark" → site:mobbin.com
- "login page clean modern" → site:awwwards.com
- "SaaS pricing card comparison" → site:dribbble.com
- "settings page sidebar navigation" → site:pageflows.com

❌ 错误示例（只能找到文章）：
- "admin dashboard best practices" → 会搜到博客文章
- "how to design a backend panel" → 会搜到教程
- "UI design principles" → 会搜到理论文章
```

### 1.6 搜索策略

```
第一步：从 Design Brief 提取关键词
  ↓ 如 "后台管理后台 数据表格 dashboard 深色"
第二步：构建面向设计平台的搜索查询
  ↓ 格式：{具体组件描述} + site:{设计作品平台}
  ↓ 示例："data table filter dark" site:dribbble.com
第三步：多源并行搜索（3-5 个设计作品平台）
  ↓ 每个平台用略微不同的关键词
第四步：WebFetch 打开 3-5 个最佳结果
  ↓ 打开实际页面，查看 UI 截图和细节（被拦截则如实报告并降级）
第五步：提取具体设计资产
  ↓ 按钮样式/卡片布局/配色 hex 值/字体/间距
第六步：解构优化（见 §4）
```

---

## 2. 任意网站品牌 Token 提取流程

当用户提供任意网站URL（如"参考 https://example.com 的风格"）且该网站不在 corporate-design-systems.md 预置目录中时：

### Step 0: 参考距离判定（必做）

先按访客意图定距离（见 research/SKILL.md「参考距离分级」表）：
- **Operate** → 只提取布局/交互/信息密度并作结构借鉴；**跳过** Step 2 的色彩/字体/圆角
- **Persuade / Experience（默认）** → 转为原理层：Step 2 只输出色彩**策略意图**与签名识别符分析，不输出具体色值；除非用户显式要求复制
- **Read** → 提取排版系统与信息架构

### Step 1: 获取网站内容
- 使用 WebFetch 获取目标网站HTML
- 若WebFetch内容不全，用Grep搜索内联样式和CSS链接

### Step 2: 提取关键 Design Token（范围受 Step 0 距离分级约束）
- **主色**: 提取导航栏背景、CTA按钮颜色、品牌logo颜色
- **背景色**: 提取body/background颜色
- **文字色**: 提取正文文字颜色、标题文字颜色
- **字体**: 从font-family提取（标题字体 + 正文字体）
- **圆角**: 从border-radius提取按钮/卡片的圆角值
- **阴影**: 从box-shadow提取阴影特征（无阴影/轻微/厚重）
- **间距感**: 观察section padding判断留白密度

### Step 3: 推导品牌人格
基于提取的Token推导品牌人格：
- 大留白 + 轻字重 + 小圆角 → 极简主义者
- 深色背景 + 单一亮色accent → 极客工程师
- 暖色 + 大圆角 + 柔和阴影 → 温暖朋友
- 衬线字体 + 金色/金属色 + 精致间距 → 奢华高端
- 高对比 + 粗边框 + 非对称 → 叛逆先锋

### Step 4: 用户确认
展示提取结果给用户确认：
"从 {url} 提取到设计Token：
- 主色: #xxxxx
- 背景: #xxxxx
- 字体: Xxx
- 圆角: {px}
- 品牌人格推导: {类型}
是否使用此风格？[确认 / 调整]"

### Step 5: 注入 DESIGN.md
用户确认后，按 Step 0 的等级限定范围注入 output/design-system.md 的对应 Section（Persuade/Experience 默认只注入原理层结论，外观 Token 需显式复制请求）。

---

## 3. 任意网站 Macrostructure+Theme 提取（Study Verb）

> 机制源自 hallmark 的 Study Verb：从任意参考网站提取其使用的 Macrostructure 和 Theme，生成可复用的 `portable design.md`。

当用户提供参考网站URL且需要分析其结构特征时使用此流程：

### Step 1: 获取网站内容
- 使用 WebFetch 获取目标网站首页HTML
- 分析页面结构：导航位置、Hero布局、section序列、Bento/卡片使用、CTA位置、图片布局

### Step 2: 识别 Macrostructure
加载 `references/macrostructures.md`，根据页面结构匹配最接近的Macrostructure：

| 识别信号 | 对应 Macrostructure |
|---------|-------------------|
| 全幅标题+大CTA+极简 | 01-Punchy / 05-Symmetric |
| 标题→特性→Bento→CTA序列 | 02-Storytelling / 10-Showcase |
| 全屏图片+文字叠加 | 08-Editorial / 15-Cinematic |
| 暗色+数据密集布局 | 12-Data-Dense / 16-Command |
| 画廊式多图布局 | 09-Gallery / 20-Experimental |
| 标准居中Hero+卡片网格 | 03-Human / 04-Modern |

### Step 3: 识别 Theme
加载 `references/themes.md`，根据配色/字体/氛围匹配最接近的Theme：

| 视觉信号 | 对应 Theme |
|---------|----------|
| 黑底白字+单一accent色 | Luxurious / Dark Confidence |
| 彩色渐变+大胆排版 | Bold / Electric Energy |
| 极简黑白+大量留白 | Minimal / Refined Classic |
| 暖色调+圆润形状 | Warm / Human Optimistic |
| 冷色调+几何形状 | Futuristic / Confident Tech |

### Step 4: 输出 Portable Design.md

```markdown
## Portable Design — {参考网站名称}

### Macrostructure: {编号}-{名称}
- 结构描述: {简要描述}
- 适用场景: {哪些场景适合}
- 结构骨架: {各section的顺序和职责}

### Theme: {主题名称}
- 配色方向: {主色/背景/文字色}
- 字体组合: {标题/正文}
- 氛围: {关键词}

### 可复用设计决策
1. {决策1}
2. {决策2}
3. {决策3}

### 不推荐复制的部分
- {需要避免的元素}
```

### Step 5: 注入 Design Brief
将portable-design.md的关键信息注入到research的Design Brief中，供design子技能使用。

---

## 4. 参考解构与综合优化（4 步流程）

网上搜集的设计参考通常不够完美，需要经过解构、分析、融合、优化四步处理：

**Step 1: 解构（Deconstruct）**
- 拆解参考设计的组成元素：布局结构、色彩方案、排版层次、组件模式、交互方式、间距节奏
- 标注优秀元素和不足之处
- 提取可复用的设计模式

**Step 2: 分析（Analyze）**
- 分析参考设计的优点：什么让它看起来好？
- 分析参考设计的缺点：什么让它看起来差？
- 识别设计模式背后的原理：为什么这样布局？为什么用这个颜色？
- 评估与用户需求的匹配度

**Step 3: 融合（Synthesize）**
- 从多个参考中提取各自的优点
- 融合内置设计系统（色板、字体、Token）保持一致性
- 跨领域借鉴：从建筑、时尚、工业设计等领域获取灵感
- 组合成新的设计方案，而非照搬任何一个参考

**Step 4: 优化（Optimize）**
- 应用 Design Token 系统统一视觉语言
- 检查可访问性底线（对比度、触摸目标、键盘导航）
- 优化性能（图片、字体、动画）
- 确保响应式适配
- 对照反模式检查

**优化原则：**
- 参考是起点，不是终点——从参考中学习，但不复制
- 多源融合优于单一照搬——综合 3 个参考的优点 > 照搬 1 个参考
- 内置系统优先——Design Token、色板、字体对等内置资源优先使用
- 质量底线不可妥协——即使参考本身质量不高，优化后的输出必须达标

---

## 5. 跨领域设计借鉴

设计思考不应局限于 UI 领域，以下领域可提供丰富的设计灵感：

| 领域 | 借鉴内容 | 应用场景 |
|------|----------|----------|
| 建筑 | 空间层次、结构韵律、光影对比 | 页面布局、视觉层次 |
| 时尚 | 色彩搭配、材质质感、比例关系 | 配色方案、视觉风格 |
| 工业设计 | 人机交互、功能美学、材料语言 | 组件设计、交互模式 |
| 自然 | 有机曲线、渐变色彩、生长模式 | 视觉元素、动效设计 |
| 电影 | 镜头语言、色彩分级、叙事节奏 | 页面转场、视觉叙事 |
| 音乐 | 节奏感、层次感、和谐与对比 | 动效节奏、信息层次 |
| 平面设计 | 排版规则、网格系统、留白艺术 | 排版布局、视觉平衡 |
| 游戏 | 沉浸感、进度反馈、成就系统 | 用户引导、反馈机制 |
| 书法 | 笔触韵律、空间张力、气韵生动 | 品牌标识、标题设计 |
| 摄影 | 构图法则、景深关系、色彩温度 | 图片处理、视觉焦点 |

> AI生成

---

## 6. 现有风格审计模式四步（按现有风格 / 统一风格 / 去 slop 改造）

> 触发与边界判定在 research/SKILL.md「现有风格审计模式」节；本节是执行细节。

### Step 1 扫描与门禁测量（先拿证据，再开口）

扫描现有代码库的设计用法：
- CSS 变量（:root 定义）与样式文件中的实际用法（同一角色的裸值 / var() 混用情况）
- 设计系统文件（design-system.md、tokens.json、项目根 DESIGN.md）
- 框架配置（tailwind.config.js、theme.config.ts、components.json 等）
- 组件 / 页面文件中的硬编码值抽查（重点：同一角色出现多个值的场景）

对现有代码跑门禁测量（findings 即机器证据）：
- `python scripts/token_lint.py <现有代码路径>` —— 未定义引用 / 死 Token / 与 DESIGN.md 契约对账
- `python scripts/slop_scan.py <现有代码目录> --only font-size-step-count,radius-value-count,bare-hex-outside-root` —— 字号 / 圆角 / 裸色档位收敛度

产出**风格画像**：主色 / 背景 / 文字 / 字体 / 圆角 / 间距的现状提取（提取维度参照 §2 Step 2，对象换成自有代码）。

### Step 2 不一致点清单

汇总三类证据，每条附文件:行号：

| 来源 | 示例 |
|------|------|
| 门禁 findings | `radius-value-count：6 档圆角（3/6/10/12/16/999px）@ src/styles/` |
| 目测核对 | 主色 3 个值：#0F766E ×24 / #10B981 ×7 / #059669 ×3 → 建议统一 #0F766E |
| 用户已知痛点 | "颜色太乱" → 归并到具体条目再确认 |

### Step 3 统一方案确认（AskUserQuestion）

- 逐项确认：保留哪个值 / 统一到哪个 / 哪些要改 / 是否借机调整（如换主色）
- 品牌人格 / 情绪板 / 设计禁忌：**从现有证据推导**（色彩 / 字体 / 密度 → 人格映射，参照 §2 Step 3），请用户确认或修正——不从零询问
- 用户说"随便"时给推荐并请确认，不省略此步。**此处不用随机兜底**——风格审计的候选取自现有代码（保留哪个现状值），客观上存在"哪个更接近既有系统"的正解，不是同等合理的多选。

### Step 4 输出与移交

- Design Brief（追加标记 `refactor-mode: style-audit`）+ 风格画像 + 统一方案
- 移交 `design-context`：按其 §7.1 提取机制生成统一设计稿（DESIGN.md）→ 用户确认（硬门）→ 进入 design（见主 SKILL.md §3.6）

---

## 7. Design Brief 模板与 DESIGN.md 映射

```markdown
# Design Brief — {项目名称}

## 基本信息
- 设计类型：{官网/后台/App/落地页/内部工具}
- 核心目标：{一句话描述}
- 目标受众：{用户画像}[推导]

## 页面与内容（事实）
- 页面清单：{页面/区块列表，来自问题 2}
- 内容来源：{真实 / 部分+缺口清单 / AI代拟}——AI 代拟项交付时逐项声明
- 品牌资产：{logo/品牌色/字体，用户提供的记录原值；无则记"无"}

## 企业参考
- 参考对象：{品牌 / 跨领域 / 形态描述 / 无需参考}
- 参考维度：{交互模式 / 布局骨架 / 色彩体系 / 整体感觉}（多选）
- 参考距离等级：{结构借鉴 / 原理解构 / 显式复制}（按场景自动定级）
- 参考原因：{为什么选择这个参考}
- 反参考：{要避开的品牌/感觉列表；无则写"无"}

## 交互需求
- **交互复杂度**（`interaction-complexity`）：{static/basic/moderate/complex/app}——由页面清单推导，**这是下游状态契约的派生依据**，必须原样落值不得改写
- 动效需求：{无动效/微交互/中等动效/丰富动效/粒子效果}[推导]
- 动效强度：{快/标准/慢/弹性质感}[推导]
- 交互节奏：{快速高效/流畅自然/沉浸体验/活力动感}[推导]
- 粒子/WebGL：{不需要/可选/强烈推荐}[推导]
- 响应式：{桌面/平板/手机/全适配}（来自问题 5）

## 风格系统
- 视觉风格：{极简/科技/活泼/专业/...}[推导]
- 暗色模式：{需要/不需要/仅暗色}[推导]
- 品牌色：{用户提供的原值，或 [推导·方向卡]}
- 字体风格：{无衬线现代/衬线优雅/等宽极客/混搭组合/有趣个性}[推导]
- 排除风格：{不要什么}

## 设计灵魂
- 品牌人格：{14 型之一}[推导]——参考与签名线索是推导依据
- 情绪板：{3个关键词}[推导]
- 情绪板推导：{色相策略 / 字体气质 / 材质 / 动效性格}（强制，见推导规则）
- 设计禁忌：{绝对不能出现的元素列表}
- 竞品拆解：{喜欢的竞品 + 具体喜欢的点 + 提取的方向}
- 签名线索：{产品/团队独有的东西：术语/交互/指标/流程/文案语气}
- 签名识别符候选：[{形态, 落点, 识别理由}, ...]
- 文案调性：{专业/轻松/幽默/温暖/权威/简洁}[推导]
- 场景推荐：{基于设计类型推导的动效/粒子/节奏方案}

## 方向卡（第 3 轮产出）
- 方向候选：{2-3 张方向卡的完整内容}
- **选定方向：{A/B/C + 命名运动}**——下游唯一方向依据

## 技术约束
- 技术栈：{React/Vue/HTML/桌面/...}（来自问题 5）
- 性能要求：{描述}
- 国际化：{需要/不需要}
```

**DESIGN.md（output/design-system.md）九段数据来源映射**：

| Section | 数据来源 |
|---------|---------|
| 1. 视觉主题与氛围 | AI 推导段"品牌人格 + 情绪板" |
| 2. 配色 | 推导段"暗色模式" + 方向卡色板 + 参考颜色提取 |
| 3. 排版 | 推导段"字体风格" + 方向卡字体对 |
| 4. 间距 | 方向卡布局骨架推导 |
| 5. 布局与构图 | 问题 1"设计类型" + 问题 5"响应式" |
| 6. 组件 | 方向卡材质推导 |
| 7. 动效与交互 | 推导段"交互复杂度" |
| 8. 语调与品牌 | 推导段"品牌人格" |
| 9. 禁止模式 | 问题 4"设计禁忌" + anti-ai-slop.md |

---

## 8. 场景 × 动效推荐映射（供推导用，不展示给用户）

| 设计场景 | 推荐动效方向 | 粒子效果 | 交互节奏 |
|----------|-------------|---------|---------|
| 产品官网 / Landing Page | 滚动驱动 + 入场 reveal + 数字计数 | 可选低密度背景粒子 | 中等偏慢，仪式感 |
| 后台管理系统 | 无或极简 fade/slide，状态切换过渡 | ❌ 禁止 | 快，效率感 |
| 移动端 App | 手势驱动微交互 + 页面转场 | 视场景定 | 快，流畅响应 |
| 数据 Dashboard | 图表渐进绘制 + 数字步进 | ❌ 禁止 | 快，信息优先 |
| 品牌展示页 / 作品集 | 沉浸式 3D / WebGL / 视差层叠 | 可选创意粒子 | 慢，氛围感 |
| 电商 / 营销落地页 | 弹性入场 + hover 反馈 + CTA 突出 | 可选少量装饰 | 中，引导转化 |
| 金融科技 | 无动效或极简数据过渡 | ❌ 禁止 | 快，专业克制 |
| 游戏 / 娱乐 | 粒子系统 + shader + 霓虹 glow | ✅ 强烈推荐 | 快，能量感 |
| 工具 / SaaS | 功能性动效（loading、success） | ❌ 禁止 | 快，实用优先 |

> AI生成
