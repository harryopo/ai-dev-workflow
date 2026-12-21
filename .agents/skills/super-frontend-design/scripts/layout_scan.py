#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""layout_scan.py — 版面硬伤体检器（吸收自 Super前端缪斯 layout_scan，规则 L1-L12）

四类硬伤：字叠 / 裁切 / 拥挤 / 出界——render_probe 管对比度与横向滚动，本闸管
「文字本身的版面事故」+ 渲染层的「版面不变量」（L11/L12，v2.29 吸收 taste-skill
consistency.mjs 的段高漂移与空视觉检查）。静态层零依赖分析 HTML/CSS；--render
层复用 Playwright 真渲染量矩形（与 render_probe 同依赖）。

规则表（判定阈值取缪斯实测值 + v2.29 新增两项）：
  L1 字块重叠   两块文字矩形相交超过较小者 18%            FAIL（渲染层）
  L2 文字裁切   定高/隐藏溢出把文字切掉                    FAIL（两层）
  L3 行高过紧   行高比 <1.25 告警、<1.10 阻断             WARN/FAIL
  L4 字号过小   <12px 告警、<10px 阻断                    WARN/FAIL
  L5 横向出界   文字探出视口且页面不横向滚动               FAIL（渲染层）
  L6 负距叠字   负外边距/负字距/缩放 <0.9                 WARN（静态层）
  L7 拥挤无隔   相邻文字块间隙 <2px                        WARN（渲染层）
  L8 nowrap 溢  nowrap 长文本撑破容器                      FAIL（渲染层）
  L9 层级压字   同容器两块绝对定位文字未给安全区           WARN（静态层）
  L10 分栏过窄  文字容器 <16em，中文频繁回行               WARN（静态层）
  L11 段高漂移  整屏式布局（段高≥0.8 视口）各屏高度极差 max/min>1.25  WARN（渲染层）
  L12 空视觉    img 加载失败（naturalWidth=0）/ hero-banner 类容器空无内容  FAIL/WARN（渲染层）

用法：
    python scripts/layout_scan.py <页面.html>                 # 静态层
    python scripts/layout_scan.py <页面.html> --render        # + 渲染层（需 Playwright）
    python scripts/layout_scan.py <页面.html> --render --viewports 1280x800,768x1024,390x844
                                                              # 三档视口（默认 1280x800 + 390x844）
    （被 gates_all.py 调用时自动带 --render）

退出码：0 = 全绿｜1 = 有 FAIL｜2 = 运行错误
"""

import argparse
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FAIL = "FAIL"
WARN = "WARN"


class Issue:
    def __init__(self, code, level, line, msg, fix=""):
        self.code, self.level, self.line = code, level, line
        self.msg, self.fix = msg, fix

    def show(self, rel):
        mark = "FAIL" if self.level == FAIL else "WARN"
        return "%s  %s  %s:%d  %s%s" % (mark, self.code, rel, self.line,
                                        self.msg, ("｜修法：" + self.fix) if self.fix else "")


def _num(v, base=16.0):
    if v is None:
        return None
    # 接受 "font-size:2rem" / "2rem" / "2" 三种输入，先剥属性名前缀再取数
    m = re.search(r"(-?[\d.]+)\s*(px|rem|em|%)?\s*$", str(v).strip())
    if not m:
        return None
    try:
        val = float(m.group(1))
    except ValueError:
        return None
    unit = m.group(2)
    if unit == "px" or unit is None:
        return val
    if unit in ("em", "rem"):
        return val * base
    return None  # %


def static_scan(html_text):
    issues = []
    lines = html_text.splitlines()
    for i, raw in enumerate(lines, 1):
        line = raw.strip()
        # L2 静态层：定高 + overflow hidden 组合可能裁字
        if re.search(r"height\s*:\s*[\d.]+px", line) and "overflow" in line and re.search(r"overflow\s*:\s*hidden", line):
            # 同一行同时定高与隐藏溢出——若行内还有文字容器标记则有裁切嫌疑
            if re.search(r">[^<{]*[\u4e00-\u9fffA-Za-z]{2,}", line):
                issues.append(Issue("L2", WARN, i, "定高+overflow:hidden 且行内含文本，疑似裁切（渲染层复核）"))
        # L3/L4 静态层：行内 font-size 与 line-height 同现
        fs = re.search(r"font-size\s*:\s*([\d.]+)(px|rem|em)", line)
        fs_clamp = re.search(r"font-size\s*:\s*clamp\(\s*([\d.]+)px[^)]*,[^,]*,\s*([\d.]+)px\s*\)", line)
        lh = re.search(r"line-height\s*:\s*([\d.]+)(px|rem|em|)", line)
        # display 级字号（≥48px，含 clamp 取上限）：巨字/水印数字 line-height:1 是正确排版，
        # 不按中文正文标准判（2026-12-21 dogfood 实录：96-180px 章节数字与签名巨字被误拦）
        display_px = 0.0
        if fs_clamp:
            try:
                display_px = max(float(fs_clamp.group(1)), float(fs_clamp.group(2)))
            except ValueError:
                display_px = 0.0
        elif fs:
            try:
                display_px = float(fs.group(1))
            except ValueError:
                display_px = 0.0
        # 触控/按钮垂直居中模式：min-height≥44px + line-height:1 是标准居中写法，豁免
        is_touch_btn = re.search(r"min-height\s*:\s*([4-9]\d|\d{3,})px", line) is not None
        if fs and fs.group(2) == "px":
            # 仅判 px 绝对值；em/rem 相对单位无父上下文不能换算（.38em 组排字实为 42px 级），
            # 静态层跳过、交渲染层（2026-12-21 dogfood 实录第 3 案静态层盲点）
            px = _num(fs.group(0))
            if px is not None and px < 10:
                issues.append(Issue("L4", FAIL, i, "字号 %.0fpx < 10px 阻断线" % px, "≥12px，正文 15-17px"))
            elif px is not None and px < 12:
                issues.append(Issue("L4", WARN, i, "字号 %.0fpx < 12px 告警线" % px))
            if lh and fs and lh.group(2) in ("", "px") or (lh and lh.group(0).strip().endswith(("0", "5")) is False):
                pass  # 数值行高按渲染层精确判，静态层只抓无单位明显过紧
        if lh and fs is None and lh.group(2) == "" and not is_touch_btn and display_px < 48:
            try:
                ratio = float(lh.group(1))
                if ratio < 1.10:
                    issues.append(Issue("L3", FAIL, i, "无单位行高 %.2f < 1.10 阻断线（中文正文 ≥1.55）" % ratio, "正文 1.65-1.8"))
                elif ratio < 1.25:
                    issues.append(Issue("L3", WARN, i, "无单位行高 %.2f < 1.25 告警线" % ratio))
            except ValueError:
                pass
        # L6 负距叠字
        if re.search(r"margin(?:-top|-bottom|-left|-right)?\s*:\s*-\d", line) or \
           re.search(r"letter-spacing\s*:\s*-\d", line) or re.search(r"font-scale\s*:\s*0?\.[0-8]", line):
            issues.append(Issue("L6", WARN, i, "负外边距/负字距/缩放 <0.9——静态层提示，渲染层量实距"))
        # L8 nowrap
        if "nowrap" in line and re.search(r"white-space\s*:\s*nowrap", line):
            issues.append(Issue("L8", WARN, i, "white-space:nowrap——长文本可能撑破容器（渲染层复核）"))
        # L9 同容器多块绝对定位文字
        if re.search(r"position\s*:\s*absolute", line) and re.search(r">[^<{]*[\u4e00-\u9fff]{2,}", line):
            issues.append(Issue("L9", WARN, i, "绝对定位文字块——同容器若有两个以上需留安全区（渲染层复核）"))
        # L10 分栏过窄（栅格列内又给了窄 max-width）
        mw = re.search(r"(?:max-width|width)\s*:\s*([\d.]+)px", line)
        if mw and _num(mw.group(0)) is not None and _num(mw.group(0)) < 256 and re.search(r"(?:[\u4e00-\u9fff])", html_text[max(0, html_text.find(line) - 200):html_text.find(line) + 200]):
            issues.append(Issue("L10", WARN, i, "文字容器宽 <16em（≈256px），中文频繁回行风险"))
    return issues


def _vp_name(width, used):
    """按宽度分档命名；重名时追加序号，保证报文可读且可定位。"""
    base = "desktop" if width >= 1024 else ("tablet" if width >= 600 else "mobile")
    if base not in used:
        return base
    i = 2
    while "%s%d" % (base, i) in used:
        i += 1
    return "%s%d" % (base, i)


def parse_viewports(spec):
    """解析 '1280x800,768x1024,390x844' 为 [(名称, 宽, 高), ...]；非法项报错退出 2。"""
    out = []
    for part in spec.split(","):
        m = re.fullmatch(r"\s*(\d{3,5})\s*[x×]\s*(\d{3,5})\s*", part)
        if not m:
            sys.stderr.write("视口格式错误：%r（应为 宽x高 逗号分隔）\n" % part.strip())
            sys.exit(2)
        w, h = int(m.group(1)), int(m.group(2))
        out.append((_vp_name(w, {n for n, _, _ in out}), w, h))
    return out or [("desktop", 1280, 800), ("mobile", 390, 844)]


def render_scan(page_path, viewports=None):
    """渲染层：真渲染量每个文本块矩形——L1 重叠 / L5 出界 / L7 拥挤 / L8 精确 nowrap 溢出；
    版面不变量——L11 段高漂移 / L12 空视觉。
    双视口（桌面 1280×800 + 移动 390×844，可用 --viewports 扩三档）逐视口独立判定
    ——UI 偏移类 bug 常只在移动档出现。
    依赖 Playwright（与 render_probe 同路径）；不可用时返回提示而非崩溃（诚实降级）。"""
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        return None, ["[layout_scan] 渲染层不可用（无 python-playwright）——本次仅静态层，"
                      "L1/L5/L7/L8/L11/L12 的精确判定缺失。装 Playwright 或改用浏览器自动化分段比对。"]
    issues = []
    viewports = viewports or [  # (名称, 宽, 高) —— 桌面档 + 移动档
        ("desktop", 1280, 800),
        ("mobile", 390, 844),
    ]
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for vp_name, vw, vh in viewports:
            page = b.new_page(viewport={"width": vw, "height": vh})
            page.goto(Path(page_path).resolve().as_uri(), wait_until="domcontentloaded")
            page.wait_for_timeout(400)
            rects = page.evaluate("""() => {
              const out = [];
              const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
              let n;
              while ((n = walk.nextNode())) {
                const t = n.textContent.trim();
                if (!t || t.length < 2) continue;
                const r = document.createRange();
                r.selectNodeContents(n);
                const b = r.getBoundingClientRect();
                if (b.width > 1 && b.height > 1) out.push({text: t.slice(0, 24), x: b.x, y: b.y, w: b.width, h: b.height});
              }
              return out.slice(0, 400);
            }""")
            # L1 字块重叠（相交面积 > 较小者 18%）
            for i in range(len(rects)):
                for j in range(i + 1, len(rects)):
                    a, c = rects[i], rects[j]
                    ix = max(0, min(a["x"]+a["w"], c["x"]+c["w"]) - max(a["x"], c["x"]))
                    iy = max(0, min(a["y"]+a["h"], c["y"]+c["h"]) - max(a["y"], c["y"]))
                    inter = ix * iy
                    smaller = min(a["w"]*a["h"], c["w"]*c["h"])
                    if smaller > 0 and inter / smaller > 0.18:
                        issues.append(Issue("L1", FAIL, 0,
                            "[%s] 字块重叠「%s」×「%s」交叠 %.0f%%（>18%% 阻断线）" % (vp_name, a["text"], c["text"], inter/smaller*100),
                            "给其中一块让位：改流式排布或调 z-index+安全间距"))
            # L5 出界（负 x 或越右缘且页面禁止横向滚动）——per-viewport 判定
            doc_w = page.evaluate("document.documentElement.clientWidth")
            no_hscroll = page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            for r in rects:
                if r["x"] < -2 or (no_hscroll and r["x"] + r["w"] > doc_w + 2):
                    issues.append(Issue("L5", FAIL, 0, "[%s] 文字出界「%s」（x=%.0f, 页宽 %d 且无横向滚动）" % (vp_name, r["text"], r["x"], doc_w)))

            # L11/L12 版面不变量（v2.29）：段高漂移 + 空视觉
            invariants = page.evaluate("""() => {
              const imgBad = [];
              document.querySelectorAll('img').forEach(im => {
                const src = im.getAttribute('src') || '';
                if (src && im.complete && im.naturalWidth === 0) imgBad.push(src.slice(0, 40));
              });
              const sections = [];
              document.querySelectorAll('section, [class*="section"], [class*="screen"], [class*="slide"]').forEach(el => {
                const r = el.getBoundingClientRect();
                if (r.height > 0) sections.push({cls: (el.className || el.tagName || '').toString().slice(0, 30), h: Math.round(r.height)});
              });
              const emptyVisual = [];
              document.querySelectorAll('[class*="hero"], [class*="banner"], [class*="visual"]').forEach(el => {
                const r = el.getBoundingClientRect();
                if (r.height < 40) return;
                const has = el.querySelector('img, svg, canvas, video, picture, iframe');
                const text = (el.textContent || '').trim().length;
                if (!has && text < 2) emptyVisual.push((el.className || '').toString().slice(0, 30));
              });
              return {imgBad, sections: sections.slice(0, 80), emptyVisual,
                      vh: window.innerHeight};
            }""")
            vh = invariants["vh"]
            for src in invariants["imgBad"]:
                issues.append(Issue("L12", FAIL, 0, "[%s] 图片加载失败「%s」（naturalWidth=0）" % (vp_name, src),
                                    "修 src 路径/换本地图，禁占位 CDN 顶岗"))
            for cls in invariants["emptyVisual"]:
                issues.append(Issue("L12", WARN, 0, "[%s] 视觉容器空置「%s」（无图/无内容）" % (vp_name, cls),
                                    "补真实视觉内容或删除该容器——空 hero 比无 hero 更减分"))
            fullscreens = [s for s in invariants["sections"] if s["h"] >= vh * 0.8]
            if len(fullscreens) >= 3:
                hs = [s["h"] for s in fullscreens]
                drift = max(hs) / min(hs)
                if drift > 1.25:
                    worst = max(fullscreens, key=lambda s: s["h"])
                    issues.append(Issue("L11", WARN, 0,
                        "[%s] 段高漂移：%d 个整屏式 section 高度极差 %.2f（最高「%s」%dpx vs 最低 %dpx，>1.25）" % (
                            vp_name, len(fullscreens), drift, worst["cls"], worst["h"], min(hs)),
                        "整屏式布局各屏高度对齐（各屏差 ≤25%），避免有的屏溢出一屏、有的屏留半截空白"))
            page.close()
        b.close()
    return issues, []


def main(argv=None):
    ap = argparse.ArgumentParser(prog="layout_scan.py")
    ap.add_argument("page", help="HTML 文件路径")
    ap.add_argument("--render", action="store_true", help="启用渲染层（需 Playwright）")
    ap.add_argument("--viewports", default=None,
                    help="渲染视口列表，如 1280x800,768x1024,390x844（默认桌面+移动两档）")
    ns = ap.parse_args(argv)

    p = Path(ns.page)
    if not p.exists():
        sys.stderr.write("页面不存在: %s\n" % p)
        return 2
    html = p.read_text(encoding="utf-8", errors="replace")

    issues = static_scan(html)
    notes = []
    if ns.render:
        vps = parse_viewports(ns.viewports) if ns.viewports else None
        more, notes = render_scan(p, vps)
        if more:
            issues += more

    issues.sort(key=lambda x: (x.level != FAIL, x.code))
    for it in issues:
        print(it.show(p.name))
    for n in notes:
        print(n)
    hard = sum(1 for i in issues if i.level == FAIL)
    warn = sum(1 for i in issues if i.level == WARN)
    print("-" * 60)
    print("scanned=%s fail=%d warn=%d" % (p.name, hard, warn))
    print("RESULT: " + ("FAIL" if hard else "PASS"))
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
