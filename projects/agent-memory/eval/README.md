# eval/ · M4a 基准实测方案与骨架

> **目标**（ROADMAP M4a 验收）：可引用的实测表 + 诚实差距分析。
> **状态**：**首批真实数字已出**（2026-11-12，50 题抽样：recall@5=0.913 / recall@10=0.935）——见 §7；端到端口径（LLM judge）待二期。
> 最后更新：2026-11-12

## 1. 口径（关键设计决策）

**第一阶段（已实现）：会话级检索召回，零 LLM 成本**

- LongMemEval 每题自带 **gold evidence 会话标注**（`answer_session_ids`）——**会话级 recall 是官方定义的评估维度**（repo README 明文："used for session-level memory recall accuracy evaluation"），非自创口径；
- 把每题的 haystack 会话转成 core 记忆库（Markdown 条目），用 question 当 query 跑 `core.retrieval.search`；
- 指标：**recall@5 / recall@10 / MRR**，按 question_type 分组。

**诚实声明**：这是**检索层**评估，与 Mem0 公开的 49.0%（端到端答案准确率，含 LLM 生成与 judge）**口径不同、不可直接对比**——对比表必须分开列口径。检索召回是 BM25-lite（A01）的直接量化，也是论文 evaluation 章的检索层素材。

**第二阶段（待 LLM API，不在本骨架）**：答案准确率口径——记忆增强回答 + LLM judge（官方 `evaluate_qa.py` gpt-4o 形态），对齐官方评测形态，可与 mem0/Letta 同表对比。成本与 API key 由用户决定后另起。

## 2. 子集与规模

| 项 | 选择 | 理由 |
|---|---|---|
| 数据版本 | **longmemeval-cleaned**（HF xiaowu0162/longmemeval-cleaned） | 官方去噪版（移除干扰答案的噪声会话），比原版干净 |
| 变体 | **longmemeval_s.json**（S 档） | M 档 haystack 更大；首跑取 S 档（每题 ~500 会话以内） |
| 首跑规模 | **抽样 50 题**（固定种子） | 全 500 题的转换+评估耗时先探底，抽样结果标注"50 题抽样" |
| V2 | 不接入 | 方向不对口（web agent 体验记忆），见 docs/research §一 |

## 3. 转换设计（lme_to_memory.py）

- **每题独立记忆库**（题间 haystack 不共享，不得混库）：`eval/work/<question_id>/memory/*.md`；
- 会话 → learnings 格式条目：`## [SES-<题ID>-<会话序号>] 会话 <序号>`，正文放对话原文，**不加 Tags/人工元数据**（避免给检索器作弊优势）；
- evidence 会话 ID 清单落 `eval/work/<question_id>/evidence.json` 供评估比对；
- 转换器只读 JSON → 写 Markdown，不修改 core。

## 4. 一键流程（已实测验证）

```bash
# 数据落位：longmemeval_s_cleaned.json 在 eval/data/（gitignore，277MB 不进库）
python eval/scripts/inspect_lme.py --file eval/data/longmemeval_s_cleaned.json
python eval/scripts/lme_to_memory.py --sample 50 --seed 42      # 抽样 50 题
python eval/scripts/eval_recall.py                              # → eval/results/recall_report.md
# 全量 500 题：--sample 500（约 24k 会话文件，转换+评估 ~20 分钟）
```

## 5. 环境依赖

| 依赖 | 状态 | 说明 |
|---|---|---|
| Python ≥3.9 | ✓ | eval 脚本与 core 同守纯标准库（评估器零第三方依赖） |
| 数据集 | ✓ 已下载 | `longmemeval_s_cleaned.json` 277MB（gitignore 不进库）；下载走本机代理 `curl -x http://127.0.0.1:7897`（2026-11-12 实测） |

## 6. 已知限制

- 检索召回口径只评估 A01 检索层——巩固/快照/衰减等机制不在本口径内；
- LongMemEval 会话以英文为主——BM25-lite 的 CJK 二元组在英文数据上退化为拉丁词切分（中文加权权重失效），**结果偏保守**，这是诚实差距分析的一部分；
- 词法检索 vs embedding 系的语义鸿沟在召回口径同样存在——预期 recall 不惊艳，如实报告；
- 抽样 50 题有抽样误差（±CI 在报告中标注）。

## 7. 实测结果（2026-11-12 全量基线；2026-11-14 M-HARDEN 复测）

**M-HARDEN 复测（IDF 统计化后）：recall@5 = 0.951 · recall@10 = 0.979 · MRR = 0.897**（n=470，完整表：`results/recall_report.md`）

| 版本 | recall@5 | recall@10 | MRR | 变化 |
|---|---|---|---|---|
| 基线（IDF 常数，2026-11-12） | 0.857（±0.032） | 0.902（±0.027） | 0.825 | — |
| **M-HARDEN（IDF 统计化，2026-11-14）** | **0.951** | **0.979** | **0.897** | **+9.4 / +7.7 / +7.2 pp** |

| question_type | n | r@5（基线→复测） | r@10（基线→复测） | 全败率（→复测） |
|---|---|---|---|---|
| knowledge-update | 72 | 0.972→1.000 | 0.986→1.000 | 3%→0 |
| single-session-assistant | 56 | 0.964→1.000 | 0.964→1.000 | 4%→0 |
| temporal-reasoning | 127 | 0.882→0.921 | 0.913→0.976 | 12%→8% |
| single-session-user | 64 | 0.859→1.000 | 0.938→1.000 | 14%→0 |
| multi-session | 121 | 0.835→0.959 | 0.917→0.975 | 17%→4% |
| **single-session-preference** | 30 | 0.367→0.733 | **0.400→0.867** | **63%→27%** |

### 诚实差距分析（复测版）

1. **检索召回不是记忆系统的短板（复测后更硬）**：BM25 纯词法 recall@10=97.9%——远高于 Mem0 端到端 49.0%（口径不同不可直接比，量级差距明确指向：端到端低分的主因在**答案生成/整合层**而非检索层）。**借鉴闭环实证**：竞品调研（Cognee 手写 BM25）→ IDF 统计化 → 指标 +7.7pp——可引用的工程改进案例（论文素材）。
2. **统计 IDF 的机理**：罕见词（如 preference 类的特异性名词）IDF 上升、常见词下降——首命中位前移，间接归因类的"特异性证据词"终于拿到应有的权重。失败模式残余：preference 27% 全败（纯推理归因，词法无法覆盖）、temporal 8%（时序排序）、multi-session 4%（多跳分散）——三类残余均属语义/推理层，词法结构性边界清晰。
3. **同分 mtime 决胜与空结果诊断**为本版新增辅助行为（对 recall 无直接贡献，对 agent 使用体验有）。
4. **A01 已知限制的更新**：零语义层的量化代价从"约 10 个百分点"修正为"约 2 个百分点"（IDF 统计化后）——词法甜区扩大，语义层边际价值收窄。
5. 两版数字（n=470）均达论文可引用精度。

### 二期路线（端到端口径，待用户决定 LLM API 成本）

- 记忆增强回答（检索 top-k 注入）→ 官方 `evaluate_qa.py`（gpt-4o judge）→ 与 mem0/Letta 同表对比；
- oracle 版（15MB）可做管线验证：evidence-only 历史的答案准确率是检索层质量的上限信号。
