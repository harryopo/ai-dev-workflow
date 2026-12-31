# 跨宿主与跨平台中立指南

一个合格的通用 skill 应该既能在 Claude Code 跑，也能在 Codex、豆包办公或其他支持 Agent Skills 的宿主中工作，并且能同时覆盖 Windows（PowerShell 5.1 / PowerShell 7）与 macOS/Linux（bash / zsh）。

## 一、跨宿主规则

1. **frontmatter 默认只用开放规范字段**：`name`、`description`（必要时加 `license`、`compatibility`、字符串键值的 `metadata`、`allowed-tools`）。把 `version` 放在 `metadata` 字符串值里（如 `version: "6.0.0"`），不要写成顶层非规范字段。
   - 只在确定给 Claude Code 专用、不跨宿主分发时，才考虑 `argument-hint`、`context`、`hooks` 等专有字段，并告知用户这些字段会被其他宿主或官方打包校验器拒绝。
2. **路径写法**：
   - 文档内的相对引用一律用 POSIX 斜杠 `/`，相对于包根或当前 skill 根（如 `scripts/release_clean.py`、`knowledge/official-spec.md`）。写示意占位路径时用尖括号占位（如 `scripts/<工具名>.py`、`references/<主题>.md`），门禁会把含尖括号的占位符识别为示例而非断链。
   - **不要使用宿主私有环境变量插值路径**（例如以 `SKILL_DIR` 或 `CLAUDE_SKILL_DIR` 为变量名的美元花括号占位写法）。本包门禁 `check_placeholders` 会直接报错——不同宿主支持的变量名不一致，跨平台容易变成字面字符串找不到文件。
   - 在 `SKILL.md` 中让 Agent 执行脚本时，先确认包根目录（本 `SKILL.md` 所在目录），用该绝对路径拼接 `scripts/...` 调用；在 Python 脚本内部定位同包资源一律用 `Path(__file__).resolve().parent` 推导，不依赖调用时的 cwd。
3. **不假设特定宿主工具名**：宿主可能有 `Bash` 而没有 `PowerShell`，或有 `PowerShell` 而无 `Bash`，或两者皆无只开放命令执行接口。核心确定性操作提供 `.py` 脚本，文档说明“用当前环境可用的命令执行工具运行以下 Python 命令”。

## 二、Windows 跨平台三大真实坑（均已实测复现）

### 坑 1：PowerShell 5.1 把 UTF-8 无 BOM 中文脚本当 ANSI 读

- Windows PowerShell 5.1（`powershell.exe`，版本 5.1.x）对**无 BOM 的 UTF-8 `.ps1` 文件**按系统代码页（中文系统常为 CP936/GBK）解码。中文字节被错解后可能吞掉后续引号，直接报 `TerminatorExpectedAtEndOfString`，整个脚本无法执行。
- **正确做法（本包已采用）**：把业务逻辑全部放进 `.py`；`.ps1` 只做纯 ASCII 的参数转发薄包装（文件名、变量名、提示文本全用 ASCII，换行 LF，无 BOM）。这样不管 5.1 还是 7、中文还是英文系统都不会解码出错。
- 不要用正则脚本对源文件做原地破坏性替换；`Set-Content` 在 PS 5.1 默认写出 UTF-16LE 或带 BOM，极易污染 UTF-8 无 BOM 的标记文件（本包 Python 写文件统一 UTF-8 无 BOM）。

### 坑 2：Shell 换行符 CRLF 让 bash 脚本报错

- 在 `core.autocrlf=true` 的 Windows git 工作树中检出的 `.sh` 若带 `\r\n`，bash 执行会报 `$'\r': command not found` 之类错误，而 `bash -n` 可能查不出来。
- **正确做法**：包根 `.gitattributes` 声明 `*.sh text eol=lf`；打包导出工具对文本文件统一做 LF 规范化；同时提供 `.py` 入口，宿主无 bash 时直接用 `python -B ...` 执行。

### 坑 3：路径分隔符、大小写与重解析点

- Windows 不区分文件大小写但 Python 字符串比较区分——比较路径集合时用 `os.path.normcase(str(p.resolve()))` 做规范化键。
- 目录删除、覆盖、移动前先检查**重解析点**（符号链接、Junction）。`os.lstat` 加 `FILE_ATTRIBUTE_REPARSE_POINT` 位检测比单纯 `is_symlink()` 更完整（Windows Junction 不是 `is_symlink` 能识别的）。本包 `_skill_common.is_reparse_point` 已统一实现。
- 部署到已存在目录不要用递归覆盖复制（会产生 `name/name/SKILL.md` 双层嵌套和旧文件残留），用整目录先备份后原子替换（见 `scripts/deploy_skill.py`）。

## 三、外部命令与子进程健壮性

- 所有网络请求设置显式超时和字节上限；所有 `subprocess.run` 设置 `timeout`、`encoding="utf-8", errors="replace"`，非交互命令传 `stdin=subprocess.DEVNULL` 防止进程挂起等输入。
- 在 Python 代码中通过 `sys.executable` 调子脚本；调用外部 CLI 用 `shutil.which()` 先探测是否存在，不存在时给出清晰提示或走降级路径。
- 输出日志与 CLI 提示不使用 emoji，统一用 `[OK]`、`[WARN]`、`[ERROR]`、`[INFO]` 纯文本标记（既符合用户偏好，也避免 Windows 旧控制台 GBK 编码崩溃 `UnicodeEncodeError`）。
