# P06 · pathlib glob 不支持绝对 pattern

| 严重度 | 类别 | 首次事故 | 复发 |
|---|---|---|---|
| 低 | 环境与代码 | 2026-10-31（M1 开发期） | 偶发 |

## 现象

```python
root = Path("D:/memory")
files = root.glob("D:/memory/**/*.md")   # 期望全库扫描
# 结果：空列表（或抛 NotImplementedError / ValueError，视 Python 版本）
```

同样的 pattern 用 `glob.glob()` 模块就好好的，换了 pathlib 就空手而归。

## 根因

**Python 设计如此**：`Path.glob()` / `Path.rglob()` 的 pattern 参数**必须相对于基准目录**，不接受绝对路径——pattern 会被直接拼接进内部遍历逻辑，绝对 pattern 无法参与相对遍历。`glob.glob()` 模块则支持绝对 pattern，两者行为不一致，记忆迁移时极易踩。

## 解法

pattern 永远相对基准目录写；跨目录就换基准或多次调用再合并：

```python
# 正确姿势
root.glob("**/*.md")          # 递归全库
root.glob("learnings/*.md")   # 相对子目录
root.rglob("*.md")            # 显式递归版

# 跨目录：多个基准分别 glob 后合并
from itertools import chain
files = list(chain.from_iterable(base.glob("**/*.md") for base in [root_a, root_b]))
```

core 里的标准实现见 doctor.py `_md_files()`：`root.rglob("*.md")` + 路径噪声过滤（node_modules/.git/.mimosa）。

## 适用边界

- **适用**：一切 `Path.glob` / `Path.rglob` 调用。看到 glob 参数以 `/` 或盘符开头即为病灶。
- **不适用**：`glob.glob()` 模块（支持绝对 pattern）；`os.scandir` 手写遍历。
- core 约定统一 pathlib（跨平台分隔符安全），不引入 glob 模块混用。

## 事故档案

- **2026-10-31**（M1 doctor.py / retrieval.py 开发期，commit `aac85fe` 前后）：全库扫描初版误用绝对 pattern，修正后 DEVELOPMENT.md §7 记为坑 6。
