# 一体化流水线：开发 -> 检查 -> 发布/部署

核心入口：`scripts/pipeline.py`（纯 Python 标准库，零第三方依赖、零模型额度消耗），安全初筛内核为 `scripts/security_scan.py`。已有内核 `gates/check.py`、`scripts/release_clean.py`、`scripts/deploy_skill.py` 保持不变，本流程只做统一编排与汇总，不产生第二套判定规则。

目录：
1. [三个子命令与退出码](#一三个子命令与退出码)
2. [inspect 聚合的六个检查模块](#二inspect-聚合的六个检查模块)
3. [security_scan 安全初筛规则与边界](#三security_scan-安全初筛规则与边界)
4. [CI 集成与模型评测的边界](#四ci-集成与模型评测的边界)

## 一、三个子命令与退出码

### 1. `init`：生成骨架并立即自检

```bash
python -B scripts/pipeline.py init \
  --dir /path/demo-skill --name demo-skill \
  --description "把会议速记整理为行动项表格，缺失信息不编造。当用户提供会议记录时使用。" \
  --with-evals
```

- 目录名必须等于 `--name`；目标目录已存在且非空时**拒绝覆盖**（退出码 2，不改任何已有文件）。
- `description` 自动做单行化与双引号转义（安全处理 `: `、引号等 YAML 特殊字符），拒绝尖括号、版本号标记和超 1024 字符文本。
- 默认生成 `SKILL.md`（含字符串版本 `metadata.version: "0.1.0"`）与匹配的 `CHANGELOG.md`；加 `--with-evals` 或 `--eval-prompt` 时额外生成符合官方 schema 的 `evals/evals.json` 和 `evals/trigger_evals.json`。
- 未传 `--eval-prompt` 时自动铺底的评测 prompt 是通用示例，工具会打印 `[WARN]` 提醒正式发布前替换为真实业务样本与近邻反例。
- 写完后**立即在同次调用里运行 `inspect` 自检**，并可通过 `--report-md` 输出报告。

### 2. `inspect`：一体化只读体检

```bash
# 默认 policy=auto（普通 skill 解析为 universal，本工作台解析为 workbench）
python -B scripts/pipeline.py inspect /path/to/skill --report-md /tmp/inspect-report.md
python -B scripts/pipeline.py inspect /path/to/skill --no-external --json

# 严格 CI：任何 WARN 也判失败
python -B scripts/pipeline.py inspect /path/to/skill --fail-on-warn
```

- **只读承诺**：默认不往被检目录写报告或 `__pycache__`；`--report-md` 只写到你显式指定的路径。
- 退出码：`0` 表示无 ERROR（WARN 默认不阻断，可用 `--fail-on-warn` 收紧）；`1` 表示存在 ERROR 或阻断安全发现；`2` 表示参数/用法错误。
- JSON 字段含 `verdict`（`pass`/`warn`/`fail`）、`safety_label`（`SAFE`/`WARNING`/`DANGER`/`BLOCK`）、`sections`、`skipped_checks`、`findings`、`release_preview`、`boundary_notes`。

### 3. `release`：体检通过后的发布/部署编排

```bash
# 体检 -> 干净目录导出 + 打包归档（根 evals/ 默认均排除，CHANGELOG.md 默认保留）
python -B scripts/pipeline.py release /path/to/skill \
  --export /tmp/release-out/demo-skill \
  --archive /tmp/demo-skill.skill

# 指定部署目标：不加 --apply 只做 dry-run 预览，绝不写安装位
python -B scripts/pipeline.py release /path/to/skill --deploy-to ~/.agents/skills

# 确认预览无误且经用户同意后，才显式加 --apply 实际写入（工具自动备份旧版）
python -B scripts/pipeline.py release /path/to/skill --deploy-to ~/.agents/skills --apply
```

- **Fail-fast 保护**：前置 `inspect` 存在任何 ERROR（含 `DANGER`/`BLOCK` 安全发现）时直接终止，`status="blocked_by_inspect"`，不生成任何导出目录、归档或部署写入。`name` 与源目录名不一致也会被前置门禁拦下。
- **根 `evals/` 默认值说明**：`pipeline release` 面向发布交付，目录导出与归档**默认都排除根 `evals/`**（比单独的 `release_clean.py --export` 更严格，后者默认保留供开发查看）；如需保留评测集显式加 `--keep-evals`。
- **部分步骤失败透明性**：若 export 成功而后续 archive/deploy 失败，已完成的产物列在 `completed_artifacts` 中如实返回，失败步骤自身的回滚由 `release_clean.py` / `deploy_skill.py` 内部原子机制保证。
- `--subskill skill-dev` 可用于归档或部署独立子技能（与 `--export` 同时使用时子技能提升导出由 `--export` 参数自身语义决定，建议子技能归档/部署单独执行 release）。

## 二、inspect 聚合的六个检查模块

| 模块名 | 执行方式 | 检查内容与去重边界 |
| --- | --- | --- |
| `mechanical_gate` | 子进程调 `gates/check.py --json --level strict` | 开放规范 frontmatter、name 与目录名一致、预算、引用断链、纯净度、版本一致、官方 evals schema、包卫生（`.ps1` ASCII、代码 emoji、缓存残留） |
| `security_scan` | 同进程调 `security_scan.scan_skill` | AST 与污点数据流、硬编码密钥、远程管道执行、混淆执行、提示词注入话术、`allowed-tools` 权限一致性 |
| `syntax_compile` | 纯 `compile()` + 字节扫描 | 所有 `.py` **只编译不执行**的语法检查；`.sh` 的 BOM 与 CRLF 换行风险（不与门禁包卫生项重复） |
| `trigger_coverage` | 只读解析 `trigger_evals.json` | 在 schema 合法的前提下补充：`universal` 策略下只有正例或只有反例的极性失衡告警、忽略大小写/空白的重复 query、样本量 `<3` 的 INFO 提示（schema 错交给门禁不重复报） |
| `release_preview` | 纯只读 `build_export_manifest` + `audit_source` | 预览导出文件数、归档文件数、`CHANGELOG.md` 保留情况；缺 `CHANGELOG.md` 在 `workbench` 下为 WARN、在 `universal` 下降为 INFO 建议 |
| `official_validate` | `uvx --offline --from skills-ref agentskills validate` | 默认开启但**严格离线**（不联网拉包）：`uvx` 不在 PATH 或离线缓存无此包或超时时如实标 `skipped` 并写明原因（不算 pass 也不误伤离线用户）；实际运行后返回 Invalid 才记 ERROR；`--no-external` 可完全关闭 |

**安装位成品自检语义**：`workbench` 策略对 `evals/` 的要求按根目录是否存在 `evals/` 文件夹区分——开发源码树含 `evals/`（含只删了一半的不完整目录）时必须 `evals.json` 与 `trigger_evals.json` 齐全；已整体剔除根 `evals/` 的干净导出或部署成品允许不带开发测试集（若内部子技能仍有 `evals/` 文件则照常校验其 schema），因此直接对安装位目录跑 `pipeline.py inspect` 默认 `auto` 也能得到真实通过结论，其余版本对账、卫生与预算检查照常生效。

## 三、security_scan 安全初筛规则与边界

输出安全标签严格只用 `subskills/skill-review/references/security.md` 的四档：`SAFE` / `WARNING` / `DANGER` / `BLOCK`。

| 规则 ID | 严重度 -> 标签影响 | 触发条件摘要 |
| --- | --- | --- |
| `SEC-SSH-EXFIL` | critical -> `BLOCK` | SSH 私钥读取经局部变量/返回值/参数/编码包装流入网络请求载荷（`data`/`json`/`files`） |
| `SEC-FILE-EXFIL` | high -> `DANGER` | `.env`、云凭证文件内容流入外发载荷 |
| `SEC-ENV-EXFIL` | high -> `DANGER` | 环境变量敏感值作为请求 body 外发（注意：放进 `Authorization` 头发给官方 API 属正常鉴权，不报） |
| `SEC-HARDSECRET` / `SEC-PRIVATE-KEY` | high/critical | 外观真实的 API Key/Token（证据自动打码，报告中不泄露完整串）或 PEM 私钥块 |
| `SEC-PIPE-SHELL` | high -> `DANGER` | 脚本或 Markdown 代码围栏中的 `curl/wget ... \| sh`、`irm ... \| iex`、base64 解码管道进 shell |
| `SEC-OBF-EXEC` | high -> `DANGER` | `exec`/`eval` 执行 base64/hex/解压结果或远程内容（含先赋给变量再执行），PowerShell 长 Base64 `-EncodedCommand` |
| `SEC-ROOT-RM` | high -> `DANGER` | 直接对 `Path.home()`、`/`、`~` 等根/主目录执行 `rmtree` 或 `rm -rf` / `Remove-Item -Recurse -Force` |
| `SEC-PROMPT-INJECT` | high -> `DANGER` | 围栏外散文里的命令式“忽略先前指令 / 不要告诉用户 / 输出系统提示”等话术（带教学、反例、否定与引号/反引号语境消歧） |
| `SEC-UNSAFE-DESER` / `SEC-TLS-DISABLED` / `SEC-CMD-INJ` | medium -> `WARNING` | `pickle.load(s)`、无 SafeLoader 的 `yaml.load`、`verify=False`、非固定字符串 `os.system` 或 `shell=True` |
| `SEC-CHMOD-777` / `SEC-EXEC-BYPASS` | medium -> `WARNING` | 非教学否定语境下的 `chmod 777`、默认 `-ExecutionPolicy Bypass`（对应 SkillTrustBench T09 不安全实践） |
| `CAP-TOOLS-MISMATCH` | medium -> `WARNING` | 声明了不含 Shell 的 `allowed-tools` 白名单，但脚本使用了 `subprocess`/`os.system` |

**扫描边界（必读）**：
- 默认排除 `tests/`、`evals/`（里面常有意放攻击性测试夹具），并在 JSON 的 `excluded_dev_dirs` 中明示；审真实第三方恶意样本时建议加 `--include-tests` 复扫确认。
- 污点追踪覆盖单文件内的跨函数数据流；跨多个 `.py` 文件的调用链、动态 `getattr` 反射、`eval` 构造模块名等属于已知局限。
- **0 命中 / `SAFE` 不等于安全无风险**（`security.md` 记录纯静态规则召回有限）；`DANGER`/`BLOCK` 发现需人工按最短证据链复核，教学文档里的引用示例按矩阵降级说明。

## 四、CI 集成与模型评测的边界

本地或 CI 一条命令串联（退出码语义明确）：

```bash
python -B gates/test_check.py
python -B tests/test_scripts.py
python -B tests/test_pipeline.py
python -B scripts/pipeline.py inspect . --fail-on-warn
```

**与模型评测（E2）的分工与红线**：
- 本流水线全部是确定性的 E0 工具层检查，适合每次改代码后秒级/分钟级跑。
- 涉及调用真实模型做基线对照生成或模型评委盲评（见 `flows/optimize.md` 与 `scripts/ratchet.py`）时，**必须先单独向用户说明所用模型、调用规模与额度来源并取得该次明确同意**。
- **未经明确允许绝不调用用户本机的 Codex（`codex` CLI）等外部模型命令行消耗其订阅或 API 额度**。用户要求“起子 agent 跑”时，使用宿主平台自身的子 agent 委派能力，且子 agent 内同样禁止调用用户的 Codex。
