# Typography 硬规则

> 基于 Open Design `craft/typography.md`（MIT 许可）精炼
> 这些规则覆盖 DESIGN.md 的排版 section，是 design 和 review 阶段的硬约束

---

## 1. 字号阶（乘法比例 1.2 或 1.25）

| 角色 | 字号范围 | 用途 |
|------|:---:|------|
| Display | 48–72 px | 品牌展示、超级标题 |
| H1 | 32–48 px | 页面标题 |
| H2 | 24–32 px | Section 标题 |
| H3 | 20–24 px | 子标题 |
| Body | 15–18 px | 正文 |
| Small | 13–14 px | UI 标签、辅助文字 |
| Caption | 11–12 px | 脚注、时间戳 |

每页面可见字号 ≤ 6–8 种。档位数由 `scripts/slop_scan.py` 的 `font-size-step-count` 自动判定（px 与 rem 归一计数，em/var() 跳过不猜），标题层级是否倒挂由 `scripts/render_probe.py` 量计算后的实际字号（见 §7 T9/T10）。

---

## 2. 行高 (Line Height)

| 文字大小 | 行高 | 说明 |
|----------|:---:|------|
| Display / H1 (≥32 px) | `1.0 – 1.2` | 紧凑 |
| Body (15–18 px) | `1.5 – 1.6` | 标准可读 |
| Small (≤14 px) | `1.5` | 最小 |

---

## 3. 字间距 (Letter Spacing) — AI 最大盲区

| 上下文 | 字间距 | 强制性 |
|--------|:---:|:---:|
| Body text (14–18 px) | `0` (默认) | 必须 |
| Small text (11–13 px) | `0.01em – 0.02em` (正值) | 必须 |
| UI 标签和按钮文字 | `0.02em` | 必须 |
| **ALL CAPS** | **`0.06em – 0.1em`** | **绝对必须** |
| Headings 32 px+ | `-0.01em – -0.02em` | 必须 |
| Display 48 px+ | `-0.02em – -0.03em` | 必须 |

**为什么 ALL CAPS 需要 0.06em tracking：**
不带此规则的 ALL CAPS 文字看起来拥挤且业余。这是 AI 生成设计中最可靠的"AI 指纹"之一。
0.06em 下限来自印刷和网页排版实践的收敛值（参考 Bringhurst《The Elements of Typographic Style》§3.2.7）。

---

## 4. 字体配对

- 默认 **2 个 typeface**（display + body，或一个可变字体多 weight）；第 3 个只允许承担一个功能性 register（如 mono），且不超过 2 处 slot
- 始终声明系统回退链
- **禁止** `font-family: system-ui` 单独用于标题 — 这是教科书级 AI 默认

```css
/* ✅ 正确 */
h1 { font-family: var(--font-display); }
body { font-family: var(--font-body); }

/* ❌ 错误 — AI 默认 */
h1 { font-family: Inter, system-ui, sans-serif; }
```

---

## 5. 正文最大宽度

```
max-width: 65ch
```

65 字符/行是 web 正文的可读性安全宽度（约 50–75 字符范围）。

---

## 6. 三 Weight 系统

大多数精心设计的 UI 恰好使用 3 个 weight：

| Weight | 数值 | 用途 |
|--------|:---:|------|
| **Read** | 400 / 450 | body copy |
| **Emphasize** | 500 / 550 | UI text, labels, navigation |
| **Announce** | 600 | headlines, buttons |

Weight 700+ 极少需要。如果你的设计用了 Bold on Bold，说明其他地方缺少 weight 纪律。

---

## 7. review 阶段 Typography 检查清单

| # | 检查项 | 检测方式 | 严重度 |
|:---:|------|---------|:---:|
| T1 | ALL CAPS 缺少 letter-spacing ≥ 0.06em | Grep `text-transform:\s*upper` 并检查 letter-spacing | 🔴 High |
| T2 | Display text ≥32px 缺少负 tracking | 检查 ≥32px 的文本元素是否有 letter-spacing 负值 | 🟡 Medium |
| T3 | Body text 行高 < 1.5 | 检查 15–18px 文本的 line-height | 🟡 Medium |
| T4 | Body copy 行宽超 75 字符 | 计算 `max-width` 字符数 | 🟡 Medium |
| T5 | >3 个 typeface 在同一页面（第 3 个仅限功能性 register，且 ≤2 处 slot） | `python scripts/slop_scan.py <页面> --only too-many-font-families,outlier-face-overuse` | 🟡 Medium |
| T6 | `font-family: system-ui` 在标题元素 | Grep `h[1-6].*font-family.*system-ui` | 🔴 High |
| T7 | Weight 超过 3 个 | 统计 `font-weight` 值种类 | 🟢 Low |
| T8 | `text-align: justify` 在 body copy | Grep `text-align:\s*justify` | 🔴 High |
| T9 | 字号档位超过 8 种，或圆角档位超过 4 种 | `python scripts/slop_scan.py <页面> --only font-size-step-count,radius-value-count` | 🟡 Medium |
| T10 | 标题字号层级倒挂（h2 比 h1 大）；H1 与正文字号比 < 1.5:1 | `python scripts/render_probe.py <页面>`，finding 为 `font-scale-inverted` / `heading-body-ratio-low` | 🟡 Medium |

---

## 中文排版八规（实测阈值）

> 西文经验搬到中文十有八九翻车：字宽不同、标点全角、行高需求更高、字体动辄十几兆。

### 1. 字体栈：西文在前，中文在后

```css
font-family:-apple-system,"Segoe UI","Inter","PingFang SC","HarmonyOS Sans SC",
"Hiragino Sans GB","Microsoft YaHei",sans-serif;
```
- 中文回退序放后——中文字体排第一会让数字/英文用它自带的西文字形（字宽偏大、数字不等宽，表格立刻塌）
- 中文名一律加引号（`"PingFang SC"`）；`sans-serif` 收尾；开源中文字体（思源/霞鹜）必须子集化（整包 8-15MB 是首屏杀手）

### 2. 字号与行高（中文特调）

| 档位 | 字号 | 行高 |
|------|------|------|
| 正文 | 15-17px | **1.65-1.8**（中文没有 x-height 与词间空白，低于 1.55 成一片黑） |
| 辅助/图注 | 13-14px | 1.6-1.7 |
| 小标题 | 16-20px | 1.4-1.55 |
| 大标题 | 28-46px | 1.15-1.3 |

正文别小于 13px；14px 是移动端舒适下限、16px 是"给所有人看"的下限；字号档 ≤6 档。

### 3. 行宽

中文行宽 22-42 字/行（约 33-62ch）——超过 42 字必须分栏或收 max-width。

### 4. 标点与数字

- 数字用等宽（`font-variant-numeric: tabular-nums`）——中文字体的数字不进表格
- 全角标点不悬挂（`hanging-punctuation` 支持可用则开）
- 中英混排加 `text-autospace`（支持时）或手留窄空隙

### 5-8. 速记

避头尾标点（行首不能是。，；行尾不能是"「）、省略号用 …、引号用弯引号""、中文粗体慎用（中文没有真 Bold 轴，浏览器假加粗发糊——靠字号拉层级优先于靠字重）。