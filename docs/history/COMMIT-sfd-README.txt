1. 当前分支：agent-memory。sfd v2.16.0 + v2.16.1 两版变更合并为 12 个文件的工作区改动（未暂存），请在终端执行：
   git add -u .agents/skills/super-frontend-design
   git commit -F docs/COMMIT-sfd-v2.16.x.txt
2. 若推送：本地领先 origin 105+ 提交（含全部 sfd 工作），推送前先切回 master 或合并 agent-memory，由项目负责人决定。
3. 验证基线（2026-11-11 v2.16.1 实测）：audit 41 项双位 PASS；8 套契约测试全绿；mutation 红队全部检出；安装副本 diff 零差异。
4. 新增文档：docs/super-frontend-design-SKILL瘦身评估.md（SKILL.md 773 → 562 行的评估与实施记录）。
