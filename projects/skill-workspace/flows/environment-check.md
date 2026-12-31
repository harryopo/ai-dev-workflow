# 环境检查：零依赖核心 + 可选外部工具

本工作台的核心工具链设计为**开箱即跑**：只要有一个能用的 Python 解释器（3.10+），不装任何第三方包就能完成门禁、导出、部署、源码生命周期、体检和棘轮计算。

## 一、最小必检项（30 秒内完成）

1. **Python 可用且能执行标准库**：
   ```bash
   python --version
   python -B -c "import json, pathlib, zipfile, urllib.request; print('stdlib ok')"
   ```
   - 在多个解释器并存的环境中，脚本内部调用子 Python 统一用 `sys.executable`（保证和你启动脚本的是同一个解释器）。
   - 加 `-B` 或设置 `PYTHONDONTWRITEBYTECODE=1`，避免在包里生成 `__pycache__` 触发卫生门禁报错。
2. **编码与换行**：
   - 源码文本一律 UTF-8 无 BOM；写文件用原子写工具函数，统一 LF。
   - `.ps1` 文件必须是**纯 ASCII**（门禁 `check_hygiene` 强制检查），这样 Windows PowerShell 5.1 按系统 ANSI（如 CP936）解码时也不会出错。
3. **机械门禁自检**：
   ```bash
   python -B gates/check.py --level strict
   python -B gates/test_check.py
   python -B tests/test_scripts.py
   ```
4. **跨平台外壳可用性（按需检查，非硬依赖）**：
   - 没有 `bash` 命令的主机（部分 Windows 环境只开放 PowerShell）：直接用 `python -B scripts/...`，所有核心逻辑都不依赖 bash。
   - 有 Git Bash：可额外用 `bash -n scripts/release-clean.sh scripts/source-cleanup.sh tools/export.sh` 做语法检查（注意 `bash -n` 查不出 CRLF 换行错误，需确保 `.sh` 为 LF）。
   - 有 Windows PowerShell 5.1（`powershell.exe`）或 PowerShell 7（`pwsh`）：两个包装脚本都实测可跑；不需要也不建议默认给最终用户加 `-ExecutionPolicy Bypass`（执行策略是机器安全策略，测试子进程临时需要时由测试者显式控制）。

## 二、按功能检查的可选能力

| 功能 | 需要什么 | 缺失时的行为 |
| --- | --- | --- |
| `skill_search.py` 全源搜索 | 网络访问；`skills-sh` 源需 `npx` | 单源失败自动降级并在结果里标 `[WARN]`；全部失败才返回非零 |
| `skill_search.py` GitHub 限流回退与 `--gh-code` | 本机 `gh` 已安装且 `gh auth status` 已登录 | 回退不可用时记录该源失败并走其他源，不伪造结果 |
| `source_cleanup.py clone` | `git` 在 PATH 中 | 给出明确错误，提示手动下载后用 `register` 登记 |
| 外部规范校验 `agentskills validate` | 已安装 `uv`/`uvx`（PyPI 包名 `skills-ref`） | 跳过外部校验并如实说明，核心门禁照常运行 |
| Python 测试框架 `pytest` / YAML `yaml` | 只在跑 pytest 或做 PyYAML 差分对照时需要 | 测试套件本身兼容标准库 `unittest` 直跑，不强依赖 |

## 三、安全与安装边界

- 缺第三方库时优先“用标准库替代实现”（本项目已这么做），不要一上来改用户全局 `pip` 环境。确需隔离安装测试工具时，优先在用户级虚拟环境或 `uvx` 临时环境，且先告知用户。
- 判断某 skill/插件是否已安装前，先扫多个常见 agent 目录并实测 CLI（如 `~/.agents/skills`、`~/.claude/skills`、`~/.codex/skills`、宿主 `.skills` 目录等），不能只看当前会话提示列表就断言“未安装”。
- 外部免费服务先查是否要求绑定信用卡；要求绑卡的服务直接放弃该方案，不引导用户绑卡。
