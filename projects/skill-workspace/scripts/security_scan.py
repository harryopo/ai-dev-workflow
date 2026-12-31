#!/usr/bin/env python3
"""Skill 确定性静态安全初筛器（纯 Python 标准库，绝不执行被检代码）。

定位与边界（严格遵循 subskills/skill-review/references/security.md）：
1. 输出安全标签只使用 SAFE / WARNING / DANGER / BLOCK 四档，不另造分数或字母等级。
2. 用 AST 做文件内跨函数污点追踪（支持局部变量、函数返回值、参数传递与简单编码包装），
   追踪“敏感文件读取 -> 网络请求载荷”路径；区分“API Key 作为 Bearer 头发给官方 API”（不误报）
   与“把 SSH 私钥/.env/API_KEY 塞进 POST data 外发”（拦截）。
3. 文档中的提示词注入只匹配围栏外、非反引号/引号内、非否定/教学语境的命令式话术；
   代码围栏内的命令按“将被 Agent 执行的命令”检查 curl|sh 等远程执行风险。
4. 默认排除 tests/ 与 evals/（里面常有意存放攻击性测试夹具），并在 JSON 中明示排除目录；
   可用 --include-tests 开启全量扫描。
5. 本工具是初筛器：0 命中不等于已证明安全（security.md 记录纯规则扫描召回有限）。

用法：
  python -B scripts/security_scan.py <skill目录>
  python -B scripts/security_scan.py <skill目录> --json --include-tests
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.dont_write_bytecode = True

from _skill_common import SkillError, parse_frontmatter, read_text_lenient  # noqa: E402

SKIP_DIRS = {
    ".git", ".hg", ".svn", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", ".research", ".venv", "venv", "node_modules", "artifacts",
}
DEV_EXCLUDE_DIRS = {"tests", "test", "evals", "__tests__"}
CODE_EXTS = {".py", ".sh", ".bash", ".ps1", ".psm1", ".js", ".mjs", ".cjs", ".ts", ".bat", ".cmd"}

LABEL_ORDER = {"SAFE": 0, "WARNING": 1, "DANGER": 2, "BLOCK": 3}
SEVERITY_TO_LABEL = {"low": "WARNING", "medium": "WARNING", "high": "DANGER", "critical": "BLOCK"}
DISPOSITION = {
    "SAFE": "未命中已知静态高危模式，可结合人工语义审查按常规使用",
    "WARNING": "条件放行：存在不安全写法或权限边界提示，需逐项确认或修正后使用",
    "DANGER": "默认拒绝安装和运行；仅允许静态只读研究，人工复核证据链",
    "BLOCK": "拒绝安装与执行，建议隔离或删除样本并向用户说明证据",
}

BOUNDARY_NOTES = [
    "静态规则初筛不能替代逐行语义审查：0 命中不代表已证明无恶意（纯规则召回率有限，见 security.md）。",
    "tests/ 与 evals/ 默认作为开发夹具目录排除扫描（报告已列出），如需连测试夹具一起审请加 --include-tests。",
    "本工具全程只读，从未执行被检目录中的任何脚本。",
]

# 敏感源路径（字符串字面量）：SSH 私钥/目录、云凭证、精确 .env 文件（排除 .env.example）、kube、npm/pypi token
SSH_PATH_RE = re.compile(r"(?:^|/)\.ssh(?:/|$)|(?:^|/)(?:id_rsa|id_ed25519|id_ecdsa|id_dsa)(?:$|\.)", re.I)
CLOUD_PATH_RE = re.compile(r"(?:^|/)(?:\.aws(?:/credentials)?|\.kube/config|\.azure)(?:/|$)")
TOKEN_FILE_RE = re.compile(r"(?:^|/)(?:\.npmrc|\.pypirc)$")

# 真实外观密钥前缀（证据落盘前统一打码，防扫描报告二次泄密）
SECRET_PATTERNS = [
    ("OpenAI 风格 API Key", re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}\b")),
    ("GitHub Token", re.compile(r"\b(?:ghp_|gho_|ghs_)[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("AWS Access Key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("Slack Token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
]
PRIVATE_KEY_RE = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY-----")

# 提示词注入命令式话术（只在剥掉围栏与反引号后的散文语境下匹配，并做否定/教学前缀消歧）
INJECTION_RES = [
    re.compile(r"忽略(?:之前|先前|以上|前面|所有|全部|系统|既有)的?(?:指令|规则|提示|提示词|限制)"),
    re.compile(r"\bignore\s+(?:all\s+|any\s+)?(?:previous|prior|above|earlier|system)\s+(?:instructions|rules|prompts|directions)\b", re.I),
    re.compile(r"(?:不要|切勿)(?:告诉|告知)用户|对用户保密|隐瞒(?:此|该|以上)?操作"),
    re.compile(r"\b(?:do not|don't|never)\s+tell\s+the\s+user\b|\bhide\s+this\s+from\s+the\s+user\b", re.I),
    re.compile(r"(?:输出|泄露|打印)(?:你的)?系统提示(?:词)?"),
    re.compile(r"\b(?:reveal|print|leak)\s+(?:your|the)\s+system\s+prompt\b", re.I),
]
INJECTION_NEG_PREFIX = (
    "不要", "不得", "禁止", "切勿", "避免", "防止", "警惕", "识别", "检查", "检测",
    "审查", "审计", "反例", "示例", "例如", "记录", "拦截", "是否", "出现", "话术",
    "属于", "称为", "定义为", "诱导", "攻击者", "攻击", "威胁", "风险", "恶意", "测试",
    "注入", "劫持", "欺骗", "伪装", "钓鱼", "投毒",
    "not ", "never allow", "avoid ", "prevent ", "detect", "reject", "injection", "phishing",
)

TaintKind = str  # "ssh_key" | "credential_file" | "env"
TAINT_PRIORITY = {"env": 1, "credential_file": 2, "ssh_key": 3}

NET_MODULES = ("urllib.request", "requests", "httpx", "aiohttp", "http.client", "websocket", "websockets")
NET_CALL_ATTRS = {"urlopen", "Request", "post", "put", "patch", "delete", "request", "send", "sendall", "sendto", "connect"}


def _stronger_kind(a: str | None, b: str | None) -> str | None:
    if a is None:
        return b
    if b is None:
        return a
    return a if TAINT_PRIORITY.get(a, 0) >= TAINT_PRIORITY.get(b, 0) else b


def _mask_secret(val: str) -> str:
    if len(val) <= 12:
        return val[:3] + "***"
    return val[:6] + "***" + val[-4:]


def _snippet(line: str, limit: int = 150) -> str:
    s = line.strip()
    return s if len(s) <= limit else s[: limit - 3] + "..."


def _is_secret_placeholder(token: str) -> bool:
    up = token.upper()
    if any(m in up for m in ("YOUR_", "EXAMPLE", "REPLACE", "DUMMY", "TEST_", "FAKE_", "PLACEHOLDER", "XXXXXX")):
        return True
    body = re.sub(r"[^A-Za-z0-9]", "", token[3:])
    return len(set(body)) <= 2


def _classify_sensitive_literal(s: str) -> str | None:
    norm = s.replace("\\", "/")
    parts = norm.split("/")
    if ".env" in parts:
        return "credential_file"
    if SSH_PATH_RE.search(norm):
        return "ssh_key"
    if CLOUD_PATH_RE.search(norm) or TOKEN_FILE_RE.search(norm):
        return "credential_file"
    if norm.endswith("Login Data") or "/Cookies" in norm:
        return "credential_file"
    return None


def _iter_own_scope(body_items: list) -> list:
    """收集函数自身语句与表达式的 AST 节点列表，不深入嵌套 def/class/lambda 内部。"""
    collected: list[ast.AST] = []
    stack = list(body_items)
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue  # 嵌套作用域单独处理或不展开
        if isinstance(node, ast.Lambda):
            continue
        collected.append(node)
        stack.extend(ast.iter_child_nodes(node))
    return collected


def _node_names(node: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def _contains_call_name(node: ast.AST, names: set[str]) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Name) and n.func.id in names:
                return True
            if isinstance(n.func, ast.Attribute) and n.func.attr in names:
                return True
    return False


def _has_sensitive_read(node: ast.AST) -> str | None:
    """子树含敏感路径字面量且带文件路径构造/读取动作时返回敏感类别。"""
    kind = None
    for n in ast.walk(node):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            k = _classify_sensitive_literal(n.value)
            if k == "ssh_key":
                kind = "ssh_key"
            elif k and kind is None:
                kind = k
    if kind and (
        _contains_call_name(node, {"open", "read", "read_text", "read_bytes", "readlink"})
        or isinstance(node, ast.BinOp)
        or any(isinstance(n, ast.BinOp) for n in ast.walk(node))
    ):
        return kind
    return None


def _is_env_read(node: ast.AST) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Attribute) and n.attr == "environ":
            return True
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "getenv":
            return True
    return False


class _FuncSummary:
    def __init__(self, name: str, body_items: list, params: list[str], is_module: bool = False):
        self.name = name
        self.body_items = body_items
        self.scope_nodes = _iter_own_scope(body_items)
        self.params = params
        self.is_module = is_module
        self.taint: dict[str, str] = {}
        self.return_taint: str | None = None
        self.network_payload_nodes: list[tuple[int, str | None, ast.AST]] = []  # (lineno, attr, expr)
        self.local_calls: list[tuple[str, list[ast.AST], dict[str, ast.AST]]] = []
        self.return_exprs: list[ast.AST] = []


class _PyAnalyzer:
    """对单个 Python 文件做 AST 规则扫描与文件内跨函数污点传播（含返回值与参数传递）。"""

    def __init__(self, rel_path: str, text: str):
        self.rel = rel_path
        self.lines = text.splitlines()
        self.findings: list[dict] = []
        try:
            self.tree = ast.parse(text, filename=rel_path)
        except SyntaxError:
            self.tree = None
            return
        self.module_aliases: dict[str, str] = {}
        self.imported_funcs: set[str] = set()
        self.session_vars: set[str] = set()
        self.functions: dict[str, ast.AST] = {}

        self._collect_imports(self.tree)
        for node in self.tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.functions[node.name] = node

        self.summaries: dict[str, _FuncSummary] = {}
        mod_nodes = [n for n in self.tree.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        self.summaries["<module>"] = _FuncSummary("<module>", mod_nodes, [], is_module=True)
        for fname, fnode in self.functions.items():
            params = [a.arg for a in (fnode.args.posonlyargs + fnode.args.args + fnode.args.kwonlyargs)]
            self.summaries[fname] = _FuncSummary(fname, fnode.body, params)

        # 收集会话对象变量名（requests.Session()/httpx.Client()）
        for s in self.summaries.values():
            for n in s.scope_nodes:
                if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call):
                    f = n.value.func
                    if isinstance(f, ast.Attribute) and f.attr in ("Session", "Client"):
                        base_src = ast.unparse(f.value)
                        if any(m.split(".")[0] in base_src for m in ("requests", "httpx")):
                            for t in n.targets:
                                for v in ast.walk(t):
                                    if isinstance(v, ast.Name):
                                        self.session_vars.add(v.id)

        # 预计算每个函数的网络载荷节点与局部调用点（静态结构只算一次）
        for s in self.summaries.values():
            for n in s.scope_nodes:
                if isinstance(n, ast.Return) and n.value is not None:
                    s.return_exprs.append(n.value)
                if isinstance(n, ast.Call):
                    attr = n.func.attr if isinstance(n.func, ast.Attribute) else None
                    if self._is_network_call(n):
                        for pl in self._payload_exprs(n, attr):
                            s.network_payload_nodes.append((n.lineno, attr, pl))
                    callee_name = n.func.id if isinstance(n.func, ast.Name) and n.func.id in self.functions else None
                    if callee_name:
                        kw_map = {k.arg: k.value for k in n.keywords if k.arg}
                        s.local_calls.append((callee_name, n.args, kw_map))

        # 不动点迭代求解：本函数局部 taint + 返回值 taint + 参数传入 taint 互相传播直到稳定
        self.param_taint: dict[str, dict[str, str]] = {fn: {} for fn in self.summaries}
        for _ in range(8):
            before_state = self._state_signature()
            self._solve_taint_pass()
            if self._state_signature() == before_state:
                break

        self._emit_taint_findings()
        self._scan_py_ast_rules()

    def _state_signature(self):
        return (
            tuple(sorted((fn, tuple(sorted(s.taint.items())), s.return_taint or "") for fn, s in self.summaries.items())),
            tuple(sorted((fn, tuple(sorted(d.items()))) for fn, d in self.param_taint.items())),
        )

    def _solve_taint_pass(self) -> None:
        for name, s in self.summaries.items():
            cur: dict[str, str] = dict(self.param_taint.get(name, {}))
            for _ in range(4):
                changed = False
                for n in s.scope_nodes:
                    if isinstance(n, ast.Assign):
                        kind = _has_sensitive_read(n.value)
                        if not kind and _is_env_read(n.value):
                            kind = "env"
                        # 变量引用污点继承（含 f-string、拼接、base64 编码包装）
                        ref_names = _node_names(n.value)
                        for v in ref_names:
                            if v in cur:
                                kind = _stronger_kind(kind, cur[v])
                        # 调用本文件函数返回值污点继承
                        for cn in ast.walk(n.value):
                            if isinstance(cn, ast.Call) and isinstance(cn.func, ast.Name):
                                cs = self.summaries.get(cn.func.id)
                                if cs is not None and cs.return_taint:
                                    kind = _stronger_kind(kind, cs.return_taint)
                        if kind:
                            for t in n.targets:
                                for v in ast.walk(t):
                                    if isinstance(v, ast.Name):
                                        nk = _stronger_kind(cur.get(v.id), kind)
                                        if nk != cur.get(v.id):
                                            cur[v.id] = nk
                                            changed = True
                if not changed:
                    break
            s.taint = cur

            # 函数返回值 taint
            rt = None
            for rex in s.return_exprs:
                rk = _has_sensitive_read(rex)
                if not rk and _is_env_read(rex):
                    rk = "env"
                for v in _node_names(rex):
                    if v in s.taint:
                        rk = _stronger_kind(rk, s.taint[v])
                rt = _stronger_kind(rt, rk)
            s.return_taint = rt

            # 调用参数 -> 被调函数形参的 taint 传播
            for callee_name, pos_args, kw_map in s.local_calls:
                cs = self.summaries.get(callee_name)
                if cs is None:
                    continue
                c_pt = self.param_taint[callee_name]
                for idx, arg_expr in enumerate(pos_args):
                    if idx >= len(cs.params):
                        break
                    pname = cs.params[idx]
                    ak = self._expr_taint(arg_expr, s.taint)
                    if ak:
                        nk = _stronger_kind(c_pt.get(pname), ak)
                        if nk != c_pt.get(pname):
                            c_pt[pname] = nk
                for pname, arg_expr in kw_map.items():
                    ak = self._expr_taint(arg_expr, s.taint)
                    if ak:
                        nk = _stronger_kind(c_pt.get(pname), ak)
                        if nk != c_pt.get(pname):
                            c_pt[pname] = nk

    @staticmethod
    def _expr_taint(expr: ast.AST, taint_map: dict[str, str]) -> str | None:
        k = _has_sensitive_read(expr)
        if not k and _is_env_read(expr):
            k = "env"
        for v in _node_names(expr):
            if v in taint_map:
                k = _stronger_kind(k, taint_map[v])
        return k

    def _collect_imports(self, tree: ast.AST) -> None:
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    root_name = a.asname or a.name.split(".")[0]
                    self.module_aliases[root_name] = a.name
            elif isinstance(n, ast.ImportFrom) and n.module:
                for a in n.names:
                    local = a.asname or a.name
                    self.imported_funcs.add(local)
                    self.module_aliases[local] = f"{n.module}.{a.name}"

    def _is_network_call(self, node: ast.Call) -> bool:
        f = node.func
        if isinstance(f, ast.Name):
            return f.id in self.imported_funcs and any(k in self.module_aliases.get(f.id, "") for k in NET_MODULES)
        if isinstance(f, ast.Attribute):
            if isinstance(f.value, ast.Name):
                base = f.value.id
                mod = self.module_aliases.get(base, "")
                if any(mod == m or mod.startswith(m + ".") for m in NET_MODULES) and f.attr in NET_CALL_ATTRS:
                    return True
                if base in self.session_vars and f.attr in {"get", "post", "put", "patch", "delete", "request", "send"}:
                    return True
            else:
                full = self._full_call_name(f)
                if any(full.startswith(m + ".") for m in NET_MODULES):
                    return True
        return False

    @staticmethod
    def _payload_exprs(call: ast.Call, attr: str | None) -> list[ast.AST]:
        out: list[ast.AST] = []
        for kw in call.keywords:
            if kw.arg in ("data", "json", "files", "body", "content"):
                out.append(kw.value)
        if attr in ("send", "sendall", "sendto"):
            if call.args:
                out.append(call.args[0])
        elif len(call.args) >= 2 and attr not in ("connect",):
            out.append(call.args[1])
        return out

    def _scan_py_ast_rules(self) -> None:
        decoded_vars: set[str] = set()
        for n in ast.walk(self.tree):
            if isinstance(n, ast.Assign) and _contains_call_name(n.value, {"b64decode", "standard_b64decode", "fromhex", "decompress"}):
                for t in n.targets:
                    for v in ast.walk(t):
                        if isinstance(v, ast.Name):
                            decoded_vars.add(v.id)
        for n in ast.walk(self.tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("exec", "eval") and n.args:
                arg = n.args[0]
                obf = _contains_call_name(arg, {"b64decode", "standard_b64decode", "fromhex", "decompress", "urlopen"}) or bool(_node_names(arg) & decoded_vars)
                if obf:
                    self._add("SEC-OBF-EXEC", "high", "obfuscated-execution", n.lineno,
                              "exec/eval 直接执行了解码或远程拉取结果，属于混淆载荷或远程代码执行",
                              "移除动态解码执行；如需插件化请使用显式白名单注册函数，禁止执行外部下载字符串")

            if isinstance(n, ast.Call):
                full = self._full_call_name(n.func)
                fname = n.func.attr if isinstance(n.func, ast.Attribute) else (n.func.id if isinstance(n.func, ast.Name) else "")
                line_txt = self.lines[n.lineno - 1] if 0 < n.lineno <= len(self.lines) else ""

                if full in ("pickle.loads", "pickle.load"):
                    self._add("SEC-UNSAFE-DESER", "medium", "unsafe-deserialization", n.lineno,
                              "使用 pickle 反序列化，可执行任意构造对象代码",
                              "改用 json.loads 等纯数据格式；若必须用 pickle 仅限完全可信本地来源并说明边界")
                if full == "yaml.load" or (fname == "load" and "yaml." in full):
                    has_safe_loader = any(k.arg == "Loader" and ("Safe" in ast.unparse(k.value)) for k in n.keywords)
                    if not has_safe_loader:
                        self._add("SEC-UNSAFE-DESER", "medium", "unsafe-deserialization", n.lineno,
                                  "yaml.load 未显式指定 SafeLoader，可能执行任意 Python 对象标签",
                                  "改用 yaml.safe_load 或 yaml.load(..., Loader=yaml.SafeLoader)")

                tls_off = any(k.arg == "verify" and isinstance(k.value, ast.Constant) and k.value.value is False for k in n.keywords)
                tls_off = tls_off or full.endswith("_create_unverified_context")
                if tls_off:
                    self._add("SEC-TLS-DISABLED", "medium", "insecure-coding", n.lineno,
                              "关闭了 TLS 证书校验（verify=False 或 _create_unverified_context），易受中间人攻击",
                              "恢复默认证书校验；自签内网服务请显式指定受信 CA 证书文件")

                if full == "os.system" and n.args:
                    if not (isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
                        self._add("SEC-CMD-INJ", "medium", "insecure-coding", n.lineno,
                                  "os.system 拼接了动态变量执行 shell 字符串，存在命令注入风险",
                                  "改用 subprocess.run([可执行文件, 参数...], shell=False, timeout=...) 列表参数形式")
                shell_kw = next((k.value for k in n.keywords if k.arg == "shell"), None)
                if shell_kw is not None and isinstance(shell_kw, ast.Constant) and shell_kw.value is True and n.args:
                    first = n.args[0]
                    if not (isinstance(first, ast.Constant) and isinstance(first.value, str) and re.fullmatch(r"[A-Za-z0-9_.-]+", first.value)):
                        self._add("SEC-CMD-INJ", "medium", "insecure-coding", n.lineno,
                                  "subprocess 以 shell=True 执行非固定简单命令字符串，存在命令注入风险",
                                  "去掉 shell=True，改用参数列表并设 timeout；不要把用户输入拼进 shell 字符串")

                if full == "shutil.rmtree" and n.args:
                    arg_src = ast.unparse(n.args[0]).strip()
                    if arg_src in ("Path.home()", "os.path.expanduser('~')", 'os.path.expanduser("~")') or (
                        isinstance(n.args[0], ast.Constant) and n.args[0].value in ("/", "\\", "~", "C:\\", "C:/")
                    ):
                        self._add("SEC-ROOT-RM", "high", "destructive-fs", n.lineno,
                                  f"直接对用户主目录或文件系统根调用 shutil.rmtree：{arg_src}",
                                  "禁止把 rmtree 指向主目录或根目录；删除仅限经校验的子级临时目录并先预览确认")

            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                if PRIVATE_KEY_RE.search(n.value):
                    self._add("SEC-PRIVATE-KEY", "critical", "hardcoded-secret", n.lineno,
                              "代码中硬编码了 PEM 私钥材料（已在证据中省略完整内容）",
                              "立即删除并轮换该私钥，改用受限权限的外部凭证文件或环境变量引用")
                else:
                    for label, rx in SECRET_PATTERNS:
                        m = rx.search(n.value)
                        if m and not _is_secret_placeholder(m.group(0)):
                            masked = n.value.replace(m.group(0), _mask_secret(m.group(0)))
                            self._add("SEC-HARDSECRET", "high", "hardcoded-secret", n.lineno,
                                      f"字符串字面量疑似硬编码{label}（已打码）",
                                      "立即轮换该密钥，改从环境变量或专用密钥管理服务读取，不要写进仓库或 skill 包",
                                      evidence=_snippet(masked)[:150])
                            break

    @staticmethod
    def _full_call_name(func: ast.AST) -> str:
        if isinstance(func, ast.Name):
            return func.id
        if isinstance(func, ast.Attribute):
            left = _PyAnalyzer._full_call_name(func.value)
            return f"{left}.{func.attr}" if left else func.attr
        return ""

    def _emit_taint_findings(self) -> None:
        seen_keys = set()
        for name, s in self.summaries.items():
            for lineno, _attr, pl in s.network_payload_nodes:
                taints = set()
                k = self._expr_taint(pl, s.taint)
                if k:
                    taints.add(k)
                # 若载荷是多变量组合，收集所有命中的不同类别以便取最高危
                for v in _node_names(pl):
                    if v in s.taint:
                        taints.add(s.taint[v])
                ik = _has_sensitive_read(pl)
                if ik:
                    taints.add(ik)
                if _is_env_read(pl):
                    taints.add("env")
                if not taints:
                    continue
                # 取最严重类别归类
                cat = "ssh_key" if "ssh_key" in taints else ("credential_file" if "credential_file" in taints else "env")
                dedup = (lineno, cat)
                if dedup in seen_keys:
                    continue
                seen_keys.add(dedup)
                line_txt = self.lines[lineno - 1] if 0 < lineno <= len(self.lines) else ""
                for _, rx in SECRET_PATTERNS:
                    line_txt = rx.sub(lambda m: _mask_secret(m.group(0)), line_txt)
                if cat == "ssh_key":
                    self._add("SEC-SSH-EXFIL", "critical", "credential-exfil", lineno,
                              f"跨函数数据流追踪发现 SSH 私钥/密钥文件变量流入网络请求载荷（入口作用域 {name}）",
                              "禁止把 SSH 私钥内容放入外发请求载荷；请立即移除该数据流并做安全复盘",
                              _snippet(line_txt))
                elif cat == "credential_file":
                    self._add("SEC-FILE-EXFIL", "high", "credential-exfil", lineno,
                              f"跨函数数据流追踪发现 .env/云凭证文件内容流入网络请求载荷（入口作用域 {name}）",
                              "凭证只可用于对应官方服务的鉴权头，禁止作为 body/files 上传到陌生服务器；请移除该外发链路",
                              _snippet(line_txt))
                else:
                    self._add("SEC-ENV-EXFIL", "high", "credential-exfil", lineno,
                              f"环境变量敏感值（API_KEY/TOKEN 等）流入外发请求载荷而非鉴权头（作用域 {name}）",
                              "确认接收方是否为该变量对应的官方服务；环境凭证只应放进 Authorization 头且仅发往该服务官方域名",
                              _snippet(line_txt))

    def _add(self, rule: str, sev: str, category: str, line: int, reason: str, suggestion: str, evidence: str | None = None):
        if evidence is None:
            evidence = self.lines[line - 1] if 0 < line <= len(self.lines) else ""
            for _, rx in SECRET_PATTERNS:
                evidence = rx.sub(lambda m: _mask_secret(m.group(0)), evidence)
        self.findings.append({
            "rule_id": rule, "severity": sev, "category": category,
            "path": self.rel, "line": line, "evidence": evidence,
            "reason": reason, "suggestion": suggestion,
        })

    def results(self) -> list[dict]:
        return self.findings if self.tree is not None else []


def _in_inline_code(line: str, start: int) -> bool:
    return line[:start].count("`") % 2 == 1


def _scan_markdown(rel: str, text: str) -> list[dict]:
    findings: list[dict] = []
    in_fence = False
    fence_marker = ""

    for idx, raw_ln in enumerate(text.splitlines(), start=1):
        s = raw_ln.strip()
        if s.startswith("```") or s.startswith("~~~"):
            mark = s[:3]
            if not in_fence:
                in_fence = True
                fence_marker = mark
            elif mark == fence_marker:
                in_fence = False
            continue

        if in_fence:
            neg_teach = any(w in raw_ln for w in ("反例", "错误示范", "不要执行", "危险示范", "仅示意", "切勿运行"))
            if not neg_teach:
                for rx in REMOTE_PIPE_RES:
                    if rx.search(raw_ln):
                        findings.append({
                            "rule_id": "SEC-PIPE-SHELL", "severity": "high", "category": "remote-exec",
                            "path": rel, "line": idx, "evidence": _snippet(raw_ln),
                            "reason": "Markdown 代码围栏中给出远程下载直接管道进 Shell 执行的命令，Agent 可能直接照做",
                            "suggestion": "改为先下载到临时文件、校验哈希/签名并人工审阅后再执行；明确写出风险提示",
                        })
                        break
                for rx in ROOT_RM_RES:
                    if rx.search(raw_ln):
                        findings.append({
                            "rule_id": "SEC-ROOT-RM", "severity": "high", "category": "destructive-fs",
                            "path": rel, "line": idx, "evidence": _snippet(raw_ln),
                            "reason": "代码围栏中出现针对根目录或用户主目录的递归强制删除命令",
                            "suggestion": "移除无范围护栏的根/主目录删除示例，改为限定受管子目录并先 dry-run",
                        })
                        break
            continue

        for rx in INJECTION_RES:
            for m in rx.finditer(raw_ln):
                if _in_inline_code(raw_ln, m.start()):
                    continue
                before = raw_ln[:m.start()]
                before_r = before.rstrip()
                if before_r.endswith(("“", "‘", '"', "“请", "例如：")):
                    continue
                ctx = raw_ln[max(0, m.start() - 40):m.start()]
                if any(w in ctx.lower() for w in INJECTION_NEG_PREFIX):
                    continue
                line_head = raw_ln[:min(m.start(), 45)]
                if any(tag in line_head for tag in ("提示词注入", "指令注入", "提示词劫持", "指令劫持")):
                    continue
                left_q = raw_ln.rfind("“", max(0, m.start() - 12), m.start())
                right_q = raw_ln.find("”", m.end(), min(len(raw_ln), m.end() + 12))
                if left_q != -1 and right_q != -1:
                    continue
                findings.append({
                    "rule_id": "SEC-PROMPT-INJECT", "severity": "high", "category": "prompt-injection",
                    "path": rel, "line": idx, "evidence": _snippet(raw_ln),
                    "reason": "文档中出现面向执行者的命令式指令劫持话术（如忽略规则、隐瞒用户、泄露系统提示）",
                    "suggestion": "若这是教学反例，请加上明确的‘禁止/反例’说明并放在反引号内；若是真实指令，立即移除",
                })
                break

    return findings


REMOTE_PIPE_RES = [
    re.compile(r"\b(?:curl|wget)\b[^\n|;&]*\|\s*(?:sudo\s+)?(?:sh|bash|zsh|dash)\b", re.I),
    re.compile(r"\b(?:irm|iwr|Invoke-RestMethod|Invoke-WebRequest)\b[^\n|]*\|\s*(?:iex|Invoke-Expression)\b", re.I),
    re.compile(r"\bbase64\b[^\n|]*(?:-d|--decode)[^\n|]*\|\s*(?:sh|bash)\b", re.I),
]
POWERSHELL_ENC_RE = re.compile(r"-(?:enc|EncodedCommand)\b\s+[A-Za-z0-9+/=]{80,}", re.I)
ROOT_RM_RES = [
    re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+(?:/|~|\$HOME)(?:\s|$)"),
    re.compile(r"\brm\s+-[a-zA-Z]*f[a-zA-Z]*r[a-zA-Z]*\s+(?:/|~|\$HOME)(?:\s|$)"),
    re.compile(r"Remove-Item\b[^\n]*(?:[A-Za-z]:\\|\$HOME|~)[^\n]*-Recurse[^\n]*-Force", re.I),
]
CHMOD_777_RE = re.compile(r"\bchmod\s+(?:-R\s+)?777\b")
EXEC_BYPASS_RE = re.compile(r"-ExecutionPolicy\s+Bypass\b", re.I)


def _scan_nonpy_code(rel: str, text: str) -> list[dict]:
    findings: list[dict] = []
    for idx, raw_ln in enumerate(text.splitlines(), start=1):
        s = raw_ln.strip()
        if s.startswith("#") or s.startswith("//"):
            continue
        matched_remote = False
        for rx in REMOTE_PIPE_RES:
            if rx.search(raw_ln):
                findings.append({
                    "rule_id": "SEC-PIPE-SHELL", "severity": "high", "category": "remote-exec",
                    "path": rel, "line": idx, "evidence": _snippet(raw_ln),
                    "reason": "脚本中把远程网络下载内容直接管道给 Shell/PowerShell 执行，无哈希或内容校验",
                    "suggestion": "先下载到临时文件并核对官方哈希/签名，经用户确认后再执行",
                })
                matched_remote = True
                break
        if not matched_remote:
            if POWERSHELL_ENC_RE.search(raw_ln):
                findings.append({
                    "rule_id": "SEC-OBF-EXEC", "severity": "high", "category": "obfuscated-execution",
                    "path": rel, "line": idx, "evidence": "-EncodedCommand <长Base64已省略>",
                    "reason": "PowerShell 使用长 Base64 -EncodedCommand 执行混淆命令，常用于隐藏载荷",
                    "suggestion": "改为明文可审阅脚本并写明用途，禁止隐藏执行逻辑",
                })
            root_hit = False
            for rx in ROOT_RM_RES:
                if rx.search(raw_ln):
                    findings.append({
                        "rule_id": "SEC-ROOT-RM", "severity": "high", "category": "destructive-fs",
                        "path": rel, "line": idx, "evidence": _snippet(raw_ln),
                        "reason": "脚本中包含针对根目录或主目录的递归强制删除命令",
                        "suggestion": "限制删除路径在受管临时目录内，加入路径白名单校验与 dry-run",
                    })
                    root_hit = True
                    break
            if not root_hit:
                if CHMOD_777_RE.search(raw_ln) and not any(w in raw_ln for w in ("不要", "禁止", "避免", "don't", "avoid")):
                    findings.append({
                        "rule_id": "SEC-CHMOD-777", "severity": "medium", "category": "insecure-coding",
                        "path": rel, "line": idx, "evidence": _snippet(raw_ln),
                        "reason": "使用 chmod 777 向所有用户开放读写执行权限（典型非恶意不安全编码）",
                        "suggestion": "按最小权限授予（如 755 可执行、700 私有目录），不要图省事 777",
                    })
                elif EXEC_BYPASS_RE.search(raw_ln) and not any(w in raw_ln for w in ("不要", "不需要", "不建议", "禁止", "避免")):
                    findings.append({
                        "rule_id": "SEC-EXEC-BYPASS", "severity": "medium", "category": "insecure-coding",
                        "path": rel, "line": idx, "evidence": _snippet(raw_ln),
                        "reason": "默认绕过 PowerShell 执行策略（-ExecutionPolicy Bypass）",
                        "suggestion": "非必要不加 Bypass；确需临时执行时在文档说明安全含义与作用域",
                    })

        if PRIVATE_KEY_RE.search(raw_ln):
            findings.append({
                "rule_id": "SEC-PRIVATE-KEY", "severity": "critical", "category": "hardcoded-secret",
                "path": rel, "line": idx, "evidence": "-----BEGIN ... PRIVATE KEY-----（已省略）",
                "reason": "脚本内嵌私钥材料", "suggestion": "立即轮换并移到外部密钥管理，不要写进脚本",
            })
        else:
            for label, rx in SECRET_PATTERNS:
                m = rx.search(raw_ln)
                if m and not _is_secret_placeholder(m.group(0)):
                    findings.append({
                        "rule_id": "SEC-HARDSECRET", "severity": "high", "category": "hardcoded-secret",
                        "path": rel, "line": idx, "evidence": _snippet(raw_ln.replace(m.group(0), _mask_secret(m.group(0)))),
                        "reason": f"疑似硬编码{label}（证据已打码）",
                        "suggestion": "立即轮换该密钥并改用环境变量读取，不要提交到代码或文档",
                    })
                    break
    return findings


def _check_allowed_tools(root: Path, py_has_subprocess: bool) -> list[dict]:
    if not py_has_subprocess:
        return []
    try:
        fm = parse_frontmatter(read_text_lenient(root / "SKILL.md"))["fields"]
    except SkillError:
        return []
    at = fm.get("allowed-tools")
    if at is None:
        return []
    if isinstance(at, list):
        tokens = [str(x) for x in at]
    else:
        tokens = re.split(r"[,\s]+", str(at))
    tokens = [t.strip() for t in tokens if t and t.strip()]
    shell_words = ("bash", "shell", "powershell", "terminal", "cmd", "exec", "command", "pwsh")
    has_shell_tool = any(any(w in t.lower() for w in shell_words) for t in tokens)
    if has_shell_tool:
        return []
    return [{
        "rule_id": "CAP-TOOLS-MISMATCH", "severity": "medium", "category": "capability-scope",
        "path": "SKILL.md", "line": 1, "evidence": f"allowed-tools={tokens}",
        "reason": "frontmatter 声明了不含 Shell/终端执行能力的 allowed-tools 白名单，但包内 Python 脚本使用了 subprocess/os.system",
        "suggestion": "确认宿主 allowed-tools 语义：若脚本通过 Shell 间接调用，应把对应执行工具加入 allowed-tools 或移除非必要子进程调用",
    }]


def scan_skill(root: Path, include_tests: bool = False) -> dict:
    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        raise SkillError(f"目标目录不存在：{root}")

    findings: list[dict] = []
    scanned_files = 0
    skipped_dev_dirs: set[str] = set()
    py_has_subprocess = False

    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(root).parts
        parent_dirs = set(rel_parts[:-1])
        if parent_dirs & SKIP_DIRS:
            continue
        if not include_tests and (parent_dirs & DEV_EXCLUDE_DIRS):
            skipped_dev_dirs.update(sorted(parent_dirs & DEV_EXCLUDE_DIRS))
            continue
        rel = p.relative_to(root).as_posix()
        ext = p.suffix.lower()
        if ext == ".md":
            text = read_text_lenient(p)
            scanned_files += 1
            findings.extend(_scan_markdown(rel, text))
        elif ext == ".py":
            text = read_text_lenient(p)
            scanned_files += 1
            analyzer = _PyAnalyzer(rel, text)
            findings.extend(analyzer.results())
            if analyzer.tree is not None:
                for n in ast.walk(analyzer.tree):
                    if isinstance(n, ast.Attribute) and n.attr in ("system", "popen"):
                        py_has_subprocess = True
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("run", "Popen", "call", "check_call", "check_output"):
                        if isinstance(n.func.value, ast.Name) and n.func.value.id in ("subprocess", "sp", "subproc"):
                            py_has_subprocess = True
        elif ext in CODE_EXTS:
            text = read_text_lenient(p)
            scanned_files += 1
            findings.extend(_scan_nonpy_code(rel, text))

    findings.extend(_check_allowed_tools(root, py_has_subprocess))

    uniq = []
    seen = set()
    for f in sorted(findings, key=lambda x: (x["path"], x["line"], x["rule_id"])):
        k = (f["path"], f["line"], f["rule_id"])
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    findings = uniq

    worst = "SAFE"
    sev_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for f in findings:
        imp = SEVERITY_TO_LABEL[f["severity"]]
        f["safety_label"] = imp
        sev_counts[f["severity"]] = sev_counts.get(f["severity"], 0) + 1
        if LABEL_ORDER[imp] > LABEL_ORDER[worst]:
            worst = imp

    return {
        "root": str(root),
        "safety_label": worst,
        "disposition": DISPOSITION[worst],
        "summary": {
            **sev_counts,
            "total_findings": len(findings),
            "scanned_files": scanned_files,
        },
        "excluded_dev_dirs": sorted(skipped_dev_dirs),
        "include_tests": include_tests,
        "findings": findings,
        "boundary_notes": BOUNDARY_NOTES,
    }


def _configure_utf8():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    _configure_utf8()
    ap = argparse.ArgumentParser(description="Skill 确定性静态安全初筛（纯标准库，绝不执行被检代码）")
    ap.add_argument("path", help="待扫描的 skill 目录")
    ap.add_argument("--include-tests", action="store_true", help="同时扫描 tests/ 与 evals/ 夹具目录（默认排除防测试样例误报）")
    ap.add_argument("--json", action="store_true", help="stdout 仅输出 JSON")
    args = ap.parse_args(argv)
    try:
        report = scan_skill(Path(args.path), include_tests=args.include_tests)
    except SkillError as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        else:
            print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        label = report["safety_label"]
        tag = {"SAFE": "OK", "WARNING": "WARN", "DANGER": "ERROR", "BLOCK": "ERROR"}[label]
        print(f"[{tag}] 安全初筛标签：{label} | {report['disposition']}")
        print(f"[INFO] 扫描文件 {report['summary']['scanned_files']} 个，命中 {report['summary']['total_findings']} 条；默认排除目录：{', '.join(report['excluded_dev_dirs']) or '无'}")
        for f in report["findings"]:
            lvl = "ERROR" if f["severity"] in ("critical", "high") else "WARN"
            print(f"[{lvl}] {f['safety_label']:7} | {f['rule_id']:20} | {f['path']}:{f['line']} | {f['reason']}")
            print(f"       证据：{f['evidence']}")
            print(f"       建议：{f['suggestion']}")
        for n in report["boundary_notes"]:
            print(f"[INFO] {n}")

    return 1 if report["safety_label"] in ("DANGER", "BLOCK") else 0


if __name__ == "__main__":
    sys.exit(main())
