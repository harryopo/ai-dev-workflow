"""core.atomize — 原子化切分与检测（双轴方案 T2，opt-in）。

"一条记忆 = 一个原子事实"的写入纪律（方案书 §2.2，借鉴 Mem0）：Summary 必须
独立成立、可单独检索、可单独失效。本模块提供两个纯函数：

  atomize(text)      复合 Summary → 原子事实列表（句号/分段机械切分，不用 LLM）
  is_atomic(summary) 是否原子（不含复合连接词——提示性质，非 fail-closed 门禁）

时间锚定纪律（P1，借鉴 Mem0 v1.1 Observation Date——"相对时间必须绝对化"）：
  写入原子事实时把相对时间锚定为绝对日期（"上周"→"2026-11-07"），否则 6 个月后
  该事实不可用。本模块不机械转换（需要当前日期语境），由 capture 调用方自检。

自测: `python -m core.atomize`
"""
from __future__ import annotations

import re

# 切分符：中文句读 + 换行。英文句点不切（小数/缩写误切，中文库可接受，见 docstring 限制）
_SPLIT = re.compile(r"[。！？；\n]+")
# 复合连接词表（方案书例词"和/与/然后" + 常见复合连接）。子串检测有误伤（如"参与"含"与"），
# is_atomic 是 capture 时的措辞自检提示，误伤由人工判断兜底
CONNECTORS = ("然后", "同时", "以及", "并且", "接着", "和", "与")
MIN_CHARS = 2  # 切出的片段至少 2 字符（单字片段无检索价值）


def atomize(text: str) -> list[str]:
    """把复合 Summary 切成原子事实列表：按句读/换行切分，过滤空与过短片段。"""
    parts = []
    for raw in _SPLIT.split(text or ""):
        s = raw.strip()
        if len(s) >= MIN_CHARS:
            parts.append(s)
    return parts


def is_atomic(summary: str) -> bool:
    """判断 Summary 是否原子：不含复合连接词即视为原子（提示性质，见模块 docstring）。"""
    s = summary or ""
    return not any(c in s for c in CONNECTORS)


def selftest():
    ok = True
    # 切分：四种句读 + 换行
    parts = atomize("部署了应用。配置了nginx！验证通过；收尾\n归档")
    ok &= parts == ["部署了应用", "配置了nginx", "验证通过", "收尾", "归档"]
    # 过滤空与过短
    ok &= atomize("完整结论。。。a。正式条目") == ["完整结论", "正式条目"]
    ok &= atomize("") == [] and atomize(None) == []
    # 原子检测
    ok &= is_atomic("部署脚本写入 /usr/local/bin") is True
    ok &= is_atomic("讨论了部署和测试") is False       # 含"和"
    ok &= is_atomic("先调研然后动手") is False          # 含"然后"
    ok &= is_atomic("修复参与人列表的分页") is False    # 已知误伤（"参与"含"与"）——提示性质可接受
    # 联动：机械切分只认句读——无句读的复合句切不出来，但 is_atomic 能拦
    s = "修好了部署。然后更新了文档和索引"
    ok &= atomize(s) == ["修好了部署", "然后更新了文档和索引"]
    ok &= is_atomic("修好了部署") is True
    ok &= is_atomic("然后更新了文档和索引") is False
    print("atomize selftest:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    import sys
    sys.exit(selftest())
