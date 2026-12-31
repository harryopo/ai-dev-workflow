# 搜索策略：多源并发、真实可跑、证据分级

目标是找得到、筛得准、下得来，且不把仓库星标或营销排名误当成单技能质量。

## 一、已实测可用的数据源与正确接口

用统一脚本查询，不要手写无超时、无编码处理的裸 `curl`：

```bash
python -B scripts/skill_search.py "<关键词>" --limit 8 --top 15
python -B scripts/skill_search.py "<关键词>" --sources skillsmp,github,cocoloop
python -B scripts/skill_search.py "<关键词>" --gh-code --json
```

默认来源（`--sources` 可裁剪）：

| 来源标识 | 接口 / 调用方式 | 实测行为与注意事项 |
| --- | --- | --- |
| `skillsmp` | `https://skillsmp.com/api/v1/skills/search` | 返回条目级结果；公开接口有限流（文献记录约 500 次/天）；响应中的 `stars` 实测为**所属仓库总星数**，脚本标为 `stars_kind="repo"` |
| `skills-sh` | `npx --yes skills find <kw>` | 本机需有 Node/npx；脚本设置 `CI=1`、`stdin=DEVNULL` 避免交互卡住，解析 `owner/repo@skill` 与 `installs` 安装量 |
| `github` | `https://api.github.com/search/repositories` | **仓库搜索不支持 `filename:SKILL.md` 限定符**（实测恒返回 0）；默认走 `topic:agent-skills`（GitHub 语法 `{kw} topic:agent-skills`）加仓库名/描述/README 兜底；未鉴权遇 `403/429` 自动回退本机已登录 `gh api` |
| `cocoloop` | `https://api.cocoloop.com/api/v1/store/skills` | 按下载量排序的商店接口；偶发响应较慢（约 9 秒级），有独立超时保护 |
| `gh-code`（`--gh-code` 显式开启） | 已登录 `gh api --method GET search/code -f q=filename:SKILL.md <kw>` | 未鉴权 `/search/code` 固定返回 401；只有本机 `gh auth status` 通过时执行，绝不打印 token |

## 二、执行策略

1. **关键词构造**：中英文都试；抽象需求拆成“任务动词 + 对象”（如 `pdf extract`、`发票 OCR`），不要只搜一个宽泛词。
2. **并发与降级**：脚本内部并发查询，单源默认超时 20 秒（`--timeout` 可调）。部分源失败只记 `[WARN]` 并继续合并，全部失败才退出码 1。`--json` 模式下 stdout 只输出纯 JSON。
3. **结果排序与解读**：脚本优先按技能级安装量排序，再参考仓库星标。阅读结果时注意：
   - `repo_note` 表示这是**仓库级结果**：仓库内可能有几十个 skill 或只是文档仓库，进入仓库后先定位具体 `SKILL.md` 子目录。
   - `stars_kind == "repo"` 表示仓库总星标，不能解读为该 skill 有数十万星。
4. **候选核验五件事（缺一不可）**：
   - 找到具体 `SKILL.md` 的实际路径和父目录名（`name` 必须与父目录一致）；
   - 核对许可证（License 文件 / 仓库声明；无许可证默认保留所有权利，不默认可商用再分发）；
   - 读全部 `scripts/`、hooks、配置与 README 安装命令，按 [安全审查规则](../subskills/skill-review/references/security.md) 做安全审查；
   - 看维护活跃度（最近提交、issue 响应），不只看历史星标；
   - 用 `gates/check.py <候选目录> --policy universal --level strict` 做机械预检。

## 三、没有本工具或离线环境时

- 直接读已知官方仓库目录索引（GitHub 网页或已登录 `gh api repos/<owner>/<repo>/contents/<dir>`）。
- 优先复用本机已安装的技能（先跑 `catalog_audit.py` 查本地是否已有同类能力），避免重复安装近似技能挤占路由预算。
