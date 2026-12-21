# P03 · Write/Edit 落盘 CRLF 假差异

| 严重度 | 类别 | 首次事故 | 复发 |
|---|---|---|---|
| 中 | 文件读写 | 2026-10 初 | 频繁（Windows 环境常态） |

## 现象

用 Write/Edit 工具写出的 Markdown 文件，在 shell 里出各种怪状：

- `for f in $(cat list.txt); do ...` 循环里文件名尾部带看不见的 `\r`，路径对不上；
- `diff a.md b.md` 明明内容一样却报全文件差异；
- `grep "pattern" file` 匹配不上肉眼可见的行。

## 根因

Write/Edit 工具在本机（Windows）落盘使用 **CRLF** 行尾，而 shell（Git Bash）读行、diff、grep 默认按 LF 处理。`\r` 留在行尾/字段的落盘文件里，造成三类假差异：字符串比较不等、文件名携带 `\r`、行尾锚定 `$` 失效。工作区曾用 `.gitattributes` 钉死文本文件为 LF（commit `b5ed426`，2026-10-05）来保 git 侧一致，但工具落盘行为本身不变，工作副本内的坑仍在。

## 解法

三个层面分别处理：

```bash
# 1. shell 循环取文件名：剥 \r
while IFS= read -r f; do f="${f%$'\r'}"; echo "$f"; done < list.txt
# 或整体清洗：tr -d '\r' < list.txt > list.clean

# 2. 比对：用 strip 选项
diff --strip-trailing-cr a.md b.md
grep --strip-trailing-cr "pattern" file

# 3. git 侧：仓库已钉 .gitattributes（* text=auto eol=lf），新仓库照搬
```

Python 侧读取一律 `open(path, encoding="utf-8")` 配合 `splitlines()`（吃掉 `\r\n`），不要手动按 `\n` split。

## 适用边界

- **适用**：本机所有 Write/Edit 落盘文件的后续 shell/比对操作；跨机器同步 Markdown。
- **不适用**：纯 Python 内部读写（`splitlines` 天然兼容）；Linux 服务器侧产物。
- 与 P01 无冲突：tail/grep 读 CRLF 文件时注意行尾锚定失效（`2026-10-04\r` 不匹配 `2026-10-04$`）——这正是 P05 锚定问题的 Windows 加重因素。

## 事故档案

- **2026-10-05**（commit `b5ed426`）：多次假差异逼出仓库级对策，`.gitattributes` 钉死 LF，DEVELOPMENT.md §6 固化 shell 侧 `tr -d '\r'` 纪律。
