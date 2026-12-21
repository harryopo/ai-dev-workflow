# super-frontend-design「参考机制 2.0」方案书

> 去同质化与原创引擎接线 · **Phase 1 已实施（v2.9.0），Phase 2 已实施（v2.10.0，2026-10-23）**
>
> 日期：2026-10-16 ｜ 调研基础：3 路并行 skill 能力普查（15 个本地 skill）+ 2 路外部资料检索 + 本次会话逐行审查
> 前置：v2.8.1（现有风格重构流程）已发布
> **实施记录**：Phase 1 → v2.9.0（2026-10-16）；Phase 2 → v2.10.0（2026-10-23），落点与实际改动见该版本 `RELEASE-NOTES.md`。本文件保留为设计依据与验收标准来源。

---

## 一、问题陈述

### 1.1 触发

用户实测质疑："一开始的风格调研有用吗？模仿官网只会带来不创新、同质化。"
逐行审查后的成分结论：

| 组件 | 实际接线 | 判定 |
|------|---------|------|
| 企业参考 | 8 个大厂固定选项 + 特征级/Token 级提取（research:66-80、457-515） | 有真机制，**但是收敛力且无距离控制** |
| 品牌人格 | 14 种 × 6 维映射 → theme → review 追溯（brand-personality-expanded.md、themes.md:213） | 成色最好，闭环完整 |
| 情绪板 | 全库无"关键词 → 参数"映射，仅 review §0 事后匹配检查 | **无生成策略，名实不符** |

### 1.2 四个缺陷

- **D1 无参考距离控制**：解构四步（design:1280-1330）Step 1 提取范围含"色彩方案/排版层次"，Step 3 融合规则写着"参考 A 的布局 + 参考 B 的配色"——全流程没有任何机制防止"参考 → 接近复制"，解构是口号不是约束。
- **D2 场景未分流**：B 端（admin-enterprise 模式库明确写"模式复用是优点"）与 C 端（品牌需差异化）用同一套参考机制。C 端恰恰是最不该移植外观的场景。
- **D3 样本池窄且封闭**：第 1 轮 8 个大厂固定选项制造跨项目收敛——全世界用户被引向同样几个点。"跨领域借鉴"原则存在（design:1307 写着"从建筑、时尚、工业设计等领域获取灵感"）但没接入提问。
- **D4 情绪板无生成策略**：只被消费为传递 + 事后验证，不约束生成。

### 1.3 外部佐证（同质化是被公开验证的真实问题）

- 检索到的 2025-2026 公开讨论中，AI 设计同质化的识别特征（紫蓝渐变/圆角卡片/Inter 字体/三列网格）与 sfd 反 AI 味清单高度重合——说明**反 AI 味只覆盖了第一层：防住了"AI 默认丑"，没防住"参考驱动像"**。
- 学术侧检索到《Interrogating Design Homogenization in Web Vibe Coding》提出 "productive friction"（有效摩擦）框架——与 sfd"调研即人为摩擦"的思路同源。
- 品牌方法论侧检索到 brand territory（品牌领土）+ archetype 差异化路线——"跟随他人定位是战略错误"。
- （注：检索未返回可点击链接，以上为摘要引用，评审时可要求补充核实。）

### 1.4 关键发现：引擎已经有了，只是没接对线

sfd 的 **creative 子技能有完整发散引擎**：命名运动 → 哲学宣言 → 视觉论文 5 问（配色/排版/布局/材质/动效，creative:72-88）。
但 **design 流程走的是收敛机制**：搜索参考 → 提取（含色彩）→ 融合（A 布局 + B 配色）。
同一个 skill 里两种机制并存，C 端场景用了错的那半。**主要工作是接线，不是发明。**

---

## 二、调研发现

### 2.1 十五个本地 skill 普查总表

| skill | 关键机制 | 借鉴判定 |
|-------|---------|---------|
| **impeccable** | 四层反同质化机制（见 2.2） | ★ 主要借鉴源 |
| **awesome-design-html** | 品牌签名识别符、形态 archetype 表、When NOT to use | ★ 可借鉴 |
| design-an-interface | 并行子代理各领不同约束 → "彻底不同"方案（:26-39, :91） | 借鉴（Phase 2） |
| frontend-design | 两遍制（token 含 signature 记忆点）、"走相似 prompt 看是否殊途同归"自检（:31-35, :43） | 可借鉴 |
| algorithmic-art | 种子化变体 + 并置画廊 + "从哲学流出而非选项菜单"（:135-141, :184） | 借鉴（Phase 2） |
| brainstorming | 强制 2-3 方案带取舍 + 推荐（:27, :77-80） | 借鉴（Phase 2） |
| let-fate-decide | 结构化外部随机（12 宫位）、一决策点一抽、禁造假随机（:71-105） | 借鉴（Phase 2，可选） |
| canvas-design | 命名运动 + 同哲学内变奏（:35-50, :128-134） | 已部分在 creative |
| theme-factory | "氛围句 + 色板 + 字体"三元组、多候选确认流程（L21-26, L59） | 借鉴（情绪板升级模板） |
| design-system-patterns | 多品牌变量块（theming-architecture.md:324-350） | 小借鉴 |
| visual-design-foundations | 色相和谐生成函数（color-systems.md:317-345） | 小借鉴 |
| interaction-design | mood → 缓动标注（:48） | 小借鉴 |
| ui-ux-pro-max / web-design-guidelines / brand-guidelines | 无防同质化机制 | 不适用 |

### 2.2 impeccable 的四层机制（已核实原文，主要借鉴）

1. **anti-references 常驻字段**（reference/init.md:59-63）：访谈第 2 轮必问"要避开什么"，写入 PRODUCT.md 常驻，所有命令开工前先读。
2. **二阶反射检查**（SKILL.md:101-104）：一阶 = "从品类能否猜到主题+配色"；二阶 = "从品类+反参考能否猜到"（例："不是 SaaS 米色的 AI 工具 → 编辑排版风"就是二阶陷阱）——猜得到就重做。
3. **饱和赛道黑名单**（reference/brand.md:34-38）：原文点名 "Editorial-typographic… By 2026, every Stripe-adjacent and Notion-adjacent brand has landed here"——**Stripe 邻近风格正是 sfd 参考清单第一名**，人家已经把它标为过饱和反射。
4. **跨项目不收敛**（brand.md:63）："Don't converge across projects. Each brand surface differentiates from the last."

另可借：reflex-reject 字体黑名单（22 个，含 Inter/Playfair/Instrument Sans——比 sfd 现有 5 个宽）；register 分流（brand = 设计即产品 / product = 设计服务产品，第一个访谈问题，决定一切）。

### 2.3 普查结论

- 没有任何一个 skill 有完整反同质化方案，impeccable 最接近（黑名单 + 反参考 + 二阶反射 + 跨项目不收敛四层）。
- sfd 缺的正好是 impeccable 有的那一层；反过来，**没有任何 skill 有"参考距离分级"**（按场景决定参考能走多深）——这块 sfd 要自研，做出来会是特色。

---

## 三、改造方案

两条主线：**Phase 1 参照系修复**（修坏的，全场景）；**Phase 2 原创引擎接线**（接好的，仅 C 端品牌场景）。

> **实施状态（2026-10-23）**：Phase 1 → v2.9.0 已发布；Phase 2 → v2.10.0 已发布。实际落点与增补条款见各版本 `RELEASE-NOTES.md`，本节保留为设计依据。

### Phase 1：参照系修复（6 项）

#### P1-1 参考维度追问
第 1 轮"想参考哪家"之前先问一层：**"参考它的哪一层？"**（交互模式 / 布局骨架 / 色彩体系 / 整体感觉，multiSelect）。参考不再默认"全套"，维度选择决定后续提取范围。
落点：research 第 1 轮问题 2 改造。

#### P1-2 anti-references 字段（借 impeccable 机制 1）
第 1 轮新增一问（可跳过）：**"有没有要避开的参考 / 绝对不想要的感觉？"**
写入 Design Brief + pass-data.yaml + DESIGN.md §9 禁止模式；review §0 增加"反参考遵守检查"。
落点：research 第 1/4 轮、design-context §5、review §0。

#### P1-3 参考距离分级（自研，普查确认无人做过）
按访客意图（已有四分类）分流：

| 场景 | 参考距离 | 提取范围 | 禁止 |
|------|---------|---------|------|
| Operate（B端/工具） | 结构借鉴、Token 原创 | 布局 / 导航 / 信息密度 / 交互模式 | 提取色彩、字体进 Token |
| Persuade / Experience（C端品牌） | 原理解构、外观原创 | 为什么（受众 / 情绪 / 差异化策略 / 签名识别符） | 一切外观 Token 注入；混合式合题 |
| Read（文档/内容） | 结构为主、视觉中度原创 | 排版系统 / 信息架构 | 装饰性外观复制 |

- design 解构四步同步改造：Step 1 提取范围按分级收窄；Step 3 融合规则收紧——**禁止"参考 A 的布局 + 参考 B 的配色"这类同层混合（那正是同质化的配方）**。
- 用户显式要求"就要这个配色"→ 允许 Token 提取，但标记"显式复制请求"，且要求其余维度强制差异化。

#### P1-4 反收敛样本池
- 第 1 轮参考清单改双栏：**软件参考 | 跨领域参考**（建筑 / 印刷 / 工业 / 自然——把已有原则接入提问）。
- 新增**形态 archetype 表**（借 awesome-design-html:96-112 改造）：不想选品牌名时按形态描述选（暗底+产品UI主角 / 浅底渐变 mesh / 编辑印刷 / 硬朗单色…）。
- **已用排除**：检查代码库 theme stamp（已有机制）+ 跨项目不收敛（借 impeccable 机制 4）。
落点：research 第 1 轮 + 速查表结构。

#### P1-5 饱和赛道黑名单（借 impeccable 机制 3）
维护"当前饱和风格"清单（首发：Stripe 邻近编辑排版风、紫蓝渐变 SaaS 风、Notion 邻近米色风）。命中处理：给出"register 理由"（如"这是字面意义的杂志站"）或换方向。
落点：review/critique 检查项 + references 小清单（复用 v2.8.0 门禁的既有对账习惯）。

#### P1-6 情绪板升级（二选一，不保持现状）
推荐**升级**：借 theme-factory 三元组模板 + interaction-design mood→动效 + visual-design-foundations 色相函数——3 个关键词**强制推导**出色相策略 / 字体气质 / 材质 / 动效性格，落进 DESIGN.md 对应 section。
备选**降级**：明确标注为"沟通锚点"、从生成链摘除。
落点：research 第 4 轮 + theme 子技能 + review §0 检查表。

### Phase 2：原创引擎接线（3 项，仅 C 端品牌场景）

#### P2-1 多方向强制发散（借 algorithmic-art + brainstorming + design-an-interface）
C 端 creative 阶段产出 **2-3 个显著不同的方向**（同一 Design Brief 约束内各自完整：命名运动 + 视觉论文 + 关键 Token 提案），并置呈现、带取舍分析，用户选一个进入 theme/design。
实现可选并行子代理各领不同约束（借 design-an-interface:26-39）。用户要"稳"时提供"单方向 + 随机变体"模式。
落点：creative 子技能 + design 流程 Step 1。

#### P2-2 二阶反射检查进 review（借 impeccable 机制 2）
review/critique 增补："从品类（+反参考）能否猜到本次主题与配色？"猜得到 = 反射，标红重做。与 P1-5 黑名单联动。
落点：review §0 设计灵魂追溯扩展 / critique。

#### P2-3 结构化随机兜底（借 let-fate-decide，可选、低优先级）
"随便你定"时在同等合理的 2-3 候选中抽签（外部随机）而非默选保守项。
落点：research 追问逻辑。

---

## 四、兼容性、风险与不做的事

**兼容性**
- 全部落在 AskUserQuestion 框架内，不触碰 §0 铁律与 5 轮 15 维度框架。
- v2.8.1 现有风格重构流程豁免参考距离分级（该场景无新参考）；anti-references 仍适用。
- 不新增门禁脚本；新增检查项走 review 文档；audit_integrity 对账照常。
- evals 增补 3-4 条（参考维度追问 / anti-references / C端多方向 / 饱和赛道）。

**风险**
- R1 调研变重 → anti-references 一题封顶、允许"没有"跳过。
- R2 C 端多方向增加成本 → 仅品牌场景启用，B 端默认单方向。
- R3 改动面横跨 research / creative / design / review → 分两阶段两版本发布。
- R4 误伤已有流程 → evals 回归 + dogfood 覆盖现有风格重构。

**不做的事**
- 不废除参考机制（无参考 = 更糟的 AI 味均值；做距离控制，不做取消）。
- 不改 5 轮调研框架与 15 维度。
- 不预造"情绪板全量映射表"（用模板推导）。
- 不新增门禁脚本。

---

## 五、实施计划

### Phase 1 → v2.9.0（1 个 commit）
文件：research（第 1/4 轮 + 分级）、design（解构四步改造）、design-context（anti-references 落盘）、review（§0 检查项）、references（饱和赛道小清单）+ evals。
验证：audit 43 项 + 6 套测试 + evals 增补 + dogfood（C 端官网 ×1、B 端后台 ×1）。

### Phase 2 → v2.10.0（1 个 commit，Phase 1 验证后）
文件：creative（多方向发散）、review/critique（二阶反射）、research（结构化随机）。
验证：dogfood 多方向产出质量评估。

### 验收标准
1. 同一 brief、不同参考选择，两次产出可区分度明显提升（人工对比）。
2. C 端产出含"从品牌推导的原创决策"可追溯记录。
3. B 端与现有风格重构流程回归无损。

---

## 附录：调研方法

- 3 路并行 Explore 代理普查 15 个本地 skill（impeccable / ui-ux-pro-max / design-an-interface / frontend-design / awesome-design-html / visual-design-foundations / design-system-patterns / brand-guidelines / theme-factory / web-design-guidelines / interaction-design / algorithmic-art / canvas-design / brainstorming / let-fate-decide），逐条给 file:line 与借鉴判定；关键机制均已人工复核原文。
- 2 路外部检索（AI 设计同质化讨论 / brand territory 方法论），未返回可点击链接，摘要引用已在 1.3 标注。
- 本方案书不对应任何已实施改动；评审通过后按第五节的阶段计划执行。
