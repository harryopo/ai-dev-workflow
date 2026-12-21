# DESIGN.md 模板 — 11-Section Design System

> v2.29 补章：§10 响应式行为与 §11 Agent Prompt Guide（对照 Stitch DESIGN.md 官方规格补齐）；§5 补栅格与留白哲学。

> 格式遵循 Open Design `DESIGN.md` 约定，可被 Agent / Linter / Renderer 消费
> 所有 CSS 变量必须在 `:root {}` 块内

---

## 1. 视觉主题与氛围 (Visual Theme & Atmosphere)

<!-- 从 research 第 4 轮对话的"品牌人格 + 情绪板"自动填充 -->

```markdown
**品牌人格**：{极客工程师 / 优雅艺术家 / 活力创业者 / 权威专家 / 温暖朋友 / 叛逆先锋 / 极简主义者 / 创意总监 / 数据驱动 / 奢华高端 / 环保自然 / 游戏品牌 / 教育品牌 / 金融科技}

**情绪板**：{词1}、{词2}、{词3}

**设计意图**：{一句话描述这个设计应该让用户感受到什么}

**不适合的场景**：{这个设计系统明确不适用于什么}

**参考先例**：{用户选择的企业参考风格}
```

## 2. 配色 (Color)

```css
:root {
  /* 主色 */
  --color-primary: #XXXXXX;
  --color-primary-hover: #XXXXXX;
  --color-primary-light: #XXXXXX;

  /* 中性色 */
  --color-background: #XXXXXX;
  --color-surface: #XXXXXX;
  --color-surface-hover: #XXXXXX;
  --color-border: #XXXXXX;
  --color-divider: #XXXXXX;

  /* 文字色 */
  --color-text: #XXXXXX;
  --color-text-secondary: #XXXXXX;
  --color-text-tertiary: #XXXXXX;

  /* 语义色 */
  --color-success: #XXXXXX;
  --color-warning: #XXXXXX;
  --color-error: #XXXXXX;
  --color-info: #XXXXXX;

  /* 强调色 — 全屏使用不超过 2 次 */
  --color-accent: #XXXXXX;
}

/* 暗色模式覆盖 */
[data-theme="dark"] {
  --color-background: #XXXXXX;
  --color-surface: #XXXXXX;
  --color-surface-hover: #XXXXXX;
  --color-border: #XXXXXX;
  --color-text: #XXXXXX;
  --color-text-secondary: #XXXXXX;
}
```

**配色决策记录**：
- 主色选择理由：{为什么选这个色}
- 暗色模式策略：{如果启用暗色}

## 3. 排版 (Typography)

```css
:root {
  --font-display: "{Display 字体}", {fallback};
  --font-body: "{Body 字体}", {fallback};
  --font-mono: "{Mono 字体}", ui-monospace, monospace;

  /* 字号阶乘（1.25 乘法比例） */
  --text-display: 56px;
  --text-h1: 36px;
  --text-h2: 28px;
  --text-h3: 22px;
  --text-body: 16px;
  --text-small: 14px;
  --text-caption: 12px;

  /* 字间距 — ALL CAPS 必须有 ≥0.06em tracking */
  --tracking-caps: 0.08em;
  --tracking-display: -0.02em;
}
```

Font labels for catalog extraction:
Display: "{Display 字体}", {fallback}
Body: "{Body 字体}", {fallback}
Mono: "{Mono 字体}", ui-monospace, monospace

**行高规范**：
- Display / H1 (≥32px): `line-height: 1.0–1.2`
- Body (15–18px): `line-height: 1.5–1.6`
- Small (≤14px): `line-height: 1.5`

**字重系统（恰好 3 个 weight）**：
- Read (400): body copy
- Emphasize (500–550): UI text, labels, navigation
- Announce (600): headlines, buttons

## 4. 间距 (Spacing)

```css
:root {
  --space-xs: 4px;
  --space-sm: 8px;
  --space-md: 16px;
  --space-lg: 24px;
  --space-xl: 32px;
  --space-2xl: 48px;
  --space-3xl: 64px;
}
```

**正文最大宽度**：`max-width: 65ch`

## 5. 布局与构图 (Layout & Composition)

```
{左侧导航 + 右侧内容 / 单列垂直滚动 / 多列卡片网格 / 杂志式分栏}

Section 节奏：{紧-松-紧} 交替，禁止全对称。

栅格：{12 栏 / 8 栏 / 无栅格自由排版}，栏间距 --space-{X}，页边距 ≥ --space-lg。
留白哲学：{紧凑高密度（后台/工具） or 大呼吸（品牌/内容）}，同一页面内不允许全程只紧或只松。
```

## 6. 组件 (Components)

> 每个组件必须使用 CSS 语义变量。禁止硬编码 #hex 值。

### 按钮 (Button)

```css
.button-primary {
  background: var(--color-primary);
  color: white;
  border-radius: {X}px;
  padding: var(--space-sm) var(--space-lg);
  font-family: var(--font-body);
  font-weight: 600;
  transition: transform 100ms ease-in;
}
.button-primary:hover {
  background: var(--color-primary-hover);
  transform: translateY(-1px);
}
.button-primary:active {
  transform: translateY(1px);
}
.button-primary:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}
```

### 卡片 (Card)

```css
.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: {X}px;
  padding: var(--space-lg);
}
```

### 标签 / Badge

```css
.badge {
  font-size: var(--text-caption);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: var(--tracking-caps);
  padding: 2px 8px;
  border-radius: 4px;
}
.badge-success { background: rgba({success-r}, {success-g}, {success-b}, 0.15); color: var(--color-success); }
.badge-warning { background: rgba({warning-r}, {warning-g}, {warning-b}, 0.15); color: var(--color-warning); }
.badge-error   { background: rgba({error-r}, {error-g}, {error-b}, 0.15); color: var(--color-error); }
```

### 表单 (Form)

```css
.form-input {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: {X}px;
  padding: var(--space-sm) var(--space-md);
  font-family: var(--font-body);
  font-size: var(--text-body);
}
.form-input:focus {
  border-color: var(--color-primary);
  outline: none;
  box-shadow: 0 0 0 2px rgba({primary-r}, {primary-g}, {primary-b}, 0.2);
}
.form-input.error {
  border-color: var(--color-error);
}
.form-label {
  font-size: var(--text-small);
  font-weight: 500;
  color: var(--color-text-secondary);
  margin-bottom: var(--space-xs);
}
```

### 数据表格 (Data Table)

```css
.data-table {
  width: 100%;
  border-collapse: collapse;
}
.data-table th {
  background: var(--color-surface);
  color: var(--color-text-secondary);
  font-size: var(--text-small);
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: var(--tracking-caps);
  padding: var(--space-sm) var(--space-md);
  border-bottom: 1px solid var(--color-border);
  text-align: left;
}
.data-table td {
  padding: var(--space-sm) var(--space-md);
  border-bottom: 1px solid var(--color-divider);
  font-family: var(--font-mono);
  font-size: var(--text-small);
}
.data-table tr:hover td {
  background: var(--color-surface-hover);
}
```

## 7. 动效与交互 (Motion & Interaction)

```css
:root {
  --transition-fast: 100ms ease-in;
  --transition-base: 150ms ease-out;
  --transition-slow: 300ms ease-out;
}

@media (prefers-reduced-motion: reduce) {
  .button-primary { transition: none; }
}
```

**动效策略**：{无动效 / hover 微过渡 / 页面切换动画 / 粒子特效}

## 8. 语调与品牌 (Voice & Brand)

- **品牌语调**：{专业冷静 / 友好温暖 / 大胆自信 / 极简冷静}
- **微文案风格**：{命令式 / 对话式 / 技术式}
- **产品名称**：{来自用户输入}

## 9. 禁止模式 (Anti-patterns)

> 详见 `references/anti-ai-slop.md`。summary below:

```
1. 禁止 AI 默认色（#6366f1 / #4f46e5 / #8b5cf6 等）
2. 禁止两色渐变 Hero
3. 禁止 emoji 作为功能图标
4. h1/h2 必须使用 var(--font-display)
5. 禁止圆角卡片 + 彩色左边框
6. 禁止假指标
7. 禁止填充文案
8. 禁止标准 Hero→Features→Pricing→FAQ→CTA 序列
9. 禁止外部占位图片 CDN
10. 禁止超过 12 个裸 hex 值在 :root 之外
11. var(--accent) 每屏使用 ≤2 次
12. 禁止装饰性 blob/wave SVG
13. 禁止完美对称布局
14. 每个 section 应有 data-section-id
15. 禁止编造可验证事实（地址/电话/公司信息——只来自 Brief 或标 [待客户确认]）
```

## 10. 响应式行为 (Responsive Behavior)

> 组件级转换细则（桌面→移动逐组件映射）不在 DESIGN.md 重复——见 `references/multi-device-adaptation.md`。本节只记本项目自己的断点与折叠决策。

```
断点：{例如 sm 640 / md 768 / lg 1024 / xl 1280——写实际 px，不同框架不同源按项目为准}

每档折叠什么：
- sm：{导航→抽屉；表格→卡片列表（保留 3-4 核心列）}
- md：{侧栏→底部 Tab；hover 交互→点按替代}
- lg：{默认桌面完整形态}

触控目标 ≥ 44×44px；移动端 input ≥16px（防 iOS 聚焦缩放）；底部固定元素补 safe-area。
```

---

## 11. Agent Prompt Guide（写给下一个接手的会话）

> 场景：后续会话不读全文本也能对齐——新接到本项目的编码/设计会话，一眼拿到速查与即用提示。

```
风格基调一句话：{例如"路透社新闻终端的冷峻数据感，不是营销页"}
色彩速查：主色 {hex} / 强调色 {hex}（每屏限 2 次）/ 背景与文字 {hex} on {hex}（对比度 {比值}）
字体速查：display {字体} / 正文 {字体} / mono {字体}
最常引用的 3 条规则：{从 §9 禁止模式与本 DESIGN.md 中挑本项目最容易犯的，如"禁紫蓝渐变""accent 每屏≤2 次""暗色不反色"}
即用提示词：{新会话开场可直接粘贴的提示词，例如"按 DESIGN.md 续写 XX 页，保持 --font-display 标题与 65ch 版心"}
```

---

## 使用说明

1. research 阶段结束时自动填充此模板的 `{}` 占位符
2. 所有颜色值必须验证 WCAG AA 对比度（≥4.5:1）
3. 暗色模式覆盖值必须不同于 light 模式值
4. 组件 CSS 中不得出现裸 hex 值 — 必须使用 `var(--color-*)`

> AI生成
