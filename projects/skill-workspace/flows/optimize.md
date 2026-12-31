# 优化与行为棘轮：用实测胜负决定保留，而不是静态分数

核心结论：**静态结构分或 LLM 读评分不能可靠预测 skill 的真实任务提升。** 实证研究显示两者相关系数接近零（ACES：结构分 vs 实测 Skill Lift ρ≈-0.018，95% CI 跨零；SkillsBench：自生成 skill 有时反而低于不带 skill 的裸模型基线；darwin-skill 上游也已转向行为棘轮）。

因此本工作台把“评分”和“保留决策”彻底分开：9 维评分只用于诊断找短板（见 `rubric/darwin-rubric.md`），**保留还是回滚由行为棘轮决定**（规则权威文档见 `rubric/ratchet-mechanism.md`）。

## 一、行为棘轮闭环

### 第 1 步：建立基线与分层样本

- 保存当前最佳版本的基线产出（同一批任务在改动前跑出，或固定版本快照）。
- 把评测任务分成**开发集**（可反复看结果调 skill）与**留出集**（平时不看，只在大版本验收时用，防止对测试题过拟合）。
- 样本要覆盖真实失败模式：跨仓库/跨主题混合、包含易触发边界与难例。样本量太小时，注意 JetBrains 研究指出的现象——在单仓库小样本下，GEPA（+4.9pp）等优化带来的差值可能无法与运行间方差区分。

### 第 2 步：每次只做一个可描述的改动

常见高杠杆改动方向（有实证支持的优先）：

- 从真实失败案例中提炼**具体失败机制编码**（“遇到 X 错误信号时，先做 Y 检查再改代码”）；
- 写出**可执行的具体步骤与命令**而不是抽象口号（SkillLens 三个有效维度：Failure Mechanism Encoding、Actionable Specificity、High-Risk Action Blacklist）；
- 给高风险操作列出明确黑名单与前置检查；
- 删掉挤压简单路径的冗长通用建议与强制重型流水线（SkillsBench 显示 `comprehensive` 级臃肿 skill 平均仅 +0.7pp，而精炼的 `standard` 达 +21.5pp）。

### 第 3 步：跑客观检查与盲评配对

> 模型额度与工具红线（硬规则）：跑模型生成或模型评委盲评前，必须单独向用户说明所用模型、调用规模与额度来源并取得该次明确同意。未经明确允许绝不调用用户本机的 Codex（`codex` CLI）等外部模型命令行消耗其订阅或 API 额度；用户要求“起子 agent 跑”时，使用宿主平台自身的子 agent 委派机制，且子 agent 内同样不得调用 Codex。

1. **客观检查（硬门槛）**：在基线与候选产出上分别运行确定性检查（测试通过数、退出码、格式校验、lint 等）。统计“基线通过而候选失败”的项目数 `--regressed-checks`。
2. **盲评产出配对**：把基线产出目录与候选产出目录交给 `ratchet.py pair`：

   ```bash
   python -B scripts/ratchet.py pair --baseline-dir /tmp/base_out --candidate-dir /tmp/cand_out --out /tmp/ratchet_run
   ```
   - 每个 case 在 `/tmp/ratchet_run/blind/<case>/A/` 与 `B/` 下随机分配基线/候选（使用系统随机源，正式评测不要传 `--seed`）。case 默认取两边共有的非隐藏子项（推荐每个 case 一个子目录，如 `base_out/case_01/`、`cand_out/case_01/`；也支持两边有同名文件的扁平目录）。若没有同名子项或想指定子集，用 `--cases case_01,case_02` 显式指定；`--out` 不能等于或位于输入目录内部，`blind/` 已存在时需显式 `--force` 才重建。
   - 映射密钥写入 `/tmp/ratchet_run/keys/blind_key.json`（在 `blind/` 之外，程序不会把 A/B 对应哪个版本打印给评委）。
   - 注意：pair 只处理文件类产出目录（收集文件并脱敏绝对路径文本）；文本类产出可先落盘成文件再放入。密钥文件自己保管，不要发给评委。

### 第 4 步：独立评委打分并裁决

- 评委在**独立上下文**（新会话、子代理或干净评测进程）里只看 `blind/` 下的 A/B 产物和原始任务 prompt，不看 skill 版本、不看密钥。
- 投票文件：每个独立评委写一份 `.json` 文件（例如放到 `votes/judge-1.json`、`votes/judge-2.json`），格式为 `{"votes": [{"case": "<case名>", "choice": "A"}, ...]}`（也接受顶层直接是列表）。`choice` 只能取 `"A"`、`"B"` 或 `"tie"`。每位评委必须对密钥 `mapping` 中的**每个 case 恰好给出 1 条投票**，多投、漏投或非法选项都会拒绝计票并退出非零（投票文件名代表评委身份，不在文件里伪造评委列表）。
- 提交计票与裁决（`--votes` 可重复传文件或目录）：

  ```bash
  python -B scripts/ratchet.py tally \
    --key /tmp/ratchet_run/keys/blind_key.json \
    --votes /tmp/ratchet_run/votes \
    --regressed-checks 0 \
    --old-bytes 4200 --new-bytes 4100 --json
  ```

  计票方式是**先按 case 做评委多数决，再统计 case 数**：每个 case 内候选票 > 基线票记该 case 候选胜，基线票 > 候选票记基线胜，相等（含平局票平分）记该 case 平局。最终 `wins/losses/ties` 是 case 胜/负/平的数量。

### 第 5 步：执行裁决结果（来自 `scripts/ratchet.py` 单一规则函数 `decide`）

| 优先级顺序 | 条件 | 裁决结果 | 含义 |
| --- | --- | --- | --- |
| 1 | `--regressed-checks > 0` | `revert` | 客观检查出现回退，一票否决，不受评委票数影响 |
| 2 | 总 case 数 > 0 且未加 `--after-rerun` 且 `--disputed > 0` 且净胜差 `abs(wins - losses) <= 1` | `rerun` | 胜负接近且存在争议样本：只对争议样本重跑一次独立盲评，最多一次 |
| 3 | 候选胜场 > 负场 | `keep` | 候选保留（含重跑后的结果） |
| 4 | 候选胜场 < 负场 | `revert` | 候选回滚到上一最佳快照 |
| 5 | 平局（胜场 == 负场） | 当且仅当同时提供 `--old-bytes` 与 `--new-bytes` 且 `new_bytes < old_bytes` 时 `keep`，否则 `revert` | 平局时只有确证更短才保留（反膨胀）；缺体积数据保守视为未证明更短 |

也可以用 `verdict` 子命令直接按已知计数验证规则（与 `tally` 调用同一个 `decide` 函数）：

```bash
python -B scripts/ratchet.py verdict --wins 4 --losses 2 --ties 2 --regressed-checks 0
```

## 二、description 改动走专门的触发评测

`description` 决定“什么时候被加载”，改了它必须同时验证两件事：

1. **正例召回**：原本该触发的话仍然触发（看 `evals/trigger_evals.json` 中 `should_trigger: true` 的样本）。
2. **近邻误触发率**：不该触发的话仍不触发（`should_trigger: false` 的近邻样本，如“帮我审查这段普通 Python 代码”不应触发 skill 工作台）。

正例召回提升但误触发暴涨的改动不能算好改动。触发评测时把 query 独立喂给宿主路由环境判断，不要把期望标签写进 prompt 里。

## 三、诚实报告

如果环境没有子代理/独立会话能力，**不要**在同一上下文里扮演“评委 1 和评委 2”再取平均分（共享上下文伪装的共识没有独立性，会放大自我偏好偏差）。此时如实报告：本次只有 E1 单评委诊断结果，或仅运行了 E0 确定性检查，效果提升结论待独立盲评确认。
