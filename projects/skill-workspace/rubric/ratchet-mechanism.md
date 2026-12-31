# 行为棘轮机制（与 `scripts/ratchet.py` 完全一致的权威规则）

行为棘轮解决一个问题：**在迭代 skill 时防止“越改越差”或“越改越臃肿”，同时不错过真正有效的简化。**

与旧版棘轮的根本区别：旧版要求“静态/混合评分只升不降”才能保留；本版棘轮的保留依据是**真实任务产出的对照胜负与客观检查结果**，静态评分不参与保留裁决。

## 一、证据阶梯（Evidence Ladder）

用统一的 E0–E3 标记说明当前结论的证据等级，汇报时不跨级吹牛：

| 等级 | 含义 | 例子 | 能证明什么 |
| --- | --- | --- | --- |
| E0 | 确定性机械检查 | 门禁 `check.py` strict、单元测试 `unittest`/pytest、官方 `agentskills validate`、脚本真实执行退出码 | 结构合规、语法正确、脚本没崩；**不证明文案改得更好** |
| E1 | 单产物读评诊断 | 模型按 `rubric/darwin-rubric.md` 给一份 skill 打分、指出触发或结构缺陷 | 发现显性短板与排序候选草稿；**预测实测提升的能力很弱** |
| E2 | 同任务对照实测 | 同一批任务上分别用基线 skill 与候选 skill 跑出真实产物，做盲评 A/B 对照 + 客观检查对比 | 在该批任务分布上候选是否优于基线（保留/回滚的直接依据） |
| E3 | 独立留出与跨环境复现 | 在未参与调参的留出集、不同模型/宿主或不同时间段重复 E2 验证仍稳定占优 | 改动不是对特定测试题或单次随机性的过拟合 |

> 重要实证背景：ACES（`https://arxiv.org/html/2608.20614`）显示 E0 式的结构分与 E1 读评分对实测 Skill Lift 几乎没有单调预测力（ρ 接近 0，置信区间跨零）。所以**E0/E1 达标只是允许进入 E2 测试的入场券，不是保留理由**。

## 二、唯一裁决函数 `decide` 规则

`scripts/ratchet.py` 中的 `decide(wins, losses, ties, regressed_checks=0, old_bytes=None, new_bytes=None, disputed=0, after_rerun=False)` 是 `verdict` 与 `tally` 两个子命令共用的唯一实现。按以下**严格顺序**判定：

1. **参数非负检查**：五个计数参数任一小于 0 时抛错拒绝。
2. **客观检查回退一票否决**：`regressed_checks > 0`（基线通过而候选失败的确定性检查项数大于 0）-> 立即返回 **`revert`**，不进入任何重跑或投票比较。
3. **争议重跑（最多一次）**：同时满足 `wins + losses + ties > 0`、`after_rerun == False`、`disputed > 0` 且净胜差 `abs(wins - losses) <= 1` -> 返回 **`rerun`**（只对争议样本重跑一次独立盲评）。若已带 `after_rerun=True` 则不再触发重跑，继续往下判。
4. **胜负比较**：
   - `wins > losses` -> **`keep`**；
   - `losses > wins` -> **`revert`**。
5. **平局反膨胀规则**（`wins == losses`）：当且仅当 `old_bytes` 和 `new_bytes` **都不为 None 且 `new_bytes < old_bytes`**（候选体积严格更小）时返回 **`keep`**；否则一律返回 **`revert`**（未提供新旧字节数时视为“未证明更短”，同样回滚）。

返回值 JSON 结构为 `{"action": "keep" | "revert" | "rerun", "reason": "<中文原因说明>"}`。非 JSON 文本输出中，`verdict` 打印 `[结果] KEEP / REVERT / RERUN — 原因`（大写英文 action），`tally` 打印 `[结果] 保留 KEEP / 回滚 REVERT / 重跑争议样本 RERUN — 原因`。

> 注意：`ratchet.py verdict` 和 `tally` 正常完成裁决时进程退出码为 `0`（即使 `action` 是 `revert`）——因为“成功算出应回滚”是工具正常执行成功，不是工具故障。是否回滚必须读取输出的 `action` 字段。

## 三、计票方式（`tally` 如何得到 `wins/losses/ties`）

`tally` 不直接把每张选票加总当成胜场，而是两层计票：

1. **单评委对单 case**：每份投票文件（顶层列表或 `{"votes": [...]}`）必须对密钥 `mapping` 中的每个 `case` 恰好有 1 条 `{"case": ..., "choice": ...}` 记录；`choice` 只能是 `"A"`、`"B"`、`"tie"`，否则报错退出（非零退出码）。
2. **多评委对同一 case 多数决**：把 A/B 通过 `mapping` 解盲映射回 `baseline` 或 `candidate` 后计票：
   - 候选票数 > 基线票数 -> 该 case `outcome = "candidate"`；
   - 基线票数 > 候选票数 -> 该 case `outcome = "baseline"`；
   - 两者相等（含平分，如两评委一选 A 一选 B）-> 该 case `outcome = "tie"`（评委投的 `tie` 票不额外偏袒任何一方，只影响候选/基线票数的差距）。
3. **case 级汇总**：统计 `outcome == "candidate"` 的 case 数为 `wins`、`"baseline"` 为 `losses`、`"tie"` 为 `ties`，传给 `decide`。
4. `tally` 的 `--disputed` 参数默认是 `0`：**不会因为多个评委意见不一致就自动重跑**，只有调用方显式传 `--disputed <争议case数>`（并满足上面的净胜差条件）才触发 `rerun`。这样设计是因为重跑要消耗真实模型调用预算，必须由流程显式决策，而不是脚本偷偷重跑。

## 四、盲评执行与防作弊守则

- **A/B 逐 case 独立随机**：`pair` 对每个 case 独立用随机比特决定 A 是基线还是候选，防止评委猜测“永远选 A”或“A 总是旧版”的系统性偏差。正式运行不传 `--seed`（用 `secrets.SystemRandom`）；`--seed` 仅供单元测试复现。
- **密钥隔离**：映射写入 `<out>/keys/blind_key.json`。评委上下文中只给 `blind/` 路径和任务说明，**不给 `keys/` 路径、不给原始 `baseline_dir` / `candidate_dir` 路径**；`pair` 输出的 JSON 也不含 `mapping` 内容。
- **防答案泄漏与路径泄露**：`pair` 复制时跳过点开头的隐藏文件/目录、缓存目录和测试答案类文件名，并把文本里出现的基线/候选/输出/cwd 绝对路径替换为 `<REDACTED>`。
  - 注意它的边界：它只能替换已知目录字符串。如果产物正文里本身就写了“我用的是新版优化 skill”这类暴露身份的自述文字，评委仍可能猜出身份——评测任务设计时应要求产出面向任务本身（如代码、表格、报告正文），而不是产出“关于 skill 版本的自我说明”。
- **回滚方式**：按 AP-02 反模式规则，回滚用实验前的独立快照恢复，**不用 `git checkout --` 覆盖工作区**，以免冲掉用户未提交的修改。

## 五、常见裁决示例速查

| wins | losses | ties | regressed | disputed / after_rerun | old_bytes / new_bytes | 结果 |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | 1 | 2 | 1 | 0 / False | - | `revert`（客观回退一票否决） |
| 2 | 2 | 4 | 0 | 3 / False | - | `rerun`（净胜差 0 ≤ 1 且有争议，未重跑过） |
| 2 | 2 | 4 | 0 | 3 / True | 5000 / 5100 | `revert`（重跑后仍平局且未变短） |
| 3 | 2 | 3 | 0 | 2 / True | - | `keep`（已重跑后不再触发 rerun，按胜多于负保留） |
| 4 | 2 | 2 | 0 | 0 / False | - | `keep`（胜多于负） |
| 2 | 2 | 4 | 0 | 0 / False | 5000 / 4800 | `keep`（平局但严格变短 200 字节） |
| 2 | 2 | 4 | 0 | 0 / False | 未提供 | `revert`（平局未证明更短） |

> 优先级提醒：只要满足“未重跑 + `disputed > 0` + `abs(wins-losses) <= 1`”，规则 3 就优先于胜负比较触发 `rerun`（哪怕当前暂时是 3 胜 2 负）。这正是 `decide` 的真实判定顺序，可用 `python -B scripts/ratchet.py verdict --wins 3 --losses 2 --disputed 1` 立即验证。
