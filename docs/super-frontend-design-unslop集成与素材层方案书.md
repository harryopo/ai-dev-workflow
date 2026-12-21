# super-frontend-design「unslop 集成与素材层」方案书

> 日期：2026-11-10 · 目标版本 v2.16.0 · 状态：**用户已指令"进行集成优化"，本文档归档调研结论与实施依据**
> 调研源：heydamir/unslop（13.4k★，CC BY 4.0）+ lucianlabs.dev uxui-prompt（Seokwoooo/lucian-uxui）+ 素材站检索 + 最新设计 skill 普查

---

## 一、调研结论

### 1.1 heydamir/unslop（13.4k★，Claude/Codex/Antigravity 三平台 skill）

定位：把"vibecoded 的 AI 味 UI"改造成有独立身份的设计。**与 sfd 现有能力的关系**：sfd 有"按现有风格重构"（§3.6）与"全新设计"，但缺第三种意图——**"这页是 AI 生成的，帮我去掉 AI 味但别换身份"的专项改造流**。

可借鉴机制（4 条）：
1. **审计先行 + 早期干预**：编辑前先审计、先提方向；**"如果界面已经不错，会明说并只建议小改动"**——诚实条款
2. **固定修复顺序**：spacing → color → icons → copy → type → layout → details → visuals → motion（逐 pass，每层有对应检查——与 sfd 门禁天然对齐）
3. **视觉方向从产品自身推导**：character（角色）/ world（世界观）/ 1-2 个承载颜色的"高光时刻"/ 签名细节——与 sfd 签名契约（v2.11）同源互补
4. **真实素材优先**：展示真实产品而非 glossy blob；需要场景图时生成并先展示 prompt 征求同意

### 1.2 lucianlabs.dev/en/uxui-prompt（lucian-uxui）

定位：**可交互元素库**——200 个界面元素（每个有编号，如"070 叠层 Toast""051 飞向购物车的商品卡""224 标注出处的 AI 回答"）+ 200 个动画效果，页面自动演示、可复制提示词/代码、双主题 token（`--ux-*`）、作用域隔离（`.ux`/`.uNNN` 前缀）。**自带 agent skill**（`npx skills add Seokwoooo/lucian-uxui`）。

价值：sfd「用户浏览目录」（v2.15 §4）正好缺"**元素级交互模式**"这一类——用户想挑"一个好看的删除确认交互/流式 AI 回答/贡献周格图"时，这是目前最好的可浏览源；且按编号引用 + 有 agent skill，回流通道现成。

### 1.3 元洞察：反 slop 风格本身正在饱和

Medium 文章《The Anti-Slop Look Is Now AI Slop》指出：**grain 噪点 + duotone + 编辑衬线的"反 AI 默认脸"组合，本身已成新的可识别 AI 特征**。这对 sfd 是直接警告：craft-polish §2 的 grain/duotone 建议与 saturated-lanes 的机制需要一条"元赛道"——反 slop 手法会饱和，策略必须随产品重新推导。（这正是 saturated-lanes 机制设计时预留的"增删节奏"。）

### 1.4 素材站补充（本轮检索新发现）

toools.design（2489+ 工具元目录）、freestuff.dev、freedesignresources.net、**spline.design**（浏览器 3D）、**ambientcg.com**（2000+ CC0 PBR 纹理）、**texturelabs.org**、manypixels/open-peeps/humaaans（插画）、pexels video/mixkit（视频）。

### 1.5 最新设计 skill 普查

2026 反 slop 赛道两大头部：**unslop**（heydamir）与 **hallmark**（Nutlope，50 主题+自检——sfd 的 56 条 Slop Test 与 Macrostructure/Theme 即源于 hallmark 血统，属上游致谢而非新集成）。社区有"反 slop 设计模式自身成 AI tells"的共识讨论。sfd 相对两者的差异化优势：机器门禁（他们靠人检，sfd 有九道可执行门禁）。

---

## 二、实施项（v2.16.0）

| # | 动作 | 落点 |
|---|------|------|
| 1 | **§3.6 新增「去 slop 改造」子模式**：第三种重构意图（不换身份逐层去 AI 味）；固定修复顺序九层；"已不错就明说"诚实条款；视觉方向四要素（character/world/高光时刻/签名——与签名契约联动）；受门禁全链约束 | SKILL.md §3.6 + research 审计模式变体说明 |
| 2 | **lucian-uxui 接入用户浏览目录**：新增「元素级交互/动效」浏览行；回流映射加"元素编号"接法（WebFetch 取码 → Token 化） | inspiration-sources.md §4/§5 |
| 3 | **素材站扩充**：§4 补 3D（Spline）/纹理（AmbientCG/Texturelabs）/插画（ManyPixels/Open Peeps/Humaaans）/视频（Mixkit）/元目录（toools.design/freestuff.dev） | inspiration-sources.md §4 |
| 4 | **saturated-lanes 新增元赛道 #4**：反 slop 风格自身过饱和（指纹：grain+duotone+编辑衬线组合的"高级感公式"）；craft-polish 对应手法加饱和警告 | references/saturated-lanes.md + craft-polish.md §2 注 |
| 5 | **生态入口更新**：unslop（CC BY 4.0 致谢）/ hallmark（上游）/ lucian-uxui / anti-slop 主题页 | mcp-integration.md §7 |

接线：research/design 触发词与指引、review（去 slop 改造的审查依据）；evals +3（v216-001 去 slop 改造 / v216-002 元素库回流 / v216-003 元赛道检查）；版本 2.15.0 → **2.16.0** 三处同步 + 双日志 + README 历史。

验证：audit + 8 套件 + mutation 红队 + 双位同步零差异。

## 三、不做的事

- 不引入 unslop 的 story video / fal·Replicate 生成依赖（与 sfd 的 seedream 通道重复，且引入外部付费依赖）
- 不改九道门禁结构（unslop 的"逐层检查"映射到既有门禁层，不新增脚本）
- 不动 hallmark 相关既有内容（上游血统，仅生态致谢）
