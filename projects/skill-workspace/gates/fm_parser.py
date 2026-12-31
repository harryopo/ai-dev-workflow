#!/usr/bin/env python3
"""轻量、严格的 SKILL.md YAML frontmatter 解析器（纯 Python 标准库，唯一实现）。

设计取舍（与 PyYAML 差异均属刻意为之）：
- 遵循 YAML 1.2 核心标量习惯：true/false 解析为布尔，整数/浮点解析为数值，其余保持字符串；
  日期（2026-08-04）保持 ISO 字符串而非 datetime.date（避免不可 JSON 序列化）；
  yes/no/on/off 保持字符串（Claude Code 官方布尔字段同时接受字符串 yes/no，门禁按规则判定）。
- 比 PyYAML 严格：拒绝重复键、tab 缩进、顶层非 map、BOM、未闭合 frontmatter。
- 支持：块映射（任意层级）、块序列（含 - key: val 映射项）、普通多行标量续行、
  字面/折叠块标量（|、>、含 +/- chomping 与超缩进行保留换行）、flow list/map、单双引号字符串。
"""

from __future__ import annotations

import json
import re

__all__ = ["parse_frontmatter", "split_markdown", "FrontmatterError"]


class FrontmatterError(ValueError):
    """frontmatter 解析错误。"""


_KEY_COLON = object()


def _split_top(s: str, sep: str = ",") -> list[str]:
    parts, buf, quote, depth, i = [], [], None, 0, 0
    while i < len(s):
        ch = s[i]
        if quote == '"':
            buf.append(ch)
            if ch == "\\" and i + 1 < len(s):
                i += 1
                buf.append(s[i])
            elif ch == '"':
                quote = None
        elif quote == "'":
            buf.append(ch)
            if ch == "'":
                if i + 1 < len(s) and s[i + 1] == "'":
                    i += 1
                    buf.append(s[i])
                else:
                    quote = None
        else:
            if ch in ('"', "'"):
                quote = ch
                buf.append(ch)
            elif ch in "[{":
                depth += 1
                buf.append(ch)
            elif ch in "]}":
                depth -= 1
                buf.append(ch)
            elif ch == sep and depth == 0:
                parts.append("".join(buf).strip())
                buf = []
            else:
                buf.append(ch)
        i += 1
    if quote is not None:
        raise FrontmatterError(f"未闭合的引号：{s[:80]}")
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _unquote_double(raw: str) -> str:
    try:
        return json.loads(raw)
    except Exception:
        inner = raw[1:-1]
        # YAML 常见转义
        out = []
        i = 0
        escapes = {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "r": "\r", "0": "\0"}
        while i < len(inner):
            if inner[i] == "\\" and i + 1 < len(inner):
                nxt = inner[i + 1]
                if nxt == "u" and i + 5 < len(inner):
                    try:
                        out.append(chr(int(inner[i + 2 : i + 6], 16)))
                        i += 6
                        continue
                    except ValueError:
                        pass
                out.append(escapes.get(nxt, nxt))
                i += 2
            else:
                out.append(inner[i])
                i += 1
        return "".join(out)


def _strip_comment(raw: str) -> str:
    out, quote, i = [], None, 0
    while i < len(raw):
        ch = raw[i]
        if quote == '"':
            out.append(ch)
            if ch == "\\" and i + 1 < len(raw):
                i += 1
                out.append(raw[i])
            elif ch == '"':
                quote = None
        elif quote == "'":
            out.append(ch)
            if ch == "'":
                if i + 1 < len(raw) and raw[i + 1] == "'":
                    out.append(raw[i + 1])
                    i += 1
                else:
                    quote = None
        else:
            if ch in ('"', "'"):
                quote = ch
                out.append(ch)
            elif ch == "#" and (i == 0 or raw[i - 1] in " \t"):
                break
            else:
                out.append(ch)
        i += 1
    return "".join(out).strip()


def _split_kv(line: str) -> tuple[str, str] | None:
    quote, i = None, 0
    while i < len(line):
        ch = line[i]
        if quote == '"':
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                quote = None
        elif quote == "'":
            if ch == "'":
                quote = None
        else:
            if ch in ('"', "'"):
                quote = ch
            elif ch == ":":
                # YAML 映射键分隔符冒号后须为空白或行尾（避免把 https://a 当键）
                if i + 1 < len(line) and line[i + 1] not in " \t":
                    i += 1
                    continue
                return line[:i].strip(), line[i + 1:].strip()
        i += 1
    return None


def parse_scalar(raw: str):
    s = raw.strip()
    if s == "":
        return ""
    if s.startswith('"') and s.endswith('"') and len(s) >= 2:
        return _unquote_double(s)
    if s.startswith("'") and s.endswith("'") and len(s) >= 2:
        return s[1:-1].replace("''", "'")
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        return [parse_scalar(x) for x in _split_top(inner)] if inner else []
    if s.startswith("{") and s.endswith("}"):
        inner = s[1:-1].strip()
        out = {}
        if not inner:
            return out
        for item in _split_top(inner):
            kv = _split_kv(item)
            if kv is None:
                # flow map 里允许无空格冒号 {a:1}，这里做兜底切分
                if ":" not in item:
                    raise FrontmatterError(f"非法 flow map 项：{item}")
                k, v = item.split(":", 1)
                kv = (k.strip(), v.strip())
            k, v = kv
            key = str(parse_scalar(k)) if k.startswith(("'", '"')) else k
            if key in out:
                raise FrontmatterError(f"重复键：{key}")
            out[key] = parse_scalar(v)
        return out
    low = s.lower()
    if low in ("true", "false"):
        return low == "true"
    if low in ("null", "~"):
        return None
    if re.fullmatch(r"[-+]?\d+", s):
        return int(s)
    if re.fullmatch(r"[-+]?(?:\d+\.\d*|\.\d+)(?:[eE][-+]?\d+)?", s):
        return float(s)
    return s


def _indent_of(raw: str) -> int:
    n = 0
    for ch in raw:
        if ch == " ":
            n += 1
        elif ch == "\t":
            raise FrontmatterError("frontmatter 缩进含 tab（YAML 禁止）")
        else:
            break
    return n


def _next_sig(work: list[str], i: int, line_offset: int) -> int:
    while i < len(work):
        s = work[i].strip()
        if s and not s.startswith("#"):
            return i
        i += 1
    return i


def _parse_block_scalar(work: list[str], start: int, parent_indent: int, style: str, chomp: str, explicit: str) -> tuple[str, int]:
    # 先确定基础缩进（显式数字或首个非空行的缩进）
    j = start
    first_nb = -1
    while j < len(work):
        ln = work[j]
        if ln.strip():
            first_nb = j
            break
        j += 1

    if explicit:
        base_indent = parent_indent + int(explicit)
    elif first_nb != -1 and _indent_of(work[first_nb]) > parent_indent:
        base_indent = _indent_of(work[first_nb])
    else:
        # 没有合法缩进内容
        return "", start

    segs: list[str] = []
    k = start
    while k < len(work):
        ln = work[k]
        if not ln.strip():
            segs.append("")
            k += 1
            continue
        ind = _indent_of(ln)
        if ind < base_indent:
            break
        segs.append(ln[base_indent:])
        k += 1

    # 去掉末尾空白段前先记录末尾换行数（供 chomping 使用）
    # 每个被收集的物理行都对应一个换行符；去掉最后的换行后得到基础内容
    # 用 segs 计算：
    # 找出末尾连续空串数量 trailing_empty；非空段数 = len(segs) - 前导空白 - trailing_empty 等
    lead_empty = 0
    while lead_empty < len(segs) and segs[lead_empty] == "":
        lead_empty += 1
    if lead_empty == len(segs):
        # 全空块
        if chomp == "+":
            return "\n" * len(segs), k
        return "", k

    trail_empty = 0
    while trail_empty < len(segs) - lead_empty and segs[len(segs) - 1 - trail_empty] == "":
        trail_empty += 1

    if style == "|":
        literal = ("\n".join(segs) + "\n") if segs else ""
        if chomp == "-":
            return literal.rstrip("\n"), k
        if chomp == "+":
            return literal, k
        stripped = literal.rstrip("\n")
        return (stripped + "\n") if stripped else "", k

    content_segs = segs[lead_empty : len(segs) - trail_empty]
    pieces: list[str] = ["\n" * lead_empty]
    prev_more = False
    pending_blanks = 0
    started = False
    for s in content_segs:
        if s == "":
            pending_blanks += 1
            continue
        more = s.startswith(" ")
        if started:
            if pending_blanks:
                if prev_more or more:
                    pieces.append("\n" * (pending_blanks + 1))
                else:
                    pieces.append("\n" * pending_blanks)
            else:
                pieces.append("\n" if (prev_more or more) else " ")
        pieces.append(s)
        started = True
        prev_more = more
        pending_blanks = 0
    content = "".join(pieces)

    if chomp == "-":
        return content, k
    if chomp == "+":
        return content + "\n" * (trail_empty + 1), k
    return content + "\n", k


def _plain_value_with_continuation(work: list[str], line_idx: int, indent: int, raw_val: str, next_i: int) -> tuple[object, int]:
    clean_val = _strip_comment(raw_val)
    val = parse_scalar(clean_val)
    # 仅普通未加引号、非 flow 的字符串标量允许多行续行折叠
    if not isinstance(val, str) or clean_val.startswith(("'", '"', "[", "{", "|", ">")):
        return val, next_i

    parts = [val] if val else []
    k = next_i
    while k < len(work):
        ln = work[k]
        if not ln.strip():
            # 纯量续行中允许空行段落，但为避免吞掉后续结构只在后续紧跟更深缩进文本时吸收
            nk = _next_sig(work, k, 2)
            if nk < len(work) and _indent_of(work[nk]) > indent:
                # 追加段落换行
                blanks = sum(1 for x in work[k:nk] if not x.strip())
                parts.append("\n" * blanks + _strip_comment(work[nk].strip()))
                k = nk + 1
                continue
            break
        ind = _indent_of(ln)
        if ind <= indent:
            break
        t = _strip_comment(ln.strip())
        if not t or t.startswith("- ") or _split_kv(t) is not None:
            break
        parts.append(" " + t)
        k += 1
    return "".join(parts) if parts else val, k


def _flow_depth_delta(s: str) -> int:
    quote, depth, i = None, 0, 0
    while i < len(s):
        ch = s[i]
        if quote == '"':
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                quote = None
        elif quote == "'":
            if ch == "'":
                quote = None
        else:
            if ch in ('"', "'"):
                quote = ch
            elif ch in "[{":
                depth += 1
            elif ch in "]}":
                depth -= 1
        i += 1
    return depth


def _collect_flow(work: list[str], line_idx: int, val_str: str) -> tuple[str, int]:
    """若 flow list/map 跨行，拼接后续行直到括号闭合。"""
    clean = _strip_comment(val_str)
    if not clean or clean[0] not in "[{":
        return clean, line_idx + 1
    depth = _flow_depth_delta(clean)
    parts = [clean]
    k = line_idx + 1
    while depth > 0 and k < len(work):
        nxt = _strip_comment(work[k])
        if nxt:
            parts.append(nxt)
            depth += _flow_depth_delta(nxt)
        k += 1
    return " ".join(parts), k


def _collect_indented_flow(work: list[str], start_idx: int) -> tuple[object, int]:
    """从 start_idx 行起拼接跨行 flow 集合（YAML 允许在 key: 后换行缩进写 flow 块）。"""
    parts: list[str] = []
    depth = 0
    kk = start_idx
    while kk < len(work):
        seg = _strip_comment(work[kk])
        if seg:
            parts.append(seg)
            depth += _flow_depth_delta(seg)
        kk += 1
        if parts and depth <= 0:
            break
    return parse_scalar(" ".join(parts)), kk


def _parse_plain_block_lines(work: list[str], start: int, parent_indent: int) -> tuple[str, int]:
    """解析 key: 后换行缩进书写的普通多行纯量文本（无 ': ' 结构行）。"""
    paras: list[str] = []
    k = start
    cur_lines: list[str] = []
    blanks_before = 0
    while k < len(work):
        ln = work[k]
        if not ln.strip():
            blanks_before += 1
            k += 1
            continue
        ind = _indent_of(ln)
        if ind <= parent_indent:
            break
        t = _strip_comment(ln.strip())
        if not t or t.startswith("- ") or _split_kv(t) is not None:
            break
        if cur_lines and blanks_before > 0:
            paras.append(" ".join(cur_lines))
            # 用哨兵记录段落间空行数
            paras.append("\x00" * blanks_before)
            cur_lines = []
        blanks_before = 0
        cur_lines.append(t)
        k += 1
    if cur_lines:
        paras.append(" ".join(cur_lines))
    # 组装段落：相邻段落之间若有 b 个空行，YAML 纯量折叠产生 b 个换行
    out: list[str] = []
    pending_sep: str | None = None
    for p in paras:
        if p.startswith("\x00"):
            b = len(p)
            pending_sep = "\n" * max(1, b) if b == 1 else "\n" * b
            # YAML plain 单空行产生一个换行：b 个空行 = b+1 个物理换行折叠为 b 个换行
            pending_sep = "\n" * b
        else:
            if out:
                out.append(pending_sep if pending_sep is not None else " ")
            out.append(p)
            pending_sep = None
    # 未遇到非空段的尾部空行不计入纯量内容
    consumed = k
    return "".join(out), (consumed if cur_lines or paras else start)


def _parse_map_block(work: list[str], start: int, indent: int, line_offset: int) -> tuple[dict, int]:
    fields: dict = {}
    k = start
    while True:
        k2 = _next_sig(work, k, line_offset)
        if k2 >= len(work):
            return fields, k2
        ind = _indent_of(work[k2])
        if ind < indent:
            return fields, k2
        if ind > indent:
            raise FrontmatterError(f"意外缩进 L{k2 + line_offset}：{work[k2].strip()}")
        raw_body = work[k2][indent:]
        if raw_body == "-" or raw_body.startswith("- "):
            raise FrontmatterError(f"映射块中混入序列项 L{k2 + line_offset}")

        clean = _strip_comment(raw_body)
        kv = _split_kv(clean)
        if kv is None:
            raise FrontmatterError(f"缺少冒号分隔符 L{k2 + line_offset}：{raw_body.strip()}")
        key_raw, val_str = kv
        flow_joined = None
        flow_next = None
        if val_str.startswith(("[", "{")):
            flow_joined, flow_next = _collect_flow(work, k2, val_str)
            val_str = flow_joined
        key = str(parse_scalar(key_raw)) if key_raw.startswith(("'", '"')) else key_raw
        if not key:
            raise FrontmatterError(f"空键名 L{k2 + line_offset}")
        if key in fields:
            raise FrontmatterError(f"重复键：{key}（L{k2 + line_offset}）")

        bm = re.fullmatch(r"([|>])([+-]?)(\d?)", val_str)
        if bm:
            val, k = _parse_block_scalar(work, k2 + 1, indent, bm.group(1), bm.group(2), bm.group(3))
        elif val_str == "":
            nk = _next_sig(work, k2 + 1, line_offset)
            if nk < len(work) and _indent_of(work[nk]) > indent:
                first_clean = _strip_comment(work[nk].strip())
                if first_clean.startswith(("[", "{")):
                    val, k = _collect_indented_flow(work, nk)
                elif first_clean.startswith("- ") or first_clean == "-" or _split_kv(first_clean) is not None:
                    val, k = _parse_any_block(work, k2 + 1, _indent_of(work[nk]), line_offset)
                else:
                    # 头行为空、后续缩进普通文本：YAML 多行纯量
                    val, k = _parse_plain_block_lines(work, nk, indent)
            else:
                val, k = None, k2 + 1
        else:
            if flow_next is not None:
                val, k = parse_scalar(val_str), flow_next
            else:
                # YAML 纯量行内不允许出现未加引号的 ': '（会导致宿主解析 YAML 失败、字段全部丢弃）
                if not val_str.startswith(("'", '"', "[", "{")) and _split_kv(val_str) is not None:
                    raise FrontmatterError(f"纯量值内含未加引号的 ': ' L{k2 + line_offset}（请加引号或用 |/> 块标量）：{val_str[:60]}")
                val, k = _plain_value_with_continuation(work, k2, indent, val_str, k2 + 1)
        fields[key] = val


def _parse_seq_block(work: list[str], start: int, indent: int, line_offset: int) -> tuple[list, int]:
    items: list = []
    k = start
    while True:
        k2 = _next_sig(work, k, line_offset)
        if k2 >= len(work):
            return items, k2
        ind = _indent_of(work[k2])
        if ind < indent:
            return items, k2
        if ind > indent:
            raise FrontmatterError(f"序列项意外缩进 L{k2 + line_offset}：{work[k2].strip()}")
        t = _strip_comment(work[k2][indent:])
        if not (t == "-" or t.startswith("- ")):
            return items, k2
        rest = t[1:].lstrip(" ")
        if not rest:
            nk = _next_sig(work, k2 + 1, line_offset)
            if nk < len(work) and _indent_of(work[nk]) > indent:
                val, k = _parse_any_block(work, k2 + 1, _indent_of(work[nk]), line_offset)
            else:
                val, k = None, k2 + 1
        elif not rest.startswith(("[", "{", "'", '"', "|", ">")) and _split_kv(rest) is not None:
            key_col = len(work[k2]) - len(rest)
            work[k2] = " " * key_col + rest
            val, k = _parse_map_block(work, k2, key_col, line_offset)
        else:
            bm = re.fullmatch(r"([|>])([+-]?)(\d?)", rest)
            if bm:
                val, k = _parse_block_scalar(work, k2 + 1, indent, bm.group(1), bm.group(2), bm.group(3))
            else:
                val, k = _plain_value_with_continuation(work, k2, indent, rest, k2 + 1)
        items.append(val)


def _parse_any_block(work: list[str], start: int, indent: int, line_offset: int):
    j = _next_sig(work, start, line_offset)
    if j >= len(work):
        return None, start
    t = work[j][indent:]
    if t == "-" or t.startswith("- "):
        return _parse_seq_block(work, j, indent, line_offset)
    return _parse_map_block(work, j, indent, line_offset)


def parse_frontmatter(text: str) -> dict:
    """返回 {fields, order, closed, body_start_line, body}。"""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text.startswith("\ufeff"):
        raise FrontmatterError("文件含 UTF-8 BOM，导致首行不是 ---（部分宿主拒绝识别）")
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("首行不是 ---，缺少 YAML frontmatter")

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            end_idx = i
            break
    if end_idx is None:
        raise FrontmatterError("frontmatter 未闭合（缺少结束的 --- 行）")

    work = list(lines[1:end_idx])
    # line_offset：work[0] 对应原文档第 2 行，即索引+2
    first = _next_sig(work, 0, 2)
    if first >= len(work):
        fields = {}
    else:
        fields, end_pos = _parse_map_block(work, 0, _indent_of(work[first]), 2)
        if end_pos < len(work):
            leftover = _next_sig(work, end_pos, 2)
            if leftover < len(work):
                raise FrontmatterError(f"frontmatter 存在未归属内容 L{leftover + 2}：{work[leftover].strip()}")

    return {
        "fields": fields,
        "order": list(fields.keys()),
        "closed": True,
        "body_start_line": end_idx + 1,
        "body": "\n".join(lines[end_idx + 1 :]),
    }


def split_markdown(text: str) -> tuple[str, str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("缺少 frontmatter")
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            return "\n".join(lines[: i + 1]), "\n".join(lines[i + 1 :])
    raise FrontmatterError("frontmatter 未闭合")
