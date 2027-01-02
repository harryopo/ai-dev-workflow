# CHANGELOG — super-frontend-design 开发迭代记录

> 开发态档案（发布包不含）。格式：动机 → 改动 → 验证。新版在前。

## v2.32.0（2027-01-02）门禁编排收口——十道门禁全量接线 + 收工闸不再吞失败 + 自检补洞

**动机**：2027-01-02 规范审查发现"自证体系失真"三连：① rules/gates.json 登记十道门禁，gates_all.py 却另抄一份九条 GATES 列表——没有 structure_lint，render_probe/visual_diff 的 optional 标志也和清单对不上；audit 只查清单不查编排器，44 项全绿但有一道门禁永远不会被编排执行。② finish_gate.py 只解析 [RUN] 行，[OPT] 行的 exit 码直接丢掉、也不看 gates_all 退出码——合成输出实测 [RUN] 全 0 + [OPT] render_probe exit=1 仍判 PASS；默认跑法只跑 6 道就打印"机检全绿"。③ audit 只查子技能 frontmatter 的 version 字段，9 处正文 v2.29/v2.31 标注漏网（CLAUDE.md §10 硬性）；另外 README/交接文档口径过期，发布 README 的 clone 命令指向已不存在的分支（远端只有 main）。

**改动**：
- gates_all.py 重写为清单驱动：直接遍历 rules/gates.json（集合、顺序、optional 标志都以它为准），RUNNERS 按 id 逐道接线（清单有而 RUNNERS 没有 → fail closed）；单闸五态输出 [PASS]/[FAIL]/[UNAVAIL]/[SKIP]/[N/A]——exit 2 只在 optional 闸算 SKIP，必跑闸记 UNAVAIL（不算通过）；audit-integrity 成为第 1 道每次必跑（--self-audit 保留为兼容别名）；--deep 只给 layout-scan 加 --render；visual-diff 无参考图记 N/A；摘要行打印逐态计数。
- finish_gate.py 改解析五态状态行：FAIL 与 UNAVAIL 都进阻塞清单；gates_all 退出码非 0 而解析不到失败项时 fail closed；exit 0 只给零 FAIL 零 UNAVAIL 的轮次，SKIP/N/A 在输出与账本里点名；UNAVAIL 时打印依赖安装命令；--reference 透传。
- audit_integrity.py：新增 check_gates_wiring（gates_all.RUNNERS 键集合 ↔ gates.json id 集合双向相等）；check_version_fields 增加"指令正文禁写 vX.Y 标注"（SKILL.md + subskills/*/SKILL.md）并清掉 9 处子技能正文标注；check_gate_inventory 豁免编排器/收工层两个非门禁脚本（NON_GATE_SCRIPTS）。
- 测试：test_finish_gate 重写（新增 UNAVAIL 阻塞、exit 码 fail-closed、optional SKIP/N/A 点名、正文行误读 4 类回归用例）；新增 test_gates_all.py（RUNNERS ↔ 清单对账、classify 语义、resolve_html、optional 契约）；test_audit_gate_red 增 2 个 mutation（gates-all-drops-a-gate、subskill-version-annotation）并删掉过期的 "18 cases" 计数；CI 名单补 test_gates_all、test_layout_scan_rules（8 → 10 套）。
- 文档：SKILL.md 修 3 处硬伤（表格行内字面量 \n| 把 references/ux-guidelines.md 索引行并进上一行；§3.5 调研铁律编号 13→15→14 倒置；术语表"视审十问"与 visual-loop"视审十三问"冲突）；门禁命令段与收工闸段改写为新编排语义并补前置依赖安装命令（pip install playwright && playwright install chromium；pip install pillow numpy）；原"无浏览器降级为 render_probe 数值探针"措辞自相矛盾（render_probe 本身就要 Playwright），改为如实播报渲染层未验证 + 安装命令。
- rules/gates.json：comment 写明 gates_all 直接读本文件、optional 与 N/A 语义；各闸 when 措辞对齐。
- README：版本 2.32.0、SKILL 行数、tests 数、evals 数、CI 套数、checks_passed 46 全部对账；新增"前置依赖"表；修正 metadata.version → frontmatter version:；删掉 --self-audit 示例。

**验证**：audit findings=0 checks_passed=46；run_evals 92 条 PASS；13 套契约测试全 PASS（含新增 test_gates_all；test_visual_diff 与 test_render_probe 在带 Pillow/numpy/playwright 的 Miniconda Python 3.13 下实测通过）；mutation 45 例全检出（含新增 gates-all-drops-a-gate 与 subskill-version-annotation 两例）；gates_all 实测逐道跑完 10 道（旧 dogfood 产物 7 PASS / 2 FAIL / 1 N/A，如实输出；新自我介绍页 9 PASS / 0 FAIL / 1 N/A）。

## v2.31.1（2026-12-21）调研问卷补「先设计后文案」选项（技能进化补丁回灌）

**动机**：后台 Skill Review 审出 dogfood 8 项发现的唯一遗漏——实战中用户选择"暂不写文案、先设计好"，AI 临场发明的结构化占位方案已被真实项目验证（近红外灯页）但未落入调研问卷。经用户确认接受补丁并回灌开发位（防镜像覆盖）。

**改动**：subskills/research/SKILL.md 问题 2 选项插入「先设计后文案（文案未定，先出设计）」——描述自带执行指引（结构化占位 [位：说明] / 参数位用事实表真值 / 可回填成稿结构非留白 / 回填一行即成稿 / 交付时逐项声明）。

**验证**：开发位与部署位该行两侧一致；audit 44 全过；发布仓 clean-release 形态同步提交。
## v2.31.0（2026-12-21）dogfood 实战验收——门禁静态层三盲点修复 + 素材契约强化

**动机**：交接文档 §9.1 最大遗留（真实项目 dogfood）以「近红外灯滚动宣传页」落地：完整 research(3 轮) → design-context → design → 视觉闭环(5 轮) → 完工闸(exit 0)。真实复杂度下发现 skill 8 项改进点，本版消化其中代码与文档面。

**改动**（全部源自 dogfood 实录，台账见 workbench dogfood 区 README）：
- layout_scan 静态层三盲点：L3 识别 clamp() 字号（取上限）+ display 级（≥48px）行高豁免 + 触控按钮（min-height≥44px）垂直居中豁免；L4 仅判 px 绝对值（em/rem 相对单位交渲染层）——三类正当排版被误拦的根修
- state_check：声明 tokenize 前剥全角/半角括号注解（"static（说明）"不再切成伪状态 token）
- 契约载体"纯值"格式强化：design Step 1.6/1.7 写明逐字段独立注释、值内不带说明（连写只解析 1/6 与伪 token 均为实测）
- 视觉知识沉淀：visual-loop §6 新增两条缺陷速查（遮罩/内容透明度解耦——fade 中段背板穿透；素材承诺核对——自述≠实况）；media-craft §2 前置"素材承诺核对"指引
- 测试：新增 tests/test_layout_scan_rules.py（6 用例：三豁免 + 两对照拦截）；evals +1（n231-001 素材契约全链）→ 92 条

**验证**：audit 44 全过；run_evals 92 三层全绿；9 套契约测试 + mutation 红队全绿；dogfood 产物完工闸 exit 0（机检全绿 + 视觉闭环 5 轮截图存档 r1-r5）。
## v2.30.0（2026-12-21）工程化断点修复——评测集回归 + 契约样本 + 编排自检 + CI

**动机**：交接文档 §9.5 登记的五个工程化断点：89 条 evals 是"只被读 version"的死数据（无 runner）、audit_integrity 不在 gates_all 编排（工具链失真时门禁结果不可信）、pass-data.yaml 契约字段链仓库内零实例（文档说一套没有防烂参照）、无 CI（全仓无 .github）、visual_diff 在编排器里硬跳过。用户拍板 v2.30 主题 = 工程化断点修复（dogfood 留待后续，近红外灯素材已登记）。

**改动**：
- **① evals 回归**：新增 `scripts/run_evals.py`——evals.json 三层对账（结构：id 唯一/六字段齐；路由：subcommand 动态解析 SKILL.md §2 路由表对账，路由改名这里会红；引用：用例文本提到的 references、scripts、rules 三类目录下的文件必须真实存在）+ 类别/子命令分布统计；audit 新增 `check_evals_runner`（import 同一实现内跑，不依赖有人记得单独跑 runner）
- **② 编排自检**：`gates_all.py --self-audit`——跑产物门禁前先跑 audit_integrity 自证工具链（PRE 段，FAIL 则拒绝开门并声明"门禁结果不可信"）；不计入十道门禁口径（开工前置检查 ≠ 产物检查）
- **③ 契约样本**：新增 `templates/pass-data.example.yaml`——pass-to-next 全字段实例样本（近红外理疗灯示例场景）；audit 新增 `check_pass_data_sample`（模板↔样本一级键双向对账：字段链断环/样本漂移都会被抓）
- **④ CI**：新增 `.github/workflows/ci.yml`（开发位持有，随镜像同步发布仓）——push/PR 自动跑 audit + run_evals + 8 套纯 Python 契约测试 + mutation 红队；需 Playwright/node/Pillow 的不进 CI
- **⑤ visual_diff 参数化**：`gates_all.py --reference <图>` 真跑（目录→index.html 解析与 render 类门禁同规则）；无参考图保持提示不比对，不再硬跳过成谜团
- 测试：新增 `tests/test_run_evals.py`（6 用例：干净仓库过/缺字段/重复 id/路由外 subcommand/引用烂/evals 缺失=2）；mutation 红队新增 3 样本（样本字段改坏/runner 删除/路由腐烂必被 audit 检出）
- evals 新增 n230-001/002（self-audit 行为契约、run_evals 使用场景）→ 91 条；正文版本标注清理（finish gate 条目的 v2.29 字样）；§7.2 挂样本参照

**验证**：audit **44 checks** 全过（42+2 新 check）；run_evals 91 条三层全绿；test_run_evals 6/6；mutation 红队全检出（含 3 新样本）；gates_all --self-audit 烟测（audit PASS → 开门正常）；--reference 烟测路径走通。孤儿检查当场抓住未挂索引的 run_evals.py（机制自身验证）。

## v2.29.0（2026-12-13）信付认内容 + 完工闸 + 生意分诊（开源四源吸收）

**动机**：用户部署后要求"搜最新开源项目再借鉴"。全领域调研四大发现：Leonxlnx/taste-skill（128.8k★ MIT，82 万安装）、VoltAgent/awesome-design-md（139.9k★ MIT，134 品牌 DESIGN.md）、google-labs-code/stitch-skills（18k★ Google 官方，v2.28 已吸收大半）、Ponytail（210k★，53 行复用阶梯，1686 会话实测证据）。对账后用户拍板：A1+A2 深接入、B 组六项全做、C 轻通道、remotion 不引。

**改动**（A 深接入 / B 轻接入 / C 通道）：
- **A1 完工闸**：新增 `scripts/finish_gate.py`——聚合 gates_all 逐轮判定 + 3 轮上限 + 账本留痕（exit 0 收工 / 1 续修 / 2 无效 / 3 上限呈报）；SKILL.md §8 收工纪律 + Claude Code hooks.Stop 接入指引（无钩子运行时按退出码纪律）；tests/test_finish_gate.py 7 项契约测试
- **A2 机检扩充**：layout_scan L11 段高漂移（整屏式布局各屏高度极差>1.25 告警）+ L12 空视觉（图挂 FAIL/视觉容器空置 WARN）+ `--viewports` 多档视口；anti-ai-slop 新增规则 15"禁止编造可验证事实"（独立内容真实性 P0 节+invented-facts 硬规则：555 假号段/123 Main St/XX 区占位；[待客户确认] 为合规占位不误伤）
- **B1 真图三件套** → media-craft §2.6：按生意取图/替身显式标注（绝不冒充客户场地）/页脚一行可展开信用行
- **B2 重效果预算** → animate Step 0.4：WebGL 上下文硬上限 4、shader/滚动场景只给 software/gaming/tech、手机+reduced-motion 静态降级必配、每页 1-2 个 moment；creative 产物入页同受约束（独立艺术品除外）
- **B3 生意六类分诊** → research：software/gaming/tech/product/service/place 由 AI 从问题 1-3 派生（标 [推导]，置信度低走第 3 轮追问）——不新增问数；pass-data 增 business-kind 字段
- **B4 DESIGN.md 补章** → design-system-template 9→11 节（§10 响应式行为/§11 Agent Prompt Guide，§5 补栅格与留白哲学）；design-context §5 模板同步；四预设（tdesign/ant-design/material-3/shadcn-style）各补 §10 品牌真实断点（antd xxl≥1600/M3 compact-medium-expanded 600/840dp/Tailwind 640-1536；tdesign 无官方断点来源，写明通用默认档不冒充）
- **B5 复用阶梯 + 捷径注释** → design（改现有项目：只改被要求的→复用项目已有→用生态现成→才写新代码）+ refine 注意事项；故意捷径必须留 `/* shortcut: 原因+何时回头 */` 注释并列进交付播报
- **B6 极端文案压力测试** → design Step 1.6.5：主标题×2 长度/CTA 双行/列表最长值过压，过不了回 Step 1.5 换结构不硬写
- **C1 品牌 DESIGN.md 轻通道** → inspiration-sources §6.1：134 品牌按需取（raw.githubusercontent 路径已核实：design-md/<品牌>/DESIGN.md），本地 26 品牌 HTML 优先，只取成分不取品牌、记录来源、无网降级

**不引存档**：stitch-skills MCP 整包（外部 API 依赖）/remotion 走查视频（用户决定）/Worktrunk（并行分支管理与设计无关）/taste-skill"脚本发牌决定布局配色"哲学（与方向卡用户选定制冲突，只吸收其纪律层）。

**验证**：test_finish_gate 7/7 PASS；test_slop_scan 9 检查 PASS（新规则红利命中）；L11/L12 探针真实浏览器验证（坏图/空容器/漂移 1.58 三例全中）；evals 86→89（n290-001/002/003）；修一个自己制造的 slop-table JSON 转义事故（工具参数单反斜杠）+ evals 裸引号事故（重写三分区收口）；audit_integrity 全量见发布记录。

## v2.28.0（2026-11-25）适配领域调研吸收（web-design-engineer）

**动机**：用户部署全局后要求再调研多端适配的开源方法论/方案/skill。

**调研结论**：专项"多端适配" skill 在全网几乎空白——最接近的是 gitee 字节系 web-design-engineer（MIT，web 设计全流程 skill，含视口适配检查）；其余为官方体系（web.dev Learn Design / MDN / Apple HIG——ux-guidelines 已整合）与设计系统（Meta Astryx——非适配能力，只记录）。

**改动**（对账后三项吸收、一项不引）：
- multi-device-adaptation §6「交付前目标设备检查」：按产出类型定必验视口（响应式网页 390/768/1280 三档、移动原型真机+设备框、固定画布双态缩放）+ 设备框样机实践指引
- design Step 6 挂「目标设备渲染验证」清单行（M1-M7 联动）
- research 铁律 7.5「点名即核验」：用户点名产品/SDK/版本先 WebSearch 核实再设计（源自其 Step 0 Verify Facts）
- 不引 Tweaks 变体面板（交互调试工具非适配能力，且与方向卡机制冲突）
- 工程适配：audit version-field 兼容 metadata.version 形态（TeleAgent frontmatter 不允许顶层 version 的发布形态）

## v2.27.0（2026-11-25）多端适配层（用户指出核心缺口）

**动机**：用户指出"PC 端和移动端不是简单自适应窗口，而是多端适配——UI 偏移、位置不对、布局移动端不合理、不符移动端操作习惯"。查证证实：组件级桌面→移动转换表 0 命中；layout_scan 渲染层仅 1280×800 单视口（移动端 UI 偏移在实测层测不到）；移动特有 bug（地址栏 100vh/键盘遮挡/fixed 失灵）只有散点无系统。

**改动**：
- 新建 multi-device-adaptation.md（多端适配手册）：组件级转换模式表（12 类组件桌面→移动映射）+ 触控习惯差异清单 + 移动特有 bug 陷阱库 + 双视口审查判据
- layout_scan 渲染层双视口（1280×800 + 390×844）逐视口独立判定（L1/L4/L5/L7/L8 每视口各查）——排除条件 per-viewport
- design Part 11 指针改挂新手册；review-dimensions §4 扩实操判据；visual-loop §2 移动截图判据接 Q9
- evals +n260-003（双视口实测）+n260-004（组件级转换）

**验证**：audit 42 × 3 部署位 PASS；layout_scan 双视口实测（近红外灯归档页移动视口检出偏移级问题）；发布包重新导出排除 dev-docs/

## v2.26.0（2026-11-25）竞品超越吸收（缪斯）

**动机**：用户指令"吸收它好的地方，超越完胜"。

**改动**：① 新增第 10 道门禁 layout_scan（L1-L10 版面硬伤：字叠/裁切/行高/字号/出界/负距/nowrap/窄栏——render_probe 管不到的"文字事故"层）② gates_all 十闸统一入口（单进程合并）③ 中文排版八规 → typography.md ④ 配色结构五查 P3-P7 → craft-polish §5.5 ⑤ 报告页四档 → design-context。不引三项（run_ledger 与 pass-data 重复 / 65 卡卡规形态不兼容 / emoji 视觉语言非能力）。

**验证**：audit 42 × 3；mutation 红队全检出；layout_scan 开箱实测抓到归档页 2 告警（窄栏 L10 + 行高 L3）；evals 84。

## v2.25.0（2026-11-23）modern-web-guidance 双层接入

**动机**：用户三仓库调研拍板"全做"（A 轻接入 + B 深接入）。

**改动**：css-modern-features 12→19 项（View Transitions/@starting-style/anchor/field-sizing/可定制 select/details 互斥/text-box/注册属性）；design Part 2 加官方指南通道（npx search/retrieve/legacy-scan + 诚实降级）；Step 5 约束 9 现代特性优先；review 2.15 现代特性采纳审查。better-design（能力全覆盖）与 open-design（产品级形态不兼容）只记录。

**验证**：audit 42 × 3；evals 82；中途 5 个 FAIL 全是文本陷阱（斜杠词被当路径误判 + blockquote 嵌 fence）修后全绿。

## v2.24.0（2026-11-19）对话式智能路由

**动机**：用户"一步一步的对话中也能充分调取、智能路由"——输入端从未设计。

**改动**：主 SKILL §2 微意图路由表（10 类口语碎片→子技能增量调用）+ 三纪律（不回炉/只加载目标子技能/改后即验）；research 会话级续接（pass-data 复用，与 Brief 冲突按方向修正处理）；refine/animate/learn/design 四子技能加增量模式入口。加载预算制度不变（游击与流水线两形态并存）。

**验证**：audit 42 × 3；evals 77+3。

## v2.23.x（2026-11-18）视觉验证闭环 + 三轮实测修复

**v2.23.0**：新建 visual-loop.md（渲染→截图→读图十问→返工→复截图循环 + 六条防偷懒纪律）；design Step 6.5 不可跳过；review 视觉维度基于截图、签名检查对首屏截图执行；critique 截图优先；播报协议 +3 时点；铁律 14。
**v2.23.1**：近红外灯任务复盘回写——视觉呈现分级关卡（3D/视频类先出方案对比表交用户选，禁静默降级）+ research 铁律 8 能力边界前置验证 + 首帧检查点 + 视审十问→十二问（时序连贯/交互符合声明）+ 素材纪律（禁估计值）。
**v2.23.2**：素材融合规则（media-craft §2.5 去底与底色适配三选一 + 发光产品唯一光源专项 + 分栏禁令 + 视审 Q13）。
**v2.23.3**：全量探索补完 40%（细读 6 子技能 + 实测 5 脚本）：修 state_check 跨文件判定 bug（与双载体规范冲突必误报，两遍式合并 + 正反双验证）；修 audit part-claim 非数字子节盲区 + 红队样本锚过期；修 theme 3 处虚假资产声明。

## v2.22.0（2026-11-18）四文件深度分流瘦身

**动机**：用户"瘦身不要降低质量，做好分流与索引"。原则：决策智能留主文件、数据与判据进参考库、每个分流点带"何时读/能读到什么"。

**改动**：review 1534→493（2.1-2.15 维度详情→review-dimensions.md）；research 895→499（→research-protocols.md 八节）；theme 791→320（→theme-presets.md）；design 787→630（契约判据回 contract 库）。度量修正：LF 精确计数取代 Measure-Object（此前偏低 20%）。

## v2.20-2.21（2026-11-18）调研重构 + 相位化 + 播报

**v2.20**：5 轮 15+5 问 → 3 轮（事实六问 + AI 推导审美 + 全场景方向卡）；项目级复用单问题确认；design 1934→787 指针化；死引用修复（--design-system→search.py）；加载预算制度；双问卷合并。
**v2.21**：Phase A/B/C 相位化（两段访谈夹知识调研）；双通道搜索（视觉参考 + 实现方法论解锁 GitHub/文档/博客）；灵感浏览并发（播报先行工具后跑 + 诚实条款）；rework 发现与机检同权；运行播报协议（五要素 + 10 时点）。

## v2.19.0（2026-11-15）learn 子技能（三档：复刻/改造/借鉴 + 版权红线）

## 更早期（v2.0-v2.18）

六阶段架构确立（research→design-context→creative→theme→design→review）；三大契约（签名/构图/状态）+ 对应检查脚本；九门禁与 gates.json 治理；saturated-lanes 饱和赛道 + 二阶反射；方向发散与选用机制；契约测试与 mutation 红队；灵感站地图（inspiration-sources）；品牌人格 8→14 型；161 色板/57 字体对/21 Macrostructures 数据集。

> AI生成
