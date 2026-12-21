# Skill 开发根工作台 — 工作约定

> 本文件面向所有在此目录工作的 AI Agent，是硬性规则，不是历史叙事。
> 违反以下约定会导致目录混乱、文件重复、新人无法上手。

---

## 1. 在研 Skill 项目位置

- **所有在研 Skill 必须位于 `projects/` 目录下**（新建一律如此）。
- 根目录禁止直接创建新的 Skill 项目目录。
- 发现一个 Skill 目录不在 `projects/` 下 → 必须移动到 `projects/`。
- **例外（历史固化，勿动）**：`super-frontend-design` 的开发源码在 `.agents/skills/super-frontend-design/`（本仓库跟踪，历史一贯）；`deep-research-ultra/` 是该项目的**活跃开发检出**（自带 `.git`，其他会话**不得移动 / 清理**，详见 README 第一节）。除这两个例外，其余新 skill 仍须入 `projects/`。

---

## 2. Skill 项目最小结构

每个 `projects/<skill-name>/` 必须包含：

```
projects/<skill-name>/
├── SKILL.md              # 主入口：触发条件、使用说明、约束
└── evals/
    └── evals.json        # 评测集：核心样本 + 边界样本
```

可选但推荐：

- `references/` — 规范、指南、案例
- `templates/` — 可复用模板
- `scripts/` — 辅助脚本
- `subskills/` — 子技能（如 dev / review / test）

---

## 3. 发布产物的两个去处（别混）

- **对外发布副本**（要推送到独立 remote 的干净安装包）→ `releases/<name>/`，自身是独立 git 仓库，只由发布流程写入，不在此处开发。
- **历史发布归档**（旧版本压缩包、安装脚本、发布说明）→ `archive/release/`。
- 根目录禁止出现与上述两处重复的文件；一次性发布试验放 `workbench/`，不要放根目录。

---

## 4. 文档与知识沉淀

- Skill 开发核心知识、参考卡、规范说明统一放入 `docs/`（已入库）。分类约定：方案书与执行报告放 `docs/` 根，调研/审查报告放 `docs/reports/`，已被取代的残片放 `docs/history/`。
- 文档模板、提示词、开发指南等辅助资料可建 `docs/参考资料/`（当前尚未建立，需要时再建，不要提前占位）。
- 不要把临时笔记、废弃草稿堆在根目录。

---

## 5. 根目录禁止项

根目录 **不允许** 出现以下内容：

- 临时文件或草稿（如 `*-temp.md`、`*.zip`、`-landing.html`）
- 重复的安装脚本或发布包
- 直接存放的在研 Skill 项目目录
- 缓存目录（`__pycache__`、`.pytest_cache` 等，发现即删）

---

## 6. `.agents/skills/` 保持不动

- `.agents/skills/` 是已安装 Agent Skill 的专用目录，当前有 295 个 skill 目录。
- **除 §1 登记的 `super-frontend-design` 开发源码外**，不要移动、删除或修改该目录下的任何内容，除非任务明确授权。
- 在整理报告中标记为「未处理项」。
- 注意与 §1 的关系：`super-frontend-design` 在该目录内**且**是本仓库跟踪的开发源码，对它做改动必须走正常开发流程（十道门禁 + 提交），不受本条限制。

---

## 7. 缓存清理

执行整理任务时，必须扫描并删除：

- 所有 `__pycache__` 目录
- 所有 `.pytest_cache` 目录

---

## 8. 整理后必须输出报告

每次执行整理后，必须生成包含以下内容的报告：

- 移动的文件/目录清单
- 删除的文件/目录清单
- 新增/修改的文件清单
- 未处理项及原因
- 最终目录树结构

---

## 9. 跨会话记忆

- 重要决策、踩坑记录、学习点应通过 `super-memory` 工作流归档。
- 实时记录写入 `.learnings/`。
- 阶段性整理使用 `super-memory neat`。
- 成熟规则提升写入本 `CLAUDE.md`。

---

## 10. SKILL.md 纯净原则（硬性）

**SKILL.md 只保留运行必需内容**：触发条件 / 使用说明 / 工作流 / 约束 / CLI 用法。

- **禁止**在 SKILL.md 写入版本演进史、更新概览、迁移指南、"vX.Y 新增/升级"等更新性标注（含 frontmatter description、章节标题括号、文末签名行）。
- 版本更新与迁移指南统一移入各项目根目录的 **`CHANGELOG.md`**（新版本在此追加，旧版本不删）。
- description 只写能力概述 + 触发词，可附一句"版本历史见 CHANGELOG.md"。
- 目的：降低 skill 被加载时的 token 开销与上下文污染；违反视为缺陷，审查不通过。
- **例外（`super-frontend-design`，2026-12-09 更新登记）**：该 skill 的版本账放在 **`dev-docs/CHANGELOG.md`**（按版本分节）+ `dev-docs/absorption-records.md`（开源吸收台账）。原登记的 `version-log.md` + `RELEASE-NOTES.md` 已迁入 `dev-docs/`，skill 根目录不再有这两个文件。§10 的其余要求（SKILL.md 正文禁写版本演进史、版本号单一真值源）仍全部适用：该 skill 主 `SKILL.md` frontmatter 为唯一版本真值源，子技能不各自声明版本号，由 `scripts/audit_integrity.py` 的 `check_version_fields` 强制对账。

---

## 11. 分支与目录（指向唯一事实源）

- 分支模型、提交流程、发布与远端动作：见 `docs/BRANCHES.md`（`master` 稳定线 + `work/sfd`、`work/memory` 工作线 + `releases/` 发布线）。
- 根目录四区（`docs/` 知识、`local/` 本机产物、`workbench/` 一次性任务、`releases/` 发布副本）与归位规则：见 `docs/WORKSPACE.md`。
- 本文件只写行为约束，不重复这两份文档的清单；两者冲突时以 `docs/` 下文档为准，并回来修本文件。

---

## 12. 敏感信息与远端动作纪律（2026-12-21 新增，硬性）

1. **推往任何 Public 远程前必须敏感扫描**：真实邮箱（数字前缀@qq.com 类）、真实密钥值（tvly-/fc-/sk-/ghp_/AKIA/AKIA/eyJ 长串）、本机绝对路径（带盘符与用户名的完整路径形态）、机器用户名、内部目录名（`.zcode`/`.mimosa`/`v1_public_`）。占位符模板无害。规则详见 README 第六节。
2. **内部运行产物（`.mimosa/`、会话状态、`COMMIT_MSG.txt` 等）永不进入发布仓**；向 `releases/` 镜像时 `/XD` 排除清单**必须包含 `.git`**（2026-12-21 实录事故：漏排导致发布仓历史被 `/MIR` 误删，见 `docs/BRANCHES.md` 第七节）。
3. **push、删远端分支、force push、建公开仓库等一切对外动作，必须先取得用户明确确认**；本地提交与打 tag 不在此列。
4. 发现隐私泄露（含历史提交中）时：如实记录 + 呈报用户拍板处置，不自行 force push 重写历史。

> AI生成
