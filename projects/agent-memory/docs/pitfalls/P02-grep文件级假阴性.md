# P02 · grep 文件级假阴性（同文件健康条目掩护坏条目）

| 严重度 | 类别 | 首次事故 | 复发 |
|---|---|---|---|
| 高 | 检索扫描 | 2026-10（super-memory 五项体检轮） | 结构性，易复发 |

## 现象

用文件级 grep 审计记忆库格式，例如找"缺 **Logged** 字段的条目"：

```bash
grep -L "Logged" learnings/*.md   # 期望列出坏文件，结果为空 → 误判"格式健康"
```

实际某个文件里有一条缺 `Logged` 的坏条目，但同文件的其他条目都健康——`grep -L` 只报告"整个文件不含匹配行"的文件，于是坏条目被同文件的健康条目**掩护**，审计通过，坏数据留在库里直到被下游消费才暴露。

## 根因

`grep -L`（以及任何以**文件**为判定单位的 grep 变体）的语义是文件级的："此文件中不存在任何匹配行"。而记忆库的结构单位是**条目**（`## [LRN-YYYYMMDD-NNN]`），一个文件容纳多条目、健康程度参差。判定单位与结构单位错配 → 假阴性。这是结构性问题，不是 grep 的 bug——工具语义选错了。

## 解法

条目级扫描代替文件级判定。core/doctor.py 的第 6 项检查（条目格式齐全性）就是标准实现：

```python
# 思路：按条目标题行切块，逐块查必备字段
import re
K_HEAD = re.compile(r"^## \[(LRN-\d{8}-\d+)\]\s*(.*)$", re.M)

blocks = K_HEAD.split(text)   # 或 finditer 切块
for eid, title, block in blocks:
    if "**Logged**" not in block:
        findings.append((eid, "缺 Logged 字段"))
```

直接用现成工具：`python -m core.doctor`（六项体检，条目级，含字段齐全性、非法码、断链等）。super-memory 侧对应 `scripts/memory_stats.py` 健康面板。

## 适用边界

- **适用**：一切"一个文件多条目、条目独立健康"的结构——learnings、knowledge、hostlib 条目、任何 `[ID]` 标题切块的库。
- **不适用**：真·单条目文件（frontmatter 型 hostlib 单文件单条，文件级判定安全）；与格式无关的全文内容搜索（搜关键词本来就该文件级/条目级都行）。
- 记住反面教训 P05：条目级扫描里的正则别误用锚定。

## 事故档案

- **2026-10 下旬**（super-memory 检索与触发优化轮，commit `aef9c9b`，2026-10-24）：五项体检设计中明确"用条目级 python 扫描替代 grep -L"，此坑从 dogfood 教训固化为 doctor 检查项。
