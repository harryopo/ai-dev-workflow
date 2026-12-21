# P07 · f-string 对非 datetime 值用时间格式符

| 严重度 | 类别 | 首次事故 | 复发 |
|---|---|---|---|
| 低 | 环境与代码 | 2026-10-31 | 偶发 |

## 现象

```python
ts = path.stat().st_mtime          # float 时间戳
line = f"- 最后修改: {ts:%Y-%m-%d}"  # 期望输出日期
# ValueError: Invalid format specifier（或输出原始 float，视写法）
```

## 根因

f-string 的 `:%Y-%m-%d` 这类时间格式符**只对 `datetime` / `date` 对象生效**（走其 `__format__`）。`st_mtime` 返回的是 float 秒数，float 的 `__format__` 不认时间格式符，直接抛错。这是**类型不匹配**问题：格式符的合法类型是 datetime，拿到的是 float。

## 解法

先转换再格式化，一步到位：

```python
from datetime import datetime
ts = path.stat().st_mtime
line = f"- 最后修改: {datetime.fromtimestamp(ts):%Y-%m-%d}"   # OK
```

判断口诀：**看到 `变量:%Y...` 先查变量类型**——是 datetime 才合法，是 float/int 时间戳必须先 `fromtimestamp()`（UTC 场景用 `fromtimestamp(ts, tz=timezone.utc)`）。

## 适用边界

- **适用**：memory_stats.py 健康面板这类"拿 mtime 输出人类可读日期"的路径——正是它踩的坑；一切 f-string/format 时间输出。
- **不适用**：变量已是 datetime 的场景（天然合法）；数值格式化（`:.2f` 与本坑无关）。
- 关联 P14：mtime 相关输出常见于新鲜度展示，与本坑高发位置重叠，写新鲜度面板时两坑一起防。

## 事故档案

- **2026-10-31**（commit `b243b58`）：super-memory `scripts/memory_stats.py` 健康面板开发期踩到，DEVELOPMENT.md §7 记为坑 7。
