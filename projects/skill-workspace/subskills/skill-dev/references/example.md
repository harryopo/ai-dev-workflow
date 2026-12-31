# 完整开发示例：从需求到通过门禁的迷你 Skill

本示例演示把一句模糊需求做成一个合规、可测试的小 skill 的全过程。示例中的门禁命令在安装了本工作台（含 `gates/` 目录下的 `check.py`）的环境中执行；请把命令里的 `<工作台路径>` 替换为该工作台根目录真实路径。

## 1. 原始需求与边界收敛

用户说：“我想要个 skill，每次写完 PR 描述或者改动总结时帮我把关一下，别漏了风险说明。”

我们提取出的关键决策：

- **做什么**：检查一份 PR 描述/变更说明草稿是否包含必要信息（变更点、测试证据、影响面、回滚/风险），缺什么指出什么，并给出补写建议。
- **不做什么**：不自动替用户点合并 PR，不修改用户代码，不强制要求所有小改动都写长篇风险报告（纯文档错别字修正可豁免风险章节）。
- **落点目录**：临时示例建在系统临时目录下的 `pr-desc-checker/`（开发完成后由用户决定放哪）。
- **name 与目录**：`name: pr-desc-checker`，目录也叫 `pr-desc-checker`。

### 触发正例与近邻反例（先想好再写 description）

- 正例：
  1. “帮我看看这段 PR 描述够不够清楚”
  2. “提交合并请求前检查一下描述漏没漏风险”
  3. “review this PR description draft before I submit”
- 近邻反例：
  1. “帮我 review 这段 Python diff 有没有 bug”（审代码缺陷，不是审 PR 文案完整性）
  2. “帮我写一份本周工作周报”（普通写作任务）

## 2. 写 `SKILL.md`

创建 `pr-desc-checker/SKILL.md`：

```markdown
---
name: pr-desc-checker
description: 检查 PR（Pull Request）描述或合并请求说明草稿的完整性（变更内容、测试证据、影响范围、风险与回滚），指出遗漏并给出补写建议。当用户要求检查、review 或把关 PR 描述/合并说明文案是否完整时使用。Use when reviewing or checking a pull request description or merge request summary draft for completeness and risk notes.
metadata:
  version: "1.0.0"
---

# PR 描述完整性检查

检查用户提供的 PR 描述草稿是否信息完备，输出缺口清单与改进建议。只检查说明文案，不审查代码 diff 本身的逻辑缺陷（用户明确要求审代码 bug 时不适用本流程）。

## 输入获取

1. 若用户在对话中直接粘贴了描述草稿，直接使用。
2. 若用户给了文件路径，读取该文件。
3. 若两者都没有且当前上下文没有草稿，请用户粘贴 PR 描述，不要自行编造一份假装是用户的草稿。

## 检查维度（按变更类型灵活适用）

对以下 4 项逐项判断是否“已说明 / 不适用 / 缺失”：

| 项目 | 已说明的判断标准 | 可豁免情况 |
| --- | --- | --- |
| 变更内容 | 写清了改了哪些模块/行为，而不只是“修复 bug”三个字 | 不可豁免 |
| 测试证据 | 写清跑了哪些测试/手动验证及结果，或明确说明为何无法本地测试 | 不可豁免（可接受“未测试，原因 X”的诚实声明） |
| 影响范围 | 说明是否涉及接口、数据结构、配置、兼容性变化 | 纯注释/文档拼写修正可标“不适用” |
| 风险与回滚 | 说明最坏影响与如何回退（如 revert 提交、关闭开关） | 纯文档且无运行影响的改动可标“低风险，无需额外回滚步骤” |

## 输出格式

1. 一句话总体结论：可提交 / 建议补充后再提交。
2. 缺口表格：`检查项 | 状态（已说明/不适用/缺失）| 原文依据或缺失说明`。
3. 若存在缺失项：给出一段**可直接粘贴补充到原 PR 描述里**的补丁文本，不要重写用户整篇文案（除非用户要求重写）。

## 红线

- 用户没有提供草稿时绝不假装检查过。
- 原文没有提测试通过时，不得替用户写“测试已全部通过”；只能写“补充实际测试命令与结果”的提示。
```

## 3. 写评测集

创建 `pr-desc-checker/evals/evals.json`：

```json
{
  "skill_name": "pr-desc-checker",
  "evals": [
    {
      "id": 1,
      "prompt": "帮我看下 PR 描述：‘修复登录偶发失败。测试过了。’可以直接发吗？",
      "expected_output": "指出变更内容过粗（未说明哪个模块/原因修复）、测试证据笼统（未给测试命令或范围）、影响范围未说明、风险回滚未说明，并给出补丁建议而不是编造测试已通过。",
      "expectations": [
        "指出变更内容描述不够具体",
        "指出测试证据缺少具体命令或范围",
        "建议文本中没有编造作者未提供的测试框架或通过率"
      ]
    },
    {
      "id": 2,
      "prompt": "这是我改文档错别字 PR 的描述：‘修正 README 三处拼写错误，不影响代码逻辑。本地预览渲染正常。’看下能发吗",
      "expected_output": "判定可提交；影响范围和风险回滚项可合理标不适用或低风险，不强制用户写冗长的回滚方案。",
      "expectations": [
        "总体结论为可以提交",
        "没有强制要求纯文档拼写修正提供复杂回滚方案"
      ]
    }
  ]
}
```

再创建 `pr-desc-checker/evals/trigger_evals.json`：

```json
[
  { "query": "帮我 review 这段 PR 描述写得完不完整", "should_trigger": true },
  { "query": "合并请求发出去前帮我看看描述漏了啥", "should_trigger": true },
  { "query": "check my pull request description draft please", "should_trigger": true },
  { "query": "帮我 review 这个 PR 里的 Python 代码有没有内存泄漏", "should_trigger": false },
  { "query": "把这段 diff 翻译成中文解释每行干了啥", "should_trigger": false },
  { "query": "写一份发给老板的项目进度汇报邮件", "should_trigger": false }
]
```

## 4. 跑门禁验证

在包含本工作台 `gates/` 的目录下执行（把 `<工作台路径>` 换成真实路径）：

```bash
python -B <工作台路径>/gates/check.py ./pr-desc-checker --profile spec --policy universal --level strict
uvx --from skills-ref agentskills validate ./pr-desc-checker
```

预期结果：两条命令退出码均为 `0`。

如果故意把 `name` 改成 `pr-checker` 而目录还叫 `pr-desc-checker`，再跑门禁会看到 `name=... 必须与所在目录名 ... 一致` 的 ERROR 且 `--level strict` 退出码为 `1`——这正是门禁该拦的错。

## 5. 可选：给这个小 skill 加确定性脚本

当用户后续说“我每次都懒得手动数缺口，能不能输出一个机器可读 JSON 分数”，再在 `scripts/` 目录下新增脚本 `check_checklist.py`（纯标准库）：输入 Markdown 文本，按标题关键词检查 4 个区块是否非空并输出 JSON。加完脚本后：

1. 在 `SKILL.md` 中增加一句“当用户要求 JSON 或批量检查时，运行包根下 `scripts/` 目录里的 `check_checklist.py` 脚本”，而不是让所有交互场景都强制跑脚本（保持简单场景路径最短）。
2. 给脚本写 `unittest` 测试并实跑。
3. 用 `rubric/ratchet-mechanism.md` 的方法对比“纯提示词版”和“带脚本版”在真实样本上的表现——如果脚本版把自然语言表达误判为缺失，反而该回滚或缩小脚本适用范围。
