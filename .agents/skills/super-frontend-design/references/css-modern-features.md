# CSS 2025-2026 现代特性指南

> 优先使用这些原生CSS特性，减少JS依赖，提升性能和视觉质量。
> 覆盖 19 个设计高频特性。完整官方库（262 特性，Chrome/Edge/Firefox/MDN 联合维护）可在线检索：`npx modern-web-guidance@latest search "<场景>"`。

---

## 1. 流式排版 clamp()

### 用途
一行代码实现响应式字号，不需要媒体查询断点。

### 代码模板
```css
/* 语法: clamp(最小值, 首选值(视口单位), 最大值) */
h1 {
  font-size: clamp(2rem, 5vw, 3.5rem);
}

/* 推荐字号阶 */
:root {
  --fs-display: clamp(2.5rem, 7vw, 5.5rem);
  --fs-h1: clamp(2rem, 5vw, 3.5rem);
  --fs-h2: clamp(1.5rem, 4vw, 2.5rem);
  --fs-h3: clamp(1.25rem, 2.5vw, 1.875rem);
  --fs-body: clamp(1rem, 0.5vw + 0.875rem, 1.125rem);
}
```

### 间距也可以用clamp
```css
.section {
  padding-top: clamp(3rem, 8vw, 8rem);
  padding-bottom: clamp(3rem, 8vw, 8rem);
}
```

---

## 2. Scroll-driven Animations（滚动驱动动画）

### 用途
不用JS监听scroll事件，纯CSS实现滚动触发动画和视差效果。浏览器支持: Chrome/Edge/Safari 17.4+。

### 元素进入视口时淡入上移
```css
@keyframes fade-up {
  from { opacity: 0; transform: translateY(40px); }
  to { opacity: 1; transform: translateY(0); }
}

.fade-up {
  animation: fade-up linear both;
  animation-timeline: view();
  animation-range: entry 0% entry 60%;
}
```

### 滚动进度条
```css
@keyframes grow-bar {
  from { transform: scaleX(0); }
  to { transform: scaleX(1); }
}

.scroll-progress {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: var(--color-primary);
  transform-origin: left;
  animation: grow-bar linear;
  animation-timeline: scroll(root);
  z-index: 100;
}
```

### 视差背景
```css
@keyframes parallax-slow {
  from { transform: translateY(0); }
  to { transform: translateY(-100px); }
}

.hero-bg {
  animation: parallax-slow linear;
  animation-timeline: scroll(root);
  animation-range: 0 60vh;
}
```

### 图片reveal效果
```css
@keyframes reveal {
  from { clip-path: inset(0 100% 0 0); }
  to { clip-path: inset(0 0 0 0); }
}

.img-reveal {
  animation: reveal 1s cubic-bezier(0.77, 0, 0.175, 1) both;
  animation-timeline: view();
  animation-range: entry 0% entry 50%;
}
```

### 注意事项
- 降级: 使用 `@supports (animation-timeline: view())` 包裹
- 不支持的浏览器: 元素默认显示，无动画（优雅降级）
- Motion库(如Motion/react)有useScroll钩子作为JS备选

---

## 3. Container Queries（容器查询）

### 用途
响应式基于组件容器宽度而非视口宽度，真正的组件化响应式。

### 代码模板
```css
/* 定义容器 */
.card-container {
  container-type: inline-size;
  container-name: card;
}

/* 基于容器宽度的样式 */
@container card (min-width: 400px) {
  .card {
    display: grid;
    grid-template-columns: 200px 1fr;
    gap: 1.5rem;
  }
}

@container card (max-width: 399px) {
  .card {
    display: flex;
    flex-direction: column;
  }
  .card-image {
    width: 100%;
    aspect-ratio: 16/9;
  }
}
```

### 使用场景
- Bento Grid中不同大小卡片内的布局适配
- 组件在侧边栏(窄)和主内容区(宽)中自动调整
- 列表在不同容器中自动切换grid/flex布局

---

## 4. :has() 选择器（父选择器）

### 用途
根据子元素状态设置父元素样式，实现复杂交互而无需JS。

### 代码模板
```css
/* 表单输入有错误时，整个form group变红 */
.form-group:has(.error-message) {
  border-color: #ef4444;
}

/* 卡片包含图片时调整内边距 */
.card:has(img) {
  padding: 0;
}
.card:has(img) .card-content {
  padding: 1.5rem;
}

/* 导航栏有打开的下拉菜单时增加背景模糊 */
nav:has([aria-expanded="true"]) {
  backdrop-filter: blur(12px);
  background: rgb(255 255 255 / 0.8);
}

/* 图片加载失败时显示占位 */
img:has(+ .img-fallback) {
  display: none;
}
```

---

## 5. text-wrap 文字排版控制

### 用途
自动平衡标题文字换行，避免孤字/孤行。

### 代码模板
```css
/* 标题文字平衡换行，避免一行只有1-2个字 */
h1, h2, h3 {
  text-wrap: balance;
}

/* 正文段落漂亮排版（控制孤行） */
p {
  text-wrap: pretty;
}
```

### 效果对比
- `balance`: 标题两侧文字长度尽量均等
- `pretty`: 段落最后一行至少有2个词，避免孤字
- 浏览器支持: Chrome 114+, Safari 17.4+, Firefox 124+

---

## 6. color-mix() 动态颜色混合

### 用途
在CSS中动态混合颜色，不需要预定义大量色阶。

### 代码模板
```css
.btn-primary {
  background: var(--color-primary);
}
.btn-primary:hover {
  background: color-mix(in srgb, var(--color-primary) 85%, black);
}
.btn-primary:active {
  background: color-mix(in srgb, var(--color-primary) 70%, black);
}

/* 生成同色系变体 */
--color-primary-light: color-mix(in srgb, var(--color-primary) 20%, white);
--color-primary-dark: color-mix(in srgb, var(--color-primary) 80%, black);
--color-primary-glass: color-mix(in srgb, var(--color-primary) 8%, transparent);
```

---

## 7. @property 注册自定义属性

### 用途
让CSS自定义属性支持渐变动画和类型检查。

### 代码模板
```css
@property --angle {
  syntax: '<angle>';
  initial-value: 0deg;
  inherits: false;
}

@keyframes rotate-gradient {
  to { --angle: 360deg; }
}

.gradient-border {
  background: conic-gradient(from var(--angle), #0ea5e9, #8b5cf6, #0ea5e9);
  animation: rotate-gradient 3s linear infinite;
}
```

---

## 8. backdrop-filter 毛玻璃/磨砂效果

### 用途
高级感必备——模糊背景的元素叠加效果。

### 代码模板
```css
/* 毛玻璃导航栏 */
nav {
  background: rgb(255 255 255 / 0.7);
  backdrop-filter: blur(12px) saturate(180%);
  -webkit-backdrop-filter: blur(12px) saturate(180%);
  border-bottom: 1px solid rgb(255 255 255 / 0.2);
}

/* 暗色毛玻璃 */
.modal-backdrop {
  background: rgb(0 0 0 / 0.5);
  backdrop-filter: blur(8px);
}

/* Fluted Glass（竖条纹玻璃 - 2026新效果） */
.fluted-glass {
  background: linear-gradient(
    90deg,
    rgb(255 255 255 / 0.1) 0px,
    rgb(255 255 255 / 0.3) 1px,
    transparent 1px,
    transparent 4px
  );
  background-size: 4px 100%;
  backdrop-filter: blur(12px);
}
```

### 性能提示
- `backdrop-filter` 需要GPU合成，避免大面积使用
- 给元素加上 `will-change: backdrop-filter` 或 `transform: translateZ(0)` 提升性能
- 降级: `@supports (backdrop-filter: blur(1px))` 包裹

---

## 9. aspect-ratio 宽高比

### 用途
不需要padding hack就能控制元素宽高比。

### 代码模板
```css
.video-frame { aspect-ratio: 16/9; }
.avatar { aspect-ratio: 1/1; border-radius: 50%; }
.card-image { aspect-ratio: 4/3; object-fit: cover; }
.phone-mockup { aspect-ratio: 9/19.5; }
```

---

## 10. light-dark() 自动暗色模式

### 用途
一行代码实现暗色/亮色自动切换，不需要重复写dark:前缀。

### 代码模板
```css
:root {
  color-scheme: light dark;
  --color-bg: light-dark(#FFFFFF, #0A0A0A);
  --color-text: light-dark(#0A0A0A, #FAFAFA);
  --color-border: light-dark(#E4E4E7, #27272A);
}

@media (prefers-color-scheme: dark) {
  :root {
    /* 仅在需要额外暗色调整时使用 */
  }
}
```

---

## 11. prefers-reduced-motion 无障碍动画

### 用途
尊重用户系统设置，对开启"减少动态效果"的用户禁用非必要动画。

### 代码模板
```css
/* 默认动画 */
.fade-up {
  animation: fade-up 0.5s ease-out both;
}

/* 用户开启"减少动效"时: 禁用装饰性动画 */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }

  /* 保留必要的过渡动画（如菜单展开） */
  .menu {
    transition: opacity 0.15ms;
  }
}
```

---

## 12. CSS嵌套（原生）

### 用途
不需要Sass/Less，原生CSS支持嵌套，代码更简洁。

### 代码模板
```css
.card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--spacing-6);
  transition: box-shadow 0.2s, transform 0.2s;

  &:hover {
    box-shadow: var(--shadow-lg);
    transform: translateY(-2px);
  }

  & .card-title {
    font-size: var(--fs-h3);
    font-weight: 600;
    margin-bottom: var(--spacing-2);
  }

  & .card-content {
    color: var(--color-text-secondary);
  }
}
```

---

## 13. View Transitions（页面/元素级转场）

### 用途
原生页面切换动画（SPA 场景的 Crossfade/Slide），零 JS 库替代 react-transition-group 类方案。Chrome/Edge 111+ 同文档；跨文档（MPA）Chrome 126+。

### 代码模板
```css
/* 同文档 SPA 转场：整页 crossfade（默认行为，仅启用即可） */
@view-transition { navigation: auto; }

/* 自定义转场时长与缓动 */
::view-transition-old(root),
::view-transition-new(root) {
  animation-duration: 0.35s;
  animation-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
}

/* 元素级转场：给指定元素单独命名，别的元素 fade、它做平滑位移 */
.item-image { view-transition-name: hero-img; }
::view-transition-old(hero-img),
::view-transition-new(hero-img) {
  animation-duration: 0.4s;
}
```
```js
// SPA 路由切换时触发（JS 侧）
document.startViewTransition(() => { updateDOM(newRoute); });
```

### 设计纪律
- 转场时长 250-400ms（对齐动画时长规范）；必须尊重 `prefers-reduced-motion`（reduce 时禁用）
- 元素级 `view-transition-name` 全页唯一；重复 name 会静默失败

---

## 14. @starting-style + transition-behavior（CSS 入场/discrete 过渡）

### 用途
`@starting-style`：display:none→block 的入场动画（弹层/抽屉/Toast 无 JS）；`transition-behavior: allow-discrete`：让 `display` 这类离散属性参与过渡（先过渡再移除节点）。

### 代码模板
```css
/* 弹层入场：从 opacity 0 / 下移 12px 过渡进来 */
.drawer {
  display: none;
}
.drawer[data-open] {
  display: block;
  opacity: 1;
  translate: 0 0;
  transition: opacity .3s, translate .3s, display .3s allow-discrete;
  @starting-style {
    opacity: 0;
    translate: 0 12px;
  }
}

/* 出场：over-layer 的新写法（display 也参与退场） */
.drawer:not([data-open]) {
  display: block;   /* 配合 transition-behavior 完成退场后再隐藏 */
  opacity: 0;
  translate: 0 12px;
  visibility: hidden;
  transition: opacity .3s, translate .3s, display .3s allow-discrete;
}
```
（老式 `display:none` 直切无动画的写法在弹层场景废弃——凡是入场/退场动效需求的组件一律走本模式）

---

## 15. CSS Anchor Positioning（锚定定位）

### 用途
纯 CSS 把浮层（Tooltip/Popover 菜单/表单校验气泡）锚定到触发元素——替代 Popper.js 等定位库。Chrome 125+。

### 代码模板
```css
.anchor-button { anchor-name: --trigger; }

.tooltip {
  position: absolute;
  position-anchor: --trigger;       /* 锚到触发按钮 */
  position-area: top span-right;    /* 出现在其右上 */
  margin: 4px;
  /* 越界回退：右边缘放不下就翻到左侧 */
  position-try-fallbacks: flip-block, flip-inline;
}

/* 尖角连线（伪元素跟随锚定） */
.tooltip::before {
  position: absolute;
  position-anchor: --trigger;
  bottom: anchor(top);              /* 贴住锚点顶边 */
}
```
（与 Popover API 组合是 2026 浮层标准解：`popover` 管开关，anchor 管定位，两者都免 JS）

---

## 16. field-sizing / calc-size()（内在尺寸）

### 用途
表单控件随内容自适应高度（textarea 自动长高）；动画过渡到 `auto` 尺寸（展开/收起不再需要 JS 量高）。`field-sizing` Chrome 123+；`calc-size()` Chrome 129+。

### 代码模板
```css
/* textarea 随内容自动增高，不再需要 JS auto-resize */
textarea.autogrow {
  field-sizing: content;
  min-height: 3.2rem;    /* 仍保留上下限防失控 */
  max-height: 40vh;
}

/* 手风琴展开动画：过渡到 auto（旧方案必须 JS 量 scrollHeight） */
details::details-content {
  block-size: 0;
  transition: block-size .35s ease-out, content-visibility .35s allow-discrete;
}
details[open]::details-content { block-size: auto; }

/* calc-size：显式从关闭尺寸过渡到打开尺寸 */
.accordion-panel {
  block-size: 0;
  transition: block-size .35s;
}
.accordion-panel.open {
  block-size: calc-size(auto, size + 0px);  /* 现代写法 */
}
```

---

## 17. 可定制 select（customizable select）+ details 互斥

### 用途
原生 `<select>` 下拉终于可用纯 CSS 自定义样式（不再被迫做自定义下拉组件）；`<details name="...">` 实现原生手风琴互斥（不再需要 JS 排他逻辑）。Chrome 135+/128+。

### 代码模板
```css
/* 可定制 select：appearance base + 自定义 option 样式 */
select.custom {
  appearance: base-select;
}
select.custom::picker-icon { /* 自定义下拉箭头 */ }
select.custom::picker {       /* 下拉面板容器 */ }
select.custom::checkmark {    /* 选中勾 */ }
select.custom option {
  /* option 终于可以有 padding/背景 */
  padding: 8px 12px;
  border-radius: 6px;
}
select.custom option:hover { background: var(--color-primary-10); }
```
```html
<!-- details 互斥：同 name 的 details 自动排他 -->
<details name="faq"></details>
<details name="faq"></details>
<details name="faq"></details>
```

### 设计纪律
- 自定义 select 优先于自研 dropdown（可访问性原生自带：键盘/ARIA/移动端原生滚轮）
- `<details name>` 手风琴优先于 JS 互斥实现

---

## 18. text-box-trim / text-box（正文垂直修剪）

### 用途
去掉字体行盒上下的多余空白（half-leading），图标与文字、品牌字标与容器边框的垂直居中终于像素级对齐。Chrome 133+（`text-box` 简写）。

### 代码模板
```css
/* 按钮/标签里文字的精确垂直居中（不再用 magic number 的 line-height 硬凑） */
.btn-label {
  text-box: trim-both cap alphabetic;  /* 简写 */
}
/* 等价分开写 */
.btn-label {
  text-box-trim: trim-both;
  text-box-edges: cap alphabetic;
}

/* 字标与图形基线对齐 */
.wordmark { text-box: trim-both cap alphabetic; }
```
（日式/瑞士网格排版里图标-文字基线对齐的刚需，此前只能 line-height 微调硬凑）

---

## 19. Registered Custom Properties（可注册的自定义属性）

### 用途
`@property` 注册的自定义属性获得类型/继承语义/初始值——**可以参与 CSS 过渡**（此前裸 `--x` 变化无法动画）。配色切换/密度切换的丝滑过渡的基础设施。Chrome 85+。

### 代码模板
```css
@property --theme-hue {
  syntax: "<number>";
  inherits: true;
  initial-value: 210;
}

:root { transition: --theme-hue .6s; }

[data-mode="warm"]   { --theme-hue: 35; }
[data-mode="cool"]   { --theme-hue: 210; }

/* 派生：整页配色随一个注册属性平滑过渡 */
:root {
  --color-primary: oklch(0.62 0.14 var(--theme-hue));
  --color-surface:  oklch(0.98 0.01 var(--theme-hue));
}
```
（density 模式切换 compact/comfortable/spacious 也可用注册属性过渡——modern-web-guidance 的 design-token-reactivity 指南同思路）

> 本文件 19 项覆盖设计高频场景；262 特性全库（含 built-in AI API、Speculation rules、INP 诊断等）按需走 `npx modern-web-guidance@latest search "<关键词>"` 在线检索（见 design 子技能 Part 2）。

> AI生成
