# 根目录遗留文件归档

这里放的是 2026-06-18 被误提交到仓库根的 4 个**无扩展名文件**：它们其实是配置文件 / 源码 / 构建缓存，只是文件名丢了扩展名，导致编辑器与工具链都认不出来。

2026-12-09 目录重构时以 `git mv` 归档到此（仍在版本控制内），**未删除**，等确认无引用后再决定是否删除。

| 文件名 | 实际是什么 | 大小 | 判断依据 |
|--------|-----------|------|----------|
| `desktop` | Python 源码：`todo-adapter`，PySide6 桌面端业务适配器（镜像 Web/Mobile 模板共用的 `TodoService` 契约） | 4004 B | file 头为 `"""Desktop Todo business adapter for PySide6."""` |
| `mobile` | TypeScript 配置：`tsconfig.json`（target ES2020，lib ES2020） | 640 B | 内容是 JSON，`compilerOptions` 为 TS 字段 |
| `miniapp` | npm 清单：`package.json`（`name: my-miniapp`，private） | 1816 B | 内容是 JSON，含 name/version/private |
| `web` | TypeScript 增量构建缓存：`tsconfig.tsbuildinfo`（Next.js 项目的 fileInfos/semanticDiagnosticsPerFile） | 57528 B | 单行 JSON，`"version":"5.1.3"`，含 node_modules 全量 d.ts 清单 |

## 处置建议（未执行）

- `web`：纯构建缓存，可重建，**建议直接删除**（`git rm`）。
- `mobile`、`miniapp`、`desktop`：如果对应的模板项目还在（查 `projects/` 下 Web/Mobile/Miniapp 模板），应改名带扩展名后归位到模板目录；如果项目已废弃，随 `web` 一并删除。

删除前先确认没有脚本按旧路径读取它们（2026-12-09 检索：仓库内无任何文件引用这 4 个名字）。