# super-frontend-design「参考生态与媒体层」方案书

> **待评审稿（未动手）** · 日期：2026-10-31 · 目标版本 v2.15.0
> 调研基础：本地 skill 资产盘点（6 个 skill 逐一探查）+ sfd 四话题缺口精查（附行号）+ 3 路外部检索（开源设计 skill 普查 / 组件库格局 2026 / B2B 落地页解剖与媒体实践）
> 前置：v2.14.0 灵感与素材层已发布（灵感站 12 个 / 组件库 19 个 / craft-polish）

---

## 一、用户诉求 → 实测缺口的映射

| 你要的 | 实测现状 | 判定 |
|---|---|---|
| 更多参考风格网站、前端设计网站 | inspiration-sources.md 已收 12 站，但缺 Figma Community、站酷 zcool、即时设计、UI8；Dribbble/Behance 无检索式；research 里已有的 Landingfolio 检索式未收编（inspiration-sources.md:22-46） | **扩容既有** |
| 组件库、UI 设计网站 | 索引 19 库 + 决策树 6 分支，但缺 Base UI/Radix/Headless UI/Park UI/Origin UI/shadcnblocks/Mantine/Untitled UI React——2026 组件库的两大趋势（headless 新贵 Base UI、block/模板层 Origin UI·shadcnblocks）全部缺席 | **扩容既有** |
| 可以直接调用 | **重大未开发资产**：mcp-integration.md 登记了 4 个 MCP（21st.dev Magic 能直接装组件、Figma、ShadCN、Open Design）但**全部无验证状态标注**；本地还有 48 个品牌可渲染 HTML（awesome-design-html）、seedream 生图 CLI、site-cloner 整站抓取——全都没接进 sfd 流程 | **新通道（本轮最大增量）** |
| 企业级宣传落地页的风格与实现手法 | **零散→接近空白**：只有 macrostructures「SaaS 标准序列」8 段顺序（:404-421）与零星提及；无 section 变体、无信任元素类型学、无转化手法（corporate-design-systems.md 是品牌目录不是落地页手法） | **新建文档** |
| 网站嵌入视频图片的精美方法 | **零散→接近空白**：UX-036 图片优化、premium 首屏禁 lazy、composition imagery 枚举——但背景视频、双色调/遮罩/overlay 处理、lightbox、配图风格选择**完全无指引**；craft-polish.md 全文零 imagery 内容 | **新建文档** |

外部佐证：组件库两大趋势（[headless 新贵 Base UI 已被 shadcn 支持](https://www.greatfrontend.com/blog/top-headless-ui-libraries-for-react-in-2026)、[block/模板层 Origin UI·shadcnblocks 崛起](https://www.supernova.io/blog/top-10-pre-built-react-frontend-ui-libraries-for-2025)）；[B2B 落地页主流解剖 = hero→信任 logo 墙→特性→社会证明→定价/CTA，案例带量化指标 > 泛泛好评](https://designrevision.com/blog/b2b-saas-landing-pages)；[hero 视频 10-30 秒循环静音 + poster 兜底 + overlay 用 CSS 层而非烤进图](https://designrevision.com/blog/b2b-saas-landing-pages)。

---

## 二、本地资产盘点（"可以直接调用"的答案）

| 资产 | 所在 | sfd 消费方式 |
|---|---|---|
| **48 个品牌可渲染 HTML**（web 26 + ios 22，单文件 36-66KB，含 `:root` 品牌 token） | awesome-design-html `assets/` | research 阶段**直接 Read 解构**——不用上网就有实物参考 |
| **Seedream 生图 CLI**（`-p` 提示词 / `--version 4.0-5.0` / `-s` 尺寸；需 ARK_API_KEY；URL 24h 过期须落盘） | byted-seedream `scripts/seedream_image_generate.py` | design 阶段 **bash 直调生成 hero 配图/产品示意图**——落地页配图不再靠占位 |
| **site-cloner 整站抓取**（SingleFile/Playwright 工具链） | site-cloner skill | 用户给 URL → 抓全站 → 喂 sfd research 解构（比 WebFetch 完整） |
| **shadcn CLI 工作流**（search/docs/info + 硬性样式规则） | shadcn skill | 并入 sfd design Part 8 作补充 |
| **Figma MCP 完整消费流程 + 排障** | figma skill | 并入 mcp-integration.md（sfd 现有 Figma 段太薄） |
| **4 个 MCP 已登记未验证**（21st.dev Magic / Figma / ShadCN / Open Design） | sfd mcp-integration.md | 升级：补验证状态列；21st.dev Magic 强调"可直接装组件进代码库" |
| ui-ux-pro-max 数据库（161 色板 CSV 等） | ui-ux-pro-max | **不可用**——本地只有 SKILL.md，数据文件未随装（不动） |

---

## 三、方案（v2.15.0，四件 + 一升级）

### A. 灵感站地图双层化（inspiration-sources.md）——含本轮核心新增「用户浏览目录」

**用户澄清后的定位**：参考网站分两层消费——**agent 检索层**（既有 §1-§3，agent 自己搜）与**用户浏览层**（新增，用户自己去逛、挑中意的东西带回来）。后者是本轮核心。

**A0 动态搜索优先（机制升级，正面回应"静态清单太少"）**：

种子清单永远只是起点——skill 运行时的规范改为：

1. **先动态搜，清单只是快捷方式**：需要灵感/组件参考时，agent 用 WebSearch 按需搜，检索式模板分三层——
   - 站内定向：`site:21st.dev <组件类型>`、`site:uiverse.io <元素>`、`site:shadcnblocks.com <场景>`
   - 品类泛搜：`<组件类型> tailwind block gallery`、`<场景> landing page examples 2026`
   - 新站发现：`<品类> ui components browse community marketplace`
2. **WebFetch 验证**：命中的页面要实际读取（确认内容质量与许可），不许只凭搜索摘要引用
3. **清单回流**：动态搜索发现的新好站，**追加回 inspiration-sources.md**（带日期与一句定位）——清单本身是活的、越用越全
4. **给用户的菜单同理**：research 阶段给用户的浏览菜单 = 动态搜索结果 + 种子清单按场景合成，不是全表砸脸

**A1 Agent 层种子清单扩容（既有小节补齐，本轮调研新增站已入表）**：
- 补站（用户浏览目录用）：Figma Community、站酷 zcool、即时设计、UI8、Landingfolio
- 补站（本轮调研新发现）：**pagedone.io**（section 级库）、**tailgrids.com/blocks**（block 库）、**shadcn.io/awesome**（社区组件目录）、**Awesome-Components**（6000+ vibe-coding 社区组件）、**heropatterns.com / svgbackgrounds.com**（SVG 图案底纹）、**Ouch by Icons8**（插画）、**Mockup World / LS Graphics**（样机）、**design-resources.com / Good Design Tools**（元目录——目录的目录，动态搜索的助推器）
- Dribbble/Behance 升级为小节：低噪音检索式 + 概念稿三警惕

**A2 用户浏览目录（新增大节 §4，按"用户想挑什么"组织——种子表，运行时由 A0 动态搜索扩充）**：

| 浏览意图 | 推荐站点（种子） | 能挑到什么 |
|---------|---------|-----------|
| **挑单个组件** | 21st.dev/community/components、uiverse.io、Aceternity/Magic UI/Cult UI 组件页、shadcn.io/awesome、Awesome-Components | 定价区/hero/卡片/动效组件的成品与源码 |
| **挑页面区块/整段** | shadcnblocks.com、Shadcn UI Blocks（约 3,900 block）、Shadcn Space、Origin UI、Tailwind Plus blocks、pagedone.io、tailgrids.com/blocks、Preline examples、Flowbite blocks | 成套 section：hero/特性组/pricing/footer |
| **挑整页气质** | §2.1 既有九站（Awwwards/Godly/Land-book…） | 整页气质与布局方向 |
| **看真实产品怎么做** | §2.2 既有三站（Mobbin/Page Flows/Refero） | 真实 App/网页的流程实录 |
| **挑图标** | lucide.dev、tabler.io/icons、phosphoricons.com、simpleicons.org、iconify.design、Untitled UI Icons、Hugeicons | 全套图标体系（配字体配对同理，一套贯穿） |
| **挑图片/插画/动效素材** | unsplash、pexels、lummi.ai（AI 图）、unDraw、Ouch by Icons8、storyset、lottiefiles、coverr（视频） | hero 配图/插画/lottie/背景视频 |
| **背景图案/纹理** | heropatterns.com、svgbackgrounds.com | 可定制 SVG 底纹（前景/背景色/透明度） |
| **样机展示** | Mockup World、LS Graphics、shots.so | 设备/浏览器样机——产品截图的高级呈现 |
| **调主题/配色** | tweakcn（shadcn 主题编辑器）、uicolors.app | 主题级配色方案 |
| **挑字体** | fontshare.com、fonts.google.com、fontpair | display/正文配对 |
| **元目录（找更多站）** | design-resources.com、Good Design Tools（400+ 工具） | 目录的目录——A0 动态搜索的助推器 |

**A3 回流映射（§5：用户挑完怎么接回来——每种"带回来"的形式对应既有机制）**：

| 用户带回 | 接法 |
|---------|------|
| 组件的 URL 或名字（如"21st.dev 的 Pricing Section 1"） | 21st.dev Magic MCP 直接装进代码库 / shadcn add / 读源码并入 Token 体系 |
| 截图 | 多模态读图解构（色/字/布局/签名候选 → 按 Design Brief 确认） |
| 页面 URL | 既有任意网站 Token 提取流程（受参考距离分级约束） |
| 整站 URL | site-cloner 抓全站 → research 审计 |
| 字体/图标/配色方案 | 直接进 Token 体系（受 craft-polish 与字体纪律约束） |

**接线**：research 第 1 轮"参考维度"确认后，若用户选"我自己看看"→ skill 按场景给出**筛选后的浏览菜单**（从 §4 挑 2-4 个站，不是全表砸脸）；用户回来说"我看中这个"→ 按 §5 映射接回。所有回流先过参考距离分级 + 饱和赛道回程检查。

### B. 组件目录扩容（component-block-catalog.md）
- 索引 +8：**Base UI**（headless 新贵，shadcn 已支持）、**Radix UI**（原语事实标准）、**Headless UI**、**Park UI**、**Origin UI**（block 层）、**shadcnblocks**（block 层）、**Mantine**（batteries-included）、**Untitled UI React**
- 决策树加一条分支说明：headless（Base UI/Radix）与 batteries-included（Mantine/企业四库）与 block 层（Origin/shadcnblocks）三条路线的本质区别——**选路线先于选库**
- Top 库接入速查 +2 行（Base UI / Mantine）

### C. 新建 references/enterprise-landing-anatomy.md（企业级宣传落地页解剖）
- **主流结构 10 段**（2026 外部检索 + macrostructures「SaaS 标准序列」对齐引用）：hero 变体（产品截图中心/视频演示/大数字）→ 信任 logo 墙（"信任桥"位置学）→ 问题/方案 → 特性组 → **社会证明七型**（logo 墙/量化指标/客户案例/证言/评级/媒体背书/用户数）→ 案例深读（B2B 必须**量化指标**而非泛泛好评）→ 定价 → FAQ → 尾部 CTA + 合规条（SOC2/GDPR——企业级特有）
- **企业级特化**：与 C 端的信任差异（安全合规/ROI 论证/采购链角色）、案例展示格式（挑战→方案→量化结果）、demo 请求型 CTA vs 自助注册
- **每段给反模式**（引用 saturated-lanes 与 anti-ai-slop 既有规则，不重复）
- 边界声明：B 端后台见 admin-enterprise-patterns.md；本文件只管**对外宣传页**

### D. 新建 references/media-craft.md（视频/图片/图标嵌入手法）
- **背景视频**：10-30s 循环静音、poster 兜底、overlay 用 CSS 层（渐变可调文字对比度，不烤进图）、移动端降级为静图、`prefers-reduced-motion` 降级（挂 render_probe 既有规则）
- **图片处理手法库**：duotone 双色调、grain 噪点质感、渐变遮罩、混合模式、圆角遮罩构图——每种给"什么时候用/反模式"
- **性能纪律**：AVIF/WebP + srcset、`fetchpriority="high"` 仅 LCP、其余 lazy、CLS 防抖（width/height）、首屏 preload 严格一个——与既有 UX-036 / premium#15 收编对齐
- **AI 生图通道**：seedream CLI 调用规范（design 产出落地页时生成 hero/示意配图：提示词模板 = 情绪板推导 + 品牌色约束 + 构图要求；URL 24h 过期必须落盘；生成图同样受反 AI 味与对比度门禁约束）
- **图标体系**：Lucide（已用）/ Tabler / Phosphor / Iconify——与字体配对同理，一套贯穿
- **lightbox/画廊**：克制使用原则与无障碍要求

### E. mcp-integration.md 升级为"可调用通道总表"
- 全表加「验证状态」列（现 4 个 MCP 全标"未验证"——诚实纪律，验证轮另排）
- 并入 figma skill 的完整消费流程与排障要点；shadcn CLI 用法并入并互链 design Part 8
- 新增「旁路工具」小节：seedream 生图 / site-cloner 抓站 / web-artifacts-builder 打包——标注各自的进入条件
- 开源 skill 生态入口：alirezarezvani/claude-skills、ComposioHQ/awesome-claude-skills（[调研来源](https://github.com/ComposioHQ/awesome-claude-skills)）——供"发现新 skill"用

---

## 四、接线、验证与不做的事

**接线**：SKILL.md §6 索引 +2 新文件行（不写计数）；research 搜索区/参考接收处引用；design imagery 相关节引用 media-craft；review 引用 landing-anatomy（marketing 类页面的审查依据）；evals +4（灵感站扩容路由 / 落地页解剖应用 / 媒体手法 / seedream 生成配图）；版本 2.14.1 → **2.15.0** 三处同步 + 双日志 + README 历史。

**验证**：audit（新文件必登记防 orphan）+ 8 套契约测试 + mutation 红队 + 双位同步零差异。

**不做的事**：不新建组件库文档（扩现有 catalog）；不重复 macrostructures 的 SaaS 序列（landing-anatomy 引用并深化变体层）；不动 ui-ux-pro-max（数据未装）；MCP 验证轮不混入本版（改动面控制）；不做 Phase 3 拆分——本轮四个动作相互独立、可一次交付。

**工作量估计**：半天（两份新文档是大头，各 200-300 行）。

---

## 五、需要你拍板的

1. **方案整体批准 / 调整**？四件（A 站点扩容 / B 库扩容 / C 落地页解剖 / D 媒体手法）+ E（MCP 升级）可全做可拆做。
2. **seedream 生图接入**确认：design 阶段自动生成配图需要 `ARK_API_KEY` 环境变量（你的环境是否可用？已配则直接接，未配则文档里标注为可选通道）。
