# super-frontend-design「图文处理与海报化」方案书

> 日期：2026-11-11 · 目标版本 v2.18.0 · **待评审**
> 调研基础：4 路外部检索（编辑图文叠加 / 海报美学 / 图片处理专项 clip-path·mask·blend / 字体混排趋势）+ sfd 既有覆盖盘点（media-craft / typography / styles-catalog / saturated-lanes）

---

## 一、问题陈述与实测缺口

用户诉求：skill 需要掌握**顶级网页设计里图片与文字的处理方法**——图片处理达到美观、文字排版风格化、必要时做海报效果。实测盘点 sfd 既有覆盖后的缺口：

| 话题 | 已有（附文件） | 真缺 |
|---|---|---|
| 基础图片处理 | media-craft.md §2 处理库（duotone/grain/渐变遮罩/混合模式/圆角 mask/截图精致化） | **手法与交互/滚动的组合**（clip-path 揭示、mask 渐变羽化、灰彩 hover、scroll-driven 揭示——2026 主流手法全缺） |
| 文字压图 | media-craft §1 overlay 层 + ux-guidelines 对比度 | **大字压图的风格化处理**（oversized display 压全出血图/混合模式文字/文字描边/局部实底 text plate——编辑风标配手法无体系） |
| 海报化构图 | saturated-lanes 提到编辑排版风（元赛道 #4）；macrostructures 有结构路由 | **海报式图文构图手法**（瑞士网格图文、大标题压图、图编织文字、字-only 海报段——"如何把一页做成海报"无指引） |
| 字体混排 | typography.md 硬规则 + font-pairings 数据 | **display 与正文的"张力配对"**（2026 趋势：mannered display serif × quiet sans——配对的性格策略无指引） |

外部佐证：编辑风图文叠加是 2026 主流（Smashing Magazine 可访问性系列 + [rwt.io 混合模式文字填充技法](https://rwt.io/typography-tips/display-typography-text-and-image-overlays-and-fills)）；[clip-path/mask 揭示](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_masking)替换基础淡入滑入；反 slop 元讽刺（反 AI 手法本身正在饱和——saturated-lanes 元赛道 #4 的直接印证）。

## 二、与既有文件的分工（避免重复）

- **media-craft.md** 管：媒体元素的性能/无障碍/视频/AI 配图/图标——**本文件管图片与文字的"组合美学手法"**；media-craft §2 已有的处理条目（duotone/grain/遮罩）本文件**互引不重复**
- **typography.md** 管：字号阶/行高/字距硬规则——本文件的文字手法遵循其规则
- **styles-catalog.md** 管：整页风格——本文件的图文手法可跨风格组合
- **saturated-lanes.md**：编辑排版风 = 元赛道 #4——本文件每个手法标注"防套用"前提

## 三、方案（v2.18.0，两件）

### 1. 新建 references/image-text-craft.md —— 图文处理与海报化手法库

五大类，每类 = 手法 → CSS 实现要点 → 何时用 → 反模式 → 门禁联动：

**§1 图片处理手法（交互与滚动维度，接 media-craft §2）**
- clip-path 方向性揭示（inset/polygon 过渡替换淡入滑入）
- mask-image 渐变羽化（边缘淡出/滚动揭示）
- 灰彩 hover（filter grayscale→0，编辑风图片网格标准交互）
- scroll-driven 揭示（animation-timeline: view()/scroll()，2026 原生能力）
- 图片回声/重复构图（同图多框错位）

**§2 文字压图手法**
- scrim 渐变层（方向/浓度与文字对比度计算——render_probe 联动）
- 局部实底 text plate（文字背板色块——对比度最稳解）
- 混合模式文字（multiply/luminosity/difference 与图融合）
- 文字描边/镂空（-webkit-text-stroke，装饰档）
- 图片填充文字（background-clip: text——大字号限定 + 可访问性替代文本）

**§3 编辑风图文构图**
- 大字压全出血图（oversized display × full-bleed）
- 图编织文字（image weaving：图文交错纵栏）
- 错位叠加（offset stacking：图文错位叠压打破平行）
- 文字环绕图（shape-outside）
- 双图对置（对角镜像呼应）

**§4 海报化段（整段做成海报）**
- 瑞士网格海报段（严格网格 + 大字压图 + 不对称）
- 文字-only 海报段（纯排版海报——零图依赖）
- 拼贴段（photo cutting collage：撕边/叠压/胶带元素——克制档）
- 夸张对比段（极大 vs 极小字号对撞）

**§5 与门禁的联动**
- 所有压图文字过对比度门禁（render_probe：scrim 深度计算）
- 海报化段过 saturated-lanes 元赛道 #4（编辑排版风已饱和——手法需 Brief 推导）
- 图片处理过 placeholder-cdn / 图片处理一致性检查（media-craft §2 配图风格一致性联动）

### 2. 灵感站地图补「图文处理手法」专项行（inspiration-sources.md §4）

新增一行：挑图文处理手法 → 编排类灵感站（已有）+ 本文件手法库交叉引用——用户找"好看的图文处理"时按手法类型定向看。

## 四、验证与不做的事

- 验证：audit 对账（新文件登记）+ 8 套件 + mutation + evals +3（v218-001 编辑风图文 / v218-002 海报化段 / v218-003 压图对比度）+ 双位同步；版本 2.17.0 → **2.18.0**；双日志 + README
- **不做的事**：
  - 不新增机检脚本（图文手法是人工核质量环节——对比度等已有门禁覆盖）
  - 不重复 media-craft 已有条目（互引）
  - 不做 3D 专题（用户已否定专题方向；3D 手法待真实需求进 design-theory 推导）
- 工作量：单文件 ~250-300 行 + 接线，半天内

## 五、需要你拍板

1. 方案整体批准 / 调整（手法清单有无要增删的）？
2. 文件名与定位确认：`image-text-craft.md`（图文处理与海报化手法库）还是并入 media-craft.md 作章节？（评估：独立文件——图文组合是独立维度，与媒体性能手册不混）
