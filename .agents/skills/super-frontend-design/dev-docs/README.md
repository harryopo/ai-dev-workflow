# 开发态文档（dev-docs）

> 本目录是 super-frontend-design 的开发迭代档案，**不随发布包分发**（导出时排除）。
> 发布包内不留版本历史——用户视角不需要"怎么升级的"，只需要"现在是什么"。

- `CHANGELOG.md` — 版本演进记录（为什么做 + 验证记录）
- `absorption-records.md` — 开源吸收档案（对账决策 + 血统记录）

## 开发纪律

1. 每次改动先写 `CHANGELOG.md` 一节（动机 → 改动 → 验证），再动文件
2. 版本真值源：SKILL.md frontmatter ↔ evals.json 两处同步（audit version-field 对账；README 无徽章是合法的干净发布形态）
3. 三部署位（开发库 / .zcode / .agents）同步后逐位跑 `python scripts/audit_integrity.py --skill-dir <位>`
4. 导出发布包：robocopy 排除 `/XD dev-docs .mimosa __pycache__`

> AI生成
