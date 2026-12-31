#!/usr/bin/env python3
"""行为棘轮裁决与盲评配对工具（纯 Python 标准库）。

设计依据（概念吸收并注明来源，代码为独立实现）：
- darwin-skill 3.0 行为棘轮：https://github.com/alchaincyf/darwin-skill （MIT）
- ACES / SkillEvaluator 配对实跑与过程/产物指标：https://github.com/NVIDIA/SkillEvaluator （Apache-2.0）

核心原则：
- 静态读文档打分不参与 keep/revert 裁决；本脚本只对真实任务产出的盲评结果与客观检查结果做裁决。
- 客观检查项回退（基线通过的检查项在候选中失败）拥有一票否决权：事实与机器核验优先于评委票数。
- 平局只有在候选更短（删除冗余）且无客观回退时才保留，其余一律回滚，防止“差不多就留着”导致持续膨胀。
- 争议重跑最多一次（--after-rerun 标记后不再触发 rerun），防止无限循环。

用法：
  python ratchet.py verdict --wins 3 --losses 1 --ties 0 --regressed-checks 0 --old-bytes 5000 --new-bytes 4800
  python ratchet.py pair --baseline-dir <基线产出目录> --candidate-dir <候选产出目录> --out <工作目录> [--cases c1,c2]
  python ratchet.py tally --key <工作目录/keys/blind_key.json> --votes <投票目录或文件> [--votes ...] [--old-bytes N --new-bytes M]
"""

from __future__ import annotations

import argparse
import json
import os
import random
import secrets
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _skill_common import SkillError, atomic_write_text

EXCLUDED_FROM_JUDGE = {
    "test-prompts.json",
    "trigger-tests.json",
    "trigger_evals.json",
    "evals.json",
    "eval_metadata.json",
    "grading.json",
    "benchmark.json",
}
TEXT_EXT = {".md", ".txt", ".json", ".csv", ".yaml", ".yml", ".html", ".xml"}
VALID_CHOICES = {"A", "B", "tie"}


def _configure_utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def decide(
    wins: int,
    losses: int,
    ties: int,
    regressed_checks: int = 0,
    old_bytes: int | None = None,
    new_bytes: int | None = None,
    disputed: int = 0,
    after_rerun: bool = False,
) -> dict:
    """行为棘轮唯一裁决函数（verdict 与 tally 共用，保证口径一致）。"""
    if min(wins, losses, ties, regressed_checks, disputed) < 0:
        raise SkillError("计数参数不能为负数")
    total = wins + losses + ties

    if regressed_checks > 0:
        return {
            "action": "revert",
            "reason": f"客观检查项回退 {regressed_checks} 项（基线通过而候选未通过），一票否决回滚，不受评委票数影响",
        }

    if total > 0 and not after_rerun and disputed > 0 and abs(wins - losses) <= 1:
        return {
            "action": "rerun",
            "reason": f"净胜差为 {wins - losses} 且存在 {disputed} 个争议/评委分歧样本，按规则仅对争议样本重跑一次（已带 --after-rerun 时不再重跑）",
        }

    if wins > losses:
        return {
            "action": "keep",
            "reason": f"候选胜多于负（{wins} 胜 / {losses} 负 / {ties} 平）且无客观检查项回退",
        }
    if losses > wins:
        return {
            "action": "revert",
            "reason": f"候选负多于胜（{wins} 胜 / {losses} 负 / {ties} 平），回滚到上一最佳快照",
        }

    # wins == losses（含全平或胜负相当）
    if old_bytes is not None and new_bytes is not None and new_bytes < old_bytes:
        return {
            "action": "keep",
            "reason": f"胜负相当（{wins} 胜 / {losses} 负 / {ties} 平）但候选体积更小（{new_bytes} < {old_bytes} 字节，完成删减瘦身）且无检查项回退",
        }
    size_note = "未提供新旧体积对比，保守视为未证明更短" if (old_bytes is None or new_bytes is None) else f"候选未变短（{new_bytes} >= {old_bytes} 字节）"
    return {
        "action": "revert",
        "reason": f"胜负相当（{wins} 胜 / {losses} 负 / {ties} 平）且{size_note}，按反膨胀棘轮回滚",
    }


def _should_skip_judge_file(rel: Path) -> bool:
    parts = rel.parts
    if any(part.startswith(".") or part in ("__pycache__", "node_modules") for part in parts):
        return True
    if rel.name in EXCLUDED_FROM_JUDGE or rel.name.endswith(".pyc"):
        return True
    return False


def _copy_and_redact(src_dir: Path, dst_dir: Path, redact_tokens: list[str]) -> int:
    count = 0
    for p in sorted(src_dir.rglob("*")):
        if not p.is_file() or p.is_symlink():
            continue
        rel = p.relative_to(src_dir)
        if _should_skip_judge_file(rel):
            continue
        out = dst_dir / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        data = p.read_bytes()
        if p.suffix.lower() in TEXT_EXT:
            text = data.decode("utf-8", errors="replace")
            for tok in redact_tokens:
                if tok and tok in text:
                    text = text.replace(tok, "<REDACTED>")
            # 同时清理 Windows 反斜杠形式的路径
            for tok in redact_tokens:
                wtok = tok.replace("/", "\\")
                if wtok and wtok in text:
                    text = text.replace(wtok, "<REDACTED>")
            out.write_bytes(text.encode("utf-8"))
        else:
            out.write_bytes(data)
        count += 1
    return count


def _discover_cases(base: Path, cand: Path) -> list[str]:
    b_children = {p.name for p in base.iterdir() if not p.name.startswith(".")}
    c_children = {p.name for p in cand.iterdir() if not p.name.startswith(".")}
    common = sorted(b_children & c_children)
    return common


def cmd_pair(args) -> int:
    base = Path(args.baseline_dir).expanduser().resolve()
    cand = Path(args.candidate_dir).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    for label, p in (("baseline-dir", base), ("candidate-dir", cand)):
        if not p.is_dir():
            raise SkillError(f"{label} 目录不存在：{p}")
    # 防覆盖/自嵌套：out 不能等于输入目录、包含输入目录，也不能位于输入目录内部
    if out == base or out == cand or out in base.parents or out in cand.parents or base in out.parents or cand in out.parents:
        raise SkillError(f"--out 不能等于、包含或位于输入目录内部（避免复制循环）：{out}")

    blind_root = out / "blind"
    key_path = out / "keys" / "blind_key.json"
    if blind_root.exists() and not args.force:
        raise SkillError(f"盲评目录已存在（防止串轮混淆；确认重建请加 --force）：{blind_root}")

    cases = [c.strip() for c in args.cases.split(",") if c.strip()] if args.cases else _discover_cases(base, cand)
    if not cases:
        raise SkillError("未发现可配对比较的 case 子目录/文件（请检查目录结构或用 --cases 指定）")

    # 测试答案类文件绝不放入 judge 可见目录；同时校验两边原始目录存在对应 case
    for c in cases:
        if not (base / c).exists() or not (cand / c).exists():
            raise SkillError(f"基线或候选缺少 case：{c}")

    if blind_root.exists():
        shutil.rmtree(blind_root)
    blind_root.mkdir(parents=True, exist_ok=True)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    votes_dir = out / "votes"
    votes_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(args.seed) if args.seed is not None else secrets.SystemRandom()
    redact_tokens = [str(base), str(cand), str(out), str(Path.cwd().resolve())]

    mapping = {}
    for c in cases:
        a_is_base = bool(rng.getrandbits(1))
        # 若输入直接是文件，包装为单文件目录统一结构
        b_case = base / c
        c_case = cand / c
        case_dir = blind_root / c
        a_dst = case_dir / "A"
        b_dst = case_dir / "B"
        a_dst.mkdir(parents=True)
        b_dst.mkdir(parents=True)

        if b_case.is_file():
            _copy_and_redact_file(b_case, a_dst / b_case.name, redact_tokens)
            _copy_and_redact_file(c_case, b_dst / c_case.name, redact_tokens)
        else:
            _copy_and_redact(b_case, a_dst, redact_tokens)
            _copy_and_redact(c_case, b_dst, redact_tokens)

        mapping[c] = {"A": "baseline" if a_is_base else "candidate", "B": "candidate" if a_is_base else "baseline"}

    key_doc = {
        "blind_id": secrets.token_hex(8),
        "mapping": mapping,
        "note": "密钥文件仅供 tally 解盲使用；评委只能读取 blind/ 目录并提交 choice 为 A/B/tie 的投票，禁止查看本文件。",
    }
    atomic_write_text(key_path, json.dumps(key_doc, ensure_ascii=False, indent=2) + "\n")

    result = {
        "blind_dir": str(blind_root),
        "votes_dir": str(votes_dir),
        "key_file": str(key_path),
        "case_count": len(cases),
        "cases": cases,
        "judge_instruction": (
            f"请让独立评委只读取 {blind_root} 下每个 case 的 A、B 两份产出进行比较，"
            f"将投票写入 {votes_dir}/<judge-name>.json，格式为 "
            '{"votes":[{"case":"<case名>","choice":"A或B或tie"}]}。'
            "禁止查看 keys/ 目录，禁止查找原始输出目录。"
        ),
    }
    if args.json:
        # 不在 stdout 泄露 mapping，但返回 blind_id 与文件路径供流程串联
        print(json.dumps({k: v for k, v in result.items()}, ensure_ascii=False, indent=2))
    else:
        print(f"[OK] 盲评配对材料已生成（{len(cases)} 组，A/B 顺序逐组独立随机）")
        print(f"     评委只读目录：{blind_root}")
        print(f"     投票输出目录：{votes_dir}")
        print(f"     密钥文件（严禁给评委）：{key_path}")
        print(f"[INFO] {result['judge_instruction']}")
    return 0


def _copy_and_redact_file(src_file: Path, dst_file: Path, redact_tokens: list[str]) -> None:
    dst_file.parent.mkdir(parents=True, exist_ok=True)
    data = src_file.read_bytes()
    if src_file.suffix.lower() in TEXT_EXT:
        text = data.decode("utf-8", errors="replace")
        for tok in redact_tokens:
            if tok:
                text = text.replace(tok, "<REDACTED>").replace(tok.replace("/", "\\"), "<REDACTED>")
        dst_file.write_bytes(text.encode("utf-8"))
    else:
        dst_file.write_bytes(data)


def _load_vote_files(vote_args: list[str]) -> list[tuple[Path, list[dict]]]:
    paths: list[Path] = []
    for v in vote_args:
        p = Path(v).expanduser().resolve()
        if p.is_dir():
            files = sorted(x for x in p.glob("*.json") if x.is_file())
            if not files:
                raise SkillError(f"投票目录为空（无 *.json）：{p}")
            paths.extend(files)
        elif p.is_file():
            paths.append(p)
        else:
            raise SkillError(f"投票路径不存在：{p}")
    out = []
    for p in paths:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:
            raise SkillError(f"投票文件不是合法 JSON：{p}（{exc}）") from exc
        votes = data.get("votes") if isinstance(data, dict) else data
        if not isinstance(votes, list) or not votes:
            raise SkillError(f"投票文件缺少非空 votes 列表：{p}")
        out.append((p, votes))
    return out


def cmd_tally(args) -> int:
    key_p = Path(args.key).expanduser().resolve()
    if not key_p.is_file():
        raise SkillError(f"密钥文件不存在：{key_p}")
    key_doc = json.loads(key_p.read_text(encoding="utf-8"))
    mapping = key_doc.get("mapping")
    if not isinstance(mapping, dict) or not mapping:
        raise SkillError(f"密钥文件缺少 mapping：{key_p}")

    judge_votes = _load_vote_files(args.votes)
    if len(judge_votes) < 1:
        raise SkillError("至少需要 1 份投票文件")

    per_case: dict[str, dict] = {}
    for case in mapping:
        b_votes = 0
        c_votes = 0
        ties = 0
        for jpath, votes in judge_votes:
            found = [v for v in votes if isinstance(v, dict) and v.get("case") == case]
            if len(found) != 1:
                raise SkillError(f"评委 {jpath.name} 对 case={case} 投票数不是恰好 1 条（实际 {len(found)} 条），拒绝含糊计票")
            choice = str(found[0].get("choice", "")).strip()
            if choice not in VALID_CHOICES:
                raise SkillError(f"非法 choice={choice!r}（只允许 A / B / tie），来自 {jpath.name}")
            if choice == "tie":
                ties += 1
            elif mapping[case][choice] == "baseline":
                b_votes += 1
            else:
                c_votes += 1
        # 多位评委对同一 case 按多数决归入该 case 结果；平局或分歧相等记为 tie
        if c_votes > b_votes:
            outcome = "candidate"
        elif b_votes > c_votes:
            outcome = "baseline"
        else:
            outcome = "tie"
        per_case[case] = {
            "outcome": outcome,
            "candidate_votes": c_votes,
            "baseline_votes": b_votes,
            "tie_votes": ties,
        }

    wins = sum(1 for v in per_case.values() if v["outcome"] == "candidate")
    losses = sum(1 for v in per_case.values() if v["outcome"] == "baseline")
    ties = sum(1 for v in per_case.values() if v["outcome"] == "tie")

    verdict = decide(
        wins, losses, ties,
        regressed_checks=args.regressed_checks,
        old_bytes=args.old_bytes,
        new_bytes=args.new_bytes,
        disputed=args.disputed,
        after_rerun=args.after_rerun,
    )
    report = {
        "judges": len(judge_votes),
        "wins": wins,
        "losses": losses,
        "ties": ties,
        "regressed_checks": args.regressed_checks,
        "verdict": verdict["action"],
        "reason": verdict["reason"],
        "cases": per_case,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"[INFO] 解盲计票（{len(judge_votes)} 位评委）：候选 {wins} 胜 / 基线 {losses} 胜 / 平 {ties}；客观检查回退={args.regressed_checks}")
        for case, v in per_case.items():
            print(f"  {case}: {v['outcome']}（候选票 {v['candidate_votes']} / 基线票 {v['baseline_votes']} / 平票 {v['tie_votes']}）")
        action_label = {"keep": "保留 KEEP", "revert": "回滚 REVERT", "rerun": "重跑争议样本 RERUN"}[verdict["action"]]
        print(f"[结果] {action_label} — {verdict['reason']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    _configure_utf8()
    ap = argparse.ArgumentParser(description="行为棘轮裁决与盲评配对工具（纯标准库）")
    sub = ap.add_subparsers(dest="cmd")

    v = sub.add_parser("verdict", help="按已知计数直接计算 keep/revert/rerun")
    v.add_argument("--wins", type=int, required=True, help="候选胜出的样本数")
    v.add_argument("--losses", type=int, required=True, help="候选落败的样本数")
    v.add_argument("--ties", type=int, default=0, help="平局样本数")
    v.add_argument("--regressed-checks", type=int, default=0, help="基线通过而候选失败的客观检查项数（>0 一票否决）")
    v.add_argument("--old-bytes", type=int, default=None, help="当前最佳版本产物/文档字节数（平局比长短用）")
    v.add_argument("--new-bytes", type=int, default=None, help="候选版本字节数")
    v.add_argument("--disputed", type=int, default=0, help="评委分歧/争议样本数")
    v.add_argument("--after-rerun", action="store_true", help="本轮已是争议重跑结果（防无限重跑）")
    v.add_argument("--json", action="store_true")

    p = sub.add_parser("pair", help="把基线与候选产出打乱为 A/B 盲评目录并生成密钥")
    p.add_argument("--baseline-dir", required=True)
    p.add_argument("--candidate-dir", required=True)
    p.add_argument("--out", required=True, help="工作目录（放 blind/、votes/、keys/，不要放在 skills 目录内）")
    p.add_argument("--cases", default=None, help="逗号分隔的 case 名（默认取两边共有的子项）")
    p.add_argument("--seed", type=int, default=None, help="仅用于测试复现的随机种子（正式评测不要传，默认用系统随机源）")
    p.add_argument("--force", action="store_true", help="覆盖已存在的 blind 目录")
    p.add_argument("--json", action="store_true")

    t = sub.add_parser("tally", help="解盲汇总投票并按固定规则裁决")
    t.add_argument("--key", required=True, help="pair 生成的 keys/blind_key.json")
    t.add_argument("--votes", action="append", required=True, help="投票 JSON 文件或目录（可重复）")
    t.add_argument("--regressed-checks", type=int, default=0, help="客观检查回退项数（由外部确定性检查脚本得出）")
    t.add_argument("--old-bytes", type=int, default=None)
    t.add_argument("--new-bytes", type=int, default=None)
    t.add_argument("--disputed", type=int, default=0, help="评委分歧 case 数（仅 --disputed 显式指定时触发 rerun 规则）")
    t.add_argument("--after-rerun", action="store_true")
    t.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    try:
        if args.cmd == "verdict":
            res = decide(
                args.wins, args.losses, args.ties, args.regressed_checks,
                args.old_bytes, args.new_bytes, args.disputed, args.after_rerun,
            )
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                print(f"[结果] {res['action'].upper()} — {res['reason']}")
            return 0
        if args.cmd == "pair":
            return cmd_pair(args)
        if args.cmd == "tally":
            return cmd_tally(args)
        ap.print_help()
        return 0
    except SkillError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"[ERROR] 未预期异常：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
