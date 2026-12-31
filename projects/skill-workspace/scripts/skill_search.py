#!/usr/bin/env python3
"""多源 Skill 搜索工具（纯 Python 标准库，并发查询、单源超时与故障降级）。

修复旧文档问题：
- 旧 GitHub 查询 `q=kw+filename:SKILL.md` 走仓库搜索 API，`filename:` 是代码搜索限定符，实测恒返回 0 结果。
- 旧 curl 无超时、无 -f、关键词未 URL encode；串行降级在慢源下叠加耗时（实测 SkillsMP ~7.6s、CocoLoop ~9.5s）。
- 文件级代码搜索（/search/code）未鉴权返回 401，因此只在显式 --gh-code 且 gh CLI 已登录时调用。

用法：
  python skill_search.py "<关键词>" [--limit 8] [--timeout 20] [--json]
  python skill_search.py "<关键词>" --sources skillsmp,github,cocoloop
  python skill_search.py "<关键词>" --gh-code        # 额外用已登录 gh 做 filename:SKILL.md 代码搜索

默认源：skillsmp、github、cocoloop、skills-sh（本机有 npx 时启用）。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

USER_AGENT = "skill-workspace-search/6.0 (+https://agentskills.io)"
ALL_SOURCES = ("skillsmp", "skills-sh", "github", "cocoloop")


def _configure_utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def http_get_json(url: str, timeout: float) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        status = getattr(resp, "status", 200)
        raw = resp.read(4 * 1024 * 1024)  # 上限 4MB，防异常超大响应撑爆内存
        if status >= 400:
            raise RuntimeError(f"HTTP {status}")
        data = json.loads(raw.decode("utf-8", errors="replace"))
        if not isinstance(data, dict):
            raise RuntimeError("返回的 JSON 顶层不是对象")
        return data


def search_skillsmp(kw: str, limit: int, timeout: float) -> list[dict]:
    qs = urllib.parse.urlencode({"q": kw, "limit": limit, "sortBy": "stars"})
    data = http_get_json(f"https://skillsmp.com/api/v1/skills/search?{qs}", timeout)
    if not data.get("success"):
        raise RuntimeError(f"SkillsMP 返回 success=false：{str(data)[:120]}")
    skills = ((data.get("data") or {}).get("skills")) or []
    out = []
    for it in skills[:limit]:
        if not isinstance(it, dict):
            continue
        stars = it.get("stars", it.get("githubStars"))
        out.append({
            "name": it.get("name") or "未命名",
            "author": it.get("author") or "",
            "description": (it.get("description") or "")[:300],
            "url": it.get("githubUrl") or it.get("url") or "",
            "stars": stars if isinstance(stars, int) else None,
            "stars_kind": "repo",  # SkillsMP 的 stars 字段实测为所属 GitHub 仓库总星数，非单技能热度
            "installs": None,
            "source": "skillsmp",
        })
    return out


def _run_gh_api(endpoint: str, params: dict, timeout: float) -> dict:
    """通过已登录 gh CLI 调用 GitHub API（不打印、不落盘任何 token）。"""
    gh = shutil.which("gh")
    if not gh:
        raise RuntimeError("未找到 gh CLI，无法使用已登录认证回退")
    auth = subprocess.run(
        [gh, "auth", "status"], stdin=subprocess.DEVNULL,
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10,
    )
    if auth.returncode != 0:
        raise RuntimeError("gh 未登录（gh auth status 非零）")
    args = [gh, "api", "--method", "GET", endpoint]
    for k, v in params.items():
        args.extend(["-f", f"{k}={v}"])
    proc = subprocess.run(
        args, stdin=subprocess.DEVNULL, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )
    if proc.returncode != 0:
        # gh 报错信息可能含请求信息但不含 token；仅截取末尾有限长度
        raise RuntimeError(f"gh api 调用失败：{(proc.stderr or proc.stdout)[-200:]}")
    data = json.loads(proc.stdout)
    if not isinstance(data, dict):
        raise RuntimeError("gh api 返回顶层不是 JSON 对象")
    return data


def _format_gh_repos(items: list, limit: int) -> list[dict]:
    out = []
    for it in items[:limit]:
        if not isinstance(it, dict):
            continue
        full = it.get("full_name") or ""
        out.append({
            "name": it.get("name") or full,
            "author": (it.get("owner") or {}).get("login", "") if isinstance(it.get("owner"), dict) else "",
            "description": (it.get("description") or "")[:300],
            "url": it.get("html_url") or "",
            "stars": it.get("stargazers_count") if isinstance(it.get("stargazers_count"), int) else None,
            "stars_kind": "repo",
            "installs": None,
            "full_name": full,
            "repo_note": "仓库级结果（下载前需确认内部 SKILL.md 子目录与许可证）",
            "source": "github",
        })
    return out


def search_github(kw: str, limit: int, timeout: float, topic: str = "agent-skills") -> list[dict]:
    # 修正点：仓库搜索不支持 filename: 限定符（实测恒 0 结果），改用 topic 或仓库名/描述/README 匹配
    if topic:
        topic_q = topic if topic.startswith("topic:") else f"topic:{topic}"
        q1 = f"{kw} {topic_q}".strip()
    else:
        q1 = f"{kw} skills in:name,description,readme"
    q2 = f"{kw} skills in:name,description,readme"
    for q in (q1, q2):
        params = {"q": q, "sort": "stars", "order": "desc", "per_page": str(limit)}
        qs = urllib.parse.urlencode(params)
        try:
            data = http_get_json(f"https://api.github.com/search/repositories?{qs}", timeout)
        except urllib.error.HTTPError as exc:
            if exc.code not in (403, 429):
                raise
            # 共享出口 IP 未鉴权额度易耗尽：403/429 时自动回退本机已登录 gh CLI 认证搜索
            data = _run_gh_api("search/repositories", params, timeout)
        items = data.get("items") or []
        if items or q == q2:
            return _format_gh_repos(items, limit)
    return []


def search_cocoloop(kw: str, limit: int, timeout: float) -> list[dict]:
    qs = urllib.parse.urlencode({"page": 1, "page_size": limit, "keyword": kw, "sort": "downloads"})
    data = http_get_json(f"https://api.cocoloop.com/api/v1/store/skills?{qs}", timeout)
    if data.get("code") not in (0, None):
        raise RuntimeError(f"CocoLoop 返回错误码：{data.get('code')} {data.get('message', '')}")
    items = ((data.get("data") or {}).get("items")) or []
    out = []
    for it in items[:limit]:
        if not isinstance(it, dict):
            continue
        url = it.get("github_url") or it.get("source_url") or it.get("url") or it.get("repo_url") or ""
        out.append({
            "name": it.get("name") or "未命名",
            "author": it.get("author") or "",
            "description": (it.get("brief") or it.get("subtitle") or "")[:300],
            "url": url,
            "stars": _parse_int_like(it.get("github_stars")),
            "stars_kind": "repo",
            "installs": it.get("downloads"),
            "source": "cocoloop",
        })
    return out


def _parse_int_like(v) -> int | None:
    if isinstance(v, int):
        return v
    if isinstance(v, str) and v.strip().isdigit():
        return int(v.strip())
    return None


def search_skills_sh(kw: str, limit: int, timeout: float) -> list[dict]:
    npx = shutil.which("npx")
    if not npx:
        raise RuntimeError("本机 PATH 中未找到 npx（Node.js 未安装或不在 PATH）")
    env = dict(os.environ, CI="1", NO_COLOR="1")
    # Windows 下 npx 常为 npx.cmd，subprocess 传完整路径配合 shell=False 可用；若失败给出明确错误
    proc = subprocess.run(
        [npx, "--yes", "skills", "find", kw],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, timeout=timeout, shell=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"npx skills find 退出码 {proc.returncode}：{(proc.stderr or proc.stdout)[-200:]}")
    out = []
    lines = proc.stdout.splitlines()
    entry_re = re.compile(r"^([A-Za-z0-9_.-]+/[^\s@]+@([^\s]+))\s+(\S+)\s+installs")
    i = 0
    while i < len(lines) and len(out) < limit:
        m = entry_re.match(lines[i].strip())
        if m:
            repo_skill, skill_name, installs = m.group(1), m.group(2), m.group(3)
            url = ""
            if i + 1 < len(lines):
                u = re.search(r"https?://\S+", lines[i + 1])
                if u:
                    url = u.group(0)
            out.append({
                "name": skill_name,
                "author": repo_skill.split("/", 1)[0],
                "description": f"skills.sh 条目 {repo_skill}",
                "url": url or f"https://skills.sh/{repo_skill.replace('@', '/')}",
                "stars": None,
                "installs": installs,
                "repo_skill": repo_skill,
                "source": "skills-sh",
            })
            i += 2
            continue
        i += 1
    return out


def search_gh_code(kw: str, limit: int, timeout: float) -> list[dict]:
    q = f"filename:SKILL.md {kw}"
    data = _run_gh_api("search/code", {"q": q, "per_page": str(limit)}, timeout)
    out = []
    for it in (data.get("items") or [])[:limit]:
        repo = it.get("repository") or {}
        out.append({
            "name": f"{repo.get('name', '')} ({it.get('path', '')})",
            "author": (repo.get("full_name") or "").split("/", 1)[0],
            "description": f"SKILL.md 文件命中：{it.get('path', '')}",
            "url": repo.get("html_url") or "",
            "stars": None,
            "stars_kind": None,
            "installs": None,
            "path": it.get("path", ""),
            "source": "gh-code",
        })
    return out


def _norm_key(item: dict) -> str:
    url = (item.get("url") or "").strip().rstrip("/").lower()
    if url:
        return url
    if item.get("repo_skill"):
        return f"skills.sh:{item['repo_skill'].lower()}"
    return f"name:{item.get('author', '').lower()}/{item.get('name', '').lower()}"


def _strip_emoji(s: str) -> str:
    """清洗远程简介中的 emoji/ZWJ/变体选择符，遵循 CLI 输出禁 emoji 规则并避免旧控制台乱码。"""
    out = []
    for ch in s:
        cp = ord(ch)
        if (0x1F000 <= cp <= 0x1FAFF) or (0x2600 <= cp <= 0x27BF) or (0x2B00 <= cp <= 0x2BFF) or cp in (0x200D, 0xFE0F):
            continue
        out.append(ch)
    return re.sub(r"\s{2,}", " ", "".join(out)).strip()


def merge_results(lists: list[list[dict]]) -> list[dict]:
    merged: dict[str, dict] = {}
    order: list[str] = []
    for lst in lists:
        for it in lst:
            it = dict(it)
            it["description"] = _strip_emoji(it.get("description") or "")
            key = _norm_key(it)
            if key not in merged:
                rec = dict(it)
                rec["sources"] = [it["source"]]
                merged[key] = rec
                order.append(key)
            else:
                rec = merged[key]
                if it["source"] not in rec["sources"]:
                    rec["sources"].append(it["source"])
                if not rec.get("url") and it.get("url"):
                    rec["url"] = it["url"]
                if (rec.get("stars") is None) and it.get("stars") is not None:
                    rec["stars"] = it["stars"]
                    rec["stars_kind"] = it.get("stars_kind")
    results = [merged[k] for k in order]
    # 安装量来自技能级统计（skills.sh），优先用于排序；仓库星标仅作次级参考，不与安装量混算
    def _sort_key(r: dict):
        ins = r.get("installs")
        ins_num = int(ins) if isinstance(ins, (int, str)) and str(ins).isdigit() else -1
        return (-ins_num, -(r.get("stars") or 0), r.get("name") or "")

    results.sort(key=_sort_key)
    return results


def run_search(kw: str, limit: int, timeout: float, sources: list[str], topic: str = "agent-skills", gh_code: bool = False) -> dict:
    source_status: dict[str, dict] = {}
    lists: list[list[dict]] = []
    tasks: dict = {}

    enabled = list(dict.fromkeys(sources))
    with ThreadPoolExecutor(max_workers=min(8, len(enabled) + (1 if gh_code else 0)) or 1) as pool:
        for s in enabled:
            if s == "skillsmp":
                fut = pool.submit(search_skillsmp, kw, limit, timeout)
            elif s == "github":
                fut = pool.submit(search_github, kw, limit, timeout, topic)
            elif s == "cocoloop":
                fut = pool.submit(search_cocoloop, kw, limit, timeout)
            elif s == "skills-sh":
                fut = pool.submit(search_skills_sh, kw, limit, timeout)
            else:
                source_status[s] = {"ok": False, "count": 0, "error": f"未知来源 {s}"}
                continue
            tasks[fut] = s
        if gh_code:
            tasks[pool.submit(search_gh_code, kw, limit, timeout)] = "gh-code"

        for fut in as_completed(tasks):
            s = tasks[fut]
            try:
                res = fut.result()
                source_status[s] = {"ok": True, "count": len(res), "error": None}
                lists.append(res)
            except Exception as exc:
                msg = str(exc)
                if isinstance(exc, urllib.error.HTTPError):
                    msg = f"HTTP {exc.code} {exc.reason}"
                elif isinstance(exc, TimeoutError) or "timed out" in msg.lower():
                    msg = f"超时（>{timeout}s）"
                source_status[s] = {"ok": False, "count": 0, "error": msg[:240]}

    results = merge_results(lists)
    ok_count = sum(1 for v in source_status.values() if v["ok"])
    return {
        "query": kw,
        "partial": 0 < ok_count < len(source_status),
        "all_failed": ok_count == 0 and bool(source_status),
        "source_status": source_status,
        "total_results": len(results),
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    _configure_utf8()
    ap = argparse.ArgumentParser(description="多源 Skill 搜索（并发、超时、自动降级）")
    ap.add_argument("keyword", help="搜索关键词（支持中文，自动 URL 编码）")
    ap.add_argument("--limit", type=int, default=8, help="每个来源最多返回条数（默认 8）")
    ap.add_argument("--top", type=int, default=20, help="合并去重后展示的最大条数（默认 20，0 表示全部）")
    ap.add_argument("--timeout", type=float, default=20.0, help="单源超时秒数（默认 20）")
    ap.add_argument("--sources", default="skillsmp,skills-sh,github,cocoloop", help="逗号分隔来源：skillsmp,skills-sh,github,cocoloop")
    ap.add_argument("--github-topic", default="agent-skills", help="GitHub 仓库搜索 topic（默认 agent-skills；空串走仓库名/描述搜索）")
    ap.add_argument("--gh-code", action="store_true", help="额外使用已登录 gh CLI 搜索 filename:SKILL.md 文件")
    ap.add_argument("--json", action="store_true", help="输出 JSON（stdout 仅 JSON）")
    args = ap.parse_args(argv)

    kw = args.keyword.strip()
    if not kw:
        print("[ERROR] 关键词不能为空", file=sys.stderr)
        return 2
    sources = [s.strip() for s in args.sources.split(",") if s.strip()]

    report = run_search(kw, max(1, args.limit), max(1.0, args.timeout), sources, args.github_topic, args.gh_code)
    shown = report["results"] if args.top == 0 else report["results"][: args.top]
    report["shown_results"] = len(shown)

    if args.json:
        out = dict(report)
        out["results"] = shown
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 1 if report["all_failed"] else 0

    print(f"[INFO] 搜索关键词：{kw}")
    for s, st in report["source_status"].items():
        if st["ok"]:
            print(f"  [OK] {s}: {st['count']} 条")
        else:
            print(f"  [WARN] {s}: 不可用（{st['error']}）——已自动降级跳过，不影响其他来源")
    print(f"[INFO] 合并去重后共 {report['total_results']} 条，展示前 {len(shown)} 条：")
    for idx, r in enumerate(shown, 1):
        if r.get("stars") is not None:
            stars = f"仓库星标 {r['stars']}" if r.get("stars_kind") == "repo" else f"{r['stars']} stars"
        else:
            stars = "星标未知"
        ins = f"，安装量 {r['installs']}" if r.get("installs") else ""
        srcs = ",".join(r.get("sources") or [r.get("source", "")])
        print(f"  {idx}. {r['name']}（{stars}{ins}｜来源 {srcs}）")
        if r.get("url"):
            print(f"     链接：{r['url']}")
        if r.get("description"):
            print(f"     简介：{r['description']}")
        if r.get("repo_note"):
            print(f"     注意：{r['repo_note']}")
    print("[INFO] 提醒：星标为仓库级指标（非单技能质量分），下载或安装前必须做安全审查与许可证检查（SkillProbe 实证高下载技能也常不合规）。")
    return 1 if report["all_failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
