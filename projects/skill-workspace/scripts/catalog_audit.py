#!/usr/bin/env python3
"""本地技能库规模与路由冲突体检（纯 Python 标准库，只读，零模型 token 消耗）。

背景依据：
- Lost in Implicit Routing（arXiv:2610.18522）：干扰技能到 1,000 个时隐式加载召回从 73.6% 跌到 27.4%，
  无关 description 的语义干扰是主因；显式预选明显优于纯隐式选择。
- OpenAI Codex 官方文档：同名 name 的技能不会合并，两个都会出现在选择器中。
- Claude Code 官方文档：保留名 synced、anthropic-skills（含 anthropic-skills: 前缀）不加载；支持软链接目录并去重。

用法：
  python catalog_audit.py --dir ~/.agents/skills --dir ~/.claude/skills
  python catalog_audit.py --dir <技能父目录> --json
  python catalog_audit.py --dir <技能父目录> --out report.md --fail-on-collision

说明：
- --dir 指向 skills 父目录（只扫描其直接子目录中的 SKILL.md，避免把 subskills 内部模块重复计数）。
- 物理路径解析（Path.resolve()）相同的条目合并为同一记录并列出挂载别名，绝不把 Junction 当两份副本。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _skill_common import (
    SkillError,
    atomic_write_text,
    estimate_tokens,
    is_reparse_point,
    parse_frontmatter,
    read_text_lenient,
)

RESERVED_NAMES = {"synced", "anthropic-skills"}
LATIN_STOPWORDS = {
    "skill", "skills", "the", "and", "for", "with", "when", "use", "used", "using", "that", "this",
    "from", "into", "your", "you", "are", "not", "can", "all", "any", "also", "such", "more", "most",
    "agent", "agents", "tool", "tools", "user", "users", "help", "helps", "support", "supports",
    "create", "make", "based", "other", "only", "will", "work", "files", "file", "data",
}
CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")
LATIN_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+#._-]{2,}")
HOMOGLYPH_MAP = str.maketrans({
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0445": "x", "\u0456": "i",
    "\u03bf": "o", "\u0391": "A", "\u0392": "B", "\u0395": "E", "\u039a": "K", "\u039c": "M",
    "\uff11": "1", "\uff0d": "-",
})


def _configure_utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def levenshtein_leq(a: str, b: str, max_d: int) -> int:
    """带早停的编辑距离，返回 min(实际距离, max_d+1)。"""
    if abs(len(a) - len(b)) > max_d:
        return max_d + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        row_min = i
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            v = min(cur[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost)
            cur.append(v)
            if v < row_min:
                row_min = v
        if row_min > max_d:
            return max_d + 1
        prev = cur
    return prev[-1]


def features_of(text: str) -> set[str]:
    feats: set[str] = set()
    low = text.lower()
    for m in LATIN_TOKEN_RE.finditer(low):
        tok = m.group(0).strip("._-")
        if len(tok) >= 3 and tok not in LATIN_STOPWORDS:
            feats.add("w:" + tok)
    for m in CJK_RUN_RE.finditer(text):
        run = m.group(0)
        if len(run) == 1:
            feats.add("c:" + run)
        else:
            for i in range(len(run) - 1):
                bg = run[i : i + 2]
                if bg not in ("技能", "使用", "用户", "一个", "可以", "进行", "相关", "支持"):
                    feats.add("c:" + bg)
    return feats


def scan_catalog(dirs: list[Path]) -> tuple[list[dict], list[dict]]:
    """返回 (物理技能记录列表, 目录级告警)。同一 resolve() 物理目录只算一个记录。"""
    by_physical: dict[str, dict] = {}
    dir_warnings: list[dict] = []

    for root in dirs:
        expanded = root.expanduser()
        if not expanded.is_dir():
            dir_warnings.append({"type": "missing_dir", "dir": str(root), "msg": f"目录不存在：{root}（已跳过，未做创建）"})
            continue
        real_root = expanded.resolve()
        for entry in sorted(real_root.iterdir()):
            if not entry.is_dir() and not is_reparse_point(entry):
                continue
            skill_md = entry / "SKILL.md"
            if not skill_md.is_file():
                continue
            try:
                physical = entry.resolve()
            except OSError as exc:
                dir_warnings.append({"type": "resolve_failed", "dir": str(entry), "msg": f"路径解析失败：{exc}"})
                continue
            key = str(physical)
            if key in by_physical:
                rec = by_physical[key]
                alias = str(entry)
                if alias != str(physical) and alias not in rec["entry_aliases"]:
                    rec["entry_aliases"].append(alias)
                continue

            text = read_text_lenient(skill_md)
            errors: list[str] = []
            fields: dict = {}
            try:
                fields = parse_frontmatter(text)["fields"]
            except SkillError as exc:
                errors.append(str(exc))

            raw_name = fields.get("name")
            name = raw_name.strip() if isinstance(raw_name, str) and raw_name.strip() else entry.name
            desc = fields.get("description") if isinstance(fields.get("description"), str) else ""
            when_use = fields.get("when_to_use") if isinstance(fields.get("when_to_use"), str) else ""

            rec = {
                "physical_path": key,
                "folder_name": physical.name,
                "entry_names": sorted({physical.name, entry.name}),
                "entry_aliases": [],
                "name": name,
                "name_from_fm": isinstance(raw_name, str) and bool(raw_name.strip()),
                "description": desc,
                "when_to_use": when_use,
                "desc_chars": len(desc),
                "listing_chars": len(desc) + len(when_use),
                "desc_est_tokens": estimate_tokens(desc),
                "frontmatter_errors": errors,
            }
            by_physical[key] = rec

    return sorted(by_physical.values(), key=lambda r: (r["name"].lower(), r["physical_path"])), dir_warnings


def analyze(records: list[dict], overlap_threshold: float, max_overlap_pairs: int) -> dict:
    by_name: dict[str, list[dict]] = defaultdict(list)
    by_content: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        by_name[r["name"].lower()].append(r)
        # 内容签名：name+description 规范化（识别不同目录下的完全重复副本）
        sig = f"{r['name'].strip().lower()}\n{r['description'].strip()}"
        r["_sig"] = sig
        by_content[sig].append(r)

    name_collisions = []
    for low_name, group in sorted(by_name.items()):
        if len(group) > 1:
            name_collisions.append({
                "name": group[0]["name"],
                "count": len(group),
                "paths": [r["physical_path"] for r in group],
                "note": "同名技能分属不同物理目录：Codex 不会合并而会同时出现；Claude Code 等宿主会发生命令遮蔽/歧义",
            })

    duplicate_copies = []
    for _sig, group in by_content.items():
        if len(group) > 1 and len({r["name"].lower() for r in group}) == 1:
            # 若仅因解析失败无 description 导致碰巧都为空，跳过纯空描述判定（仅当名字目录也相同时仍报告）
            duplicate_copies.append({
                "name": group[0]["name"],
                "count": len(group),
                "paths": [r["physical_path"] for r in group],
                "note": "name 与 description 完全相同但位于不同物理目录：更新时容易漂移，建议保留单一真值源，其余用软链接或卸载",
            })

    invalid = []
    reserved = []
    non_ascii_confusable = []
    overlong_listing = []
    for r in records:
        if r["frontmatter_errors"]:
            invalid.append({"name": r["name"], "path": r["physical_path"], "errors": r["frontmatter_errors"]})
        low = r["name"].lower()
        if low in RESERVED_NAMES or low.startswith("anthropic-skills:"):
            reserved.append({"name": r["name"], "path": r["physical_path"], "reason": "Claude Code 保留名，不会被加载"})
        # 检查西里尔/希腊形近字符混入拉丁名
        confusables = [ch for ch in r["name"] if ord(ch) > 127 and ch.translate(HOMOGLYPH_MAP) != ch]
        if confusables:
            non_ascii_confusable.append({
                "name": r["name"], "path": r["physical_path"],
                "chars": confusables, "looks_like": r["name"].translate(HOMOGLYPH_MAP),
            })
        if r["listing_chars"] > 1536:
            overlong_listing.append({"name": r["name"], "path": r["physical_path"], "listing_chars": r["listing_chars"]})

    # 近似拼写检测（基于规范化后的 name，检测 l/1、单字符增删与换位）
    near_names = []
    canon = {}
    for r in records:
        c = r["name"].lower().translate(HOMOGLYPH_MAP).replace("1", "l").replace("0", "o")
        canon.setdefault(c, []).append(r)
    norm_names = sorted(canon.keys(), key=lambda s: (-len(s), s))
    seen_pair = set()
    for i, a in enumerate(norm_names):
        la = len(a)
        if la < 4:
            continue
        max_d = 1 if la < 8 else 2
        for b in norm_names[i + 1 :]:
            if abs(la - len(b)) > max_d:
                continue
            d = levenshtein_leq(a, b, max_d)
            # 只差 1 个分隔连字符通常属于刻意命名（如 xxx-helper 与 xxx-helpers），标注为低优先候选
            if d <= max_d:
                pair_key = (a, b)
                if pair_key in seen_pair:
                    continue
                seen_pair.add(pair_key)
                near_names.append({
                    "name_a": canon[a][0]["name"],
                    "name_b": canon[b][0]["name"],
                    "edit_distance": d,
                    "canonical_equal": a == b,
                    "note": "若仅差词尾 s 或连字符多为正常命名；若仅差 1 个字母/数字且功能不同，需警惕拼写欺骗或误触",
                })

    # 描述重叠候选：用文档频率过滤高频通用词，避免“所有 skill 都像彼此”
    df: Counter = Counter()
    feat_sets: dict[int, set[str]] = {}
    for idx, r in enumerate(records):
        fs = features_of(r["description"])
        feat_sets[idx] = fs
        for f in fs:
            df[f] += 1
    n_docs = max(1, len(records))
    max_df = max(5, int(n_docs * 0.35))
    filtered = {idx: {f for f in fs if df[f] <= max_df} for idx, fs in feat_sets.items()}

    overlaps = []
    for i in range(len(records)):
        fa = filtered[i]
        if len(fa) < 5:
            continue
        for j in range(i + 1, len(records)):
            fb = filtered[j]
            if len(fb) < 5:
                continue
            union = len(fa | fb)
            inter = len(fa & fb)
            if not union:
                continue
            score = inter / union
            if score >= overlap_threshold:
                overlaps.append({
                    "name_a": records[i]["name"],
                    "name_b": records[j]["name"],
                    "path_a": records[i]["physical_path"],
                    "path_b": records[j]["physical_path"],
                    "jaccard": round(score, 3),
                    "same_name": records[i]["name"].lower() == records[j]["name"].lower(),
                })
    overlaps.sort(key=lambda x: -x["jaccard"])
    total_overlap_found = len(overlaps)
    overlaps = overlaps[:max_overlap_pairs]

    total_desc_chars = sum(r["desc_chars"] for r in records)
    total_desc_tokens = sum(r["desc_est_tokens"] for r in records)
    total_listing_chars = sum(r["listing_chars"] for r in records)

    budget = {
        "skill_count": len(records),
        "total_desc_chars": total_desc_chars,
        "total_listing_chars": total_listing_chars,
        "total_desc_est_tokens": total_desc_tokens,
        "codex_8000_char_fallback_exceeded": total_listing_chars > 8000,
        "claude_200k_1pct_est_tokens_exceeded": total_desc_tokens > 2000,
        "note": (
            "Codex 初始列表预算约为上下文窗口 2%（上下文未知时回退 8,000 字符），超预算会先缩短 description 甚至省略部分技能；"
            "Claude Code 默认列表预算约为上下文 1%，单技能 description+when_to_use 截断线 1,536 字符。"
            "token 为纯本地启发式估算，非宿主真实分词值。"
        ),
    }

    for r in records:
        r.pop("_sig", None)

    return {
        "summary": {
            "physical_skill_count": len(records),
            "name_collision_groups": len(name_collisions),
            "duplicate_copy_groups": len(duplicate_copies),
            "invalid_frontmatter_count": len(invalid),
            "reserved_name_count": len(reserved),
            "homoglyph_confusable_count": len(non_ascii_confusable),
            "near_name_pair_count": len(near_names),
            "overlong_listing_count": len(overlong_listing),
            "description_overlap_pairs_total": total_overlap_found,
            "description_overlap_pairs_shown": len(overlaps),
        },
        "budget": budget,
        "name_collisions": name_collisions,
        "duplicate_copies": duplicate_copies,
        "invalid_frontmatter": invalid,
        "reserved_names": reserved,
        "homoglyph_confusable": non_ascii_confusable,
        "near_name_pairs": near_names[:50],
        "overlong_listing": overlong_listing,
        "description_overlaps": overlaps,
        "recommendations": build_recommendations(len(records), name_collisions, duplicate_copies, overlaps, budget, len(overlong_listing)),
    }


def build_recommendations(n: int, collisions, dups, overlaps, budget: dict, overlong_count: int = 0) -> list[str]:
    recs: list[str] = []
    if collisions:
        recs.append("优先处理同名冲突：同名在不同宿主会遮蔽或同时出现，保留一个规范目录名/name 或合并职责。")
    if dups:
        recs.append("对内容相同的物理副本只保留一个真值源；确需多处可见时用宿主支持的软链接指向同一目录，减少更新漂移。")
    if overlaps:
        recs.append("高描述重叠只是候选信号：逐一确认是否同能力兄弟技能；用近邻反例触发测试（skill-creator run_eval.py 或宿主触发评测）验证是否互相抢触发。")
    if n >= 100 or budget["codex_8000_char_fallback_exceeded"]:
        recs.append("技能库规模较大：收敛无关技能的宽泛触发词（前 250 字符写清核心能力与不触发边界），必要时退役低频/冗余技能。")
        recs.append("按 arXiv:2610.18522 实证，大规模目录隐式路由会坍缩：在重要工作流中显式指定要用的 skill 名称（或建立按场景预选的精选清单），不要完全依赖隐式发现。")
    if overlong_count:
        recs.append(f"有 {overlong_count} 个技能超过 1,536 字符 listing 预算，缩短 description / when_to_use。")
    return recs


def to_markdown(report: dict, dirs: list[Path]) -> str:
    s = report["summary"]
    b = report["budget"]
    lines = [
        "# 本地技能库体检报告（E0 静态检查）",
        "",
        f"- 扫描目录：{', '.join(str(d) for d in dirs)}",
        f"- 物理去重后技能数：**{s['physical_skill_count']}**（同一物理目录的软链接/Junction 别名不重复计数）",
        f"- 同名冲突组：**{s['name_collision_groups']}**｜同内容物理副本组：**{s['duplicate_copy_groups']}**｜frontmatter 解析错误：**{s['invalid_frontmatter_count']}**",
        f"- 保留名占用：**{s['reserved_name_count']}**｜形近字符可疑名：**{s['homoglyph_confusable_count']}**｜近似拼写对：**{s['near_name_pair_count']}**｜超 1536 字符 listing：**{s['overlong_listing_count']}**",
        f"- 描述总字符：{b['total_desc_chars']}（估算 token：{b['total_desc_est_tokens']}）；超 Codex 8,000 字符回退预算：{'是' if b['codex_8000_char_fallback_exceeded'] else '否'}",
        "",
        "## 建议动作",
        "",
    ]
    for r in report["recommendations"]:
        lines.append(f"- {r}")

    def section(title, items, render):
        lines.extend(["", f"## {title}（{len(items)}）", ""])
        if not items:
            lines.append("（无）")
            return
        for it in items:
            lines.append(render(it))

    section("同名冲突", report["name_collisions"], lambda x: f"- **{x['name']}**（{x['count']} 处）：" + "；".join(f"`{p}`" for p in x["paths"]))
    section("同内容物理副本", report["duplicate_copies"], lambda x: f"- **{x['name']}**：" + "；".join(f"`{p}`" for p in x["paths"]))
    section("frontmatter 解析错误", report["invalid_frontmatter"], lambda x: f"- `{x['path']}`：{'; '.join(x['errors'])}")
    section("保留名", report["reserved_names"], lambda x: f"- `{x['name']}`（`{x['path']}`）：{x['reason']}")
    section("形近字符可疑名", report["homoglyph_confusable"], lambda x: f"- `{x['name']}` 形似 `{x['looks_like']}`（`{x['path']}`）")
    section("近似拼写候选（前 50）", report["near_name_pairs"], lambda x: f"- `{x['name_a']}` vs `{x['name_b']}`（编辑距离 {x['edit_distance']}）")
    section(f"描述重叠候选（共检出 {s['description_overlap_pairs_total']} 对，展示前 {len(report['description_overlaps'])} 对）", report["description_overlaps"],
            lambda x: f"- `{x['name_a']}` vs `{x['name_b']}`：Jaccard={x['jaccard']}")
    lines.extend([
        "",
        "## 口径说明",
        "",
        "- 本报告属于 E0 零 token 机械体检；近似拼写与描述重叠均为**候选线索**，不等于恶意或确定冲突，需结合触发评测（E2）确认。",
        "- " + b["note"],
        "",
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    _configure_utf8()
    ap = argparse.ArgumentParser(description="本地技能库规模与路由冲突体检（只读，零 token）")
    ap.add_argument("--dir", action="append", default=[], help="skills 父目录（可重复；不填则探测常见默认目录）")
    ap.add_argument("--overlap-threshold", type=float, default=0.35, help="描述特征 Jaccard 候选阈值（默认 0.35）")
    ap.add_argument("--max-overlap-pairs", type=int, default=30, help="最多展示的描述重叠对数（默认 30）")
    ap.add_argument("--json", action="store_true", help="stdout 输出纯 JSON")
    ap.add_argument("--out", default=None, help="把 Markdown 报告写入指定文件（不指定则不落盘）")
    ap.add_argument("--fail-on-collision", action="store_true", help="存在同名冲突、保留名或 frontmatter 解析错误时返回退出码 1")
    args = ap.parse_args(argv)

    dirs = [Path(d) for d in args.dir]
    if not dirs:
        candidates = [Path.home() / ".agents" / "skills", Path.home() / ".claude" / "skills"]
        dirs = [p for p in candidates if p.is_dir()]
        if not dirs:
            print("[ERROR] 未找到默认技能目录，请用 --dir 显式指定", file=sys.stderr)
            return 2

    try:
        records, dir_warnings = scan_catalog(dirs)
        report = analyze(records, args.overlap_threshold, args.max_overlap_pairs)
        report["scanned_dirs"] = [str(d) for d in dirs]
        report["dir_warnings"] = dir_warnings

        md = to_markdown(report, dirs)
        if args.out:
            out_p = Path(args.out).expanduser().resolve()
            atomic_write_text(out_p, md)
            if not args.json:
                print(f"[OK] Markdown 报告已写入：{out_p}")
        s = report["summary"]
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            b = report["budget"]
            print(f"[INFO] 扫描 {len(dirs)} 个目录，物理去重后共 {s['physical_skill_count']} 个技能。")
            print(f"  同名冲突组={s['name_collision_groups']}，同内容物理副本组={s['duplicate_copy_groups']}，保留名={s['reserved_name_count']}，形近字符可疑={s['homoglyph_confusable_count']}，frontmatter错误={s['invalid_frontmatter_count']}")
            print(f"  描述总字符={b['total_desc_chars']}（估算 {b['total_desc_est_tokens']} tokens）；超 Codex 8000 字符回退预算={'是' if b['codex_8000_char_fallback_exceeded'] else '否'}")
            for nc in report["name_collisions"][:10]:
                print(f"  [同名] {nc['name']} ({nc['count']} 处)")
            for ov in report["description_overlaps"][:10]:
                print(f"  [重叠候选] {ov['name_a']} vs {ov['name_b']} (Jaccard={ov['jaccard']})")
            for rec in report["recommendations"]:
                print(f"  [建议] {rec}")

        fail = s["name_collision_groups"] > 0 or s["reserved_name_count"] > 0 or s["invalid_frontmatter_count"] > 0
        return 1 if (args.fail_on_collision and fail) else 0
    except SkillError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"[ERROR] 未预期异常：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
