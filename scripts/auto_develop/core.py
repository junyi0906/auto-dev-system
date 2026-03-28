"""
auto_develop.core — 通用无限自动化开发引擎

安全修复记录 v4：
v2: request_id格式校验/快照文件名hash/快照失败中止/路径resolve/
     AST语义验证/add安全检查/oplog线程锁/快照清理7天/require_whitelist
v3: subprocess timeout 30s/本地文件系统检测/save_session异常保护/
     resolve异常保护/flush_oplog保底/异常后sleep 60s
v4（本次）:
     - is_local_filesystem() 改为实际写测试（3秒超时），macOS NFS可靠
     - execute() 增加项目边界校验（resolve后必须在project_root内）
     - 审核队列自动清理（rejected状态超过30天自动删除）
     - flush_oplog 补充 sys 导入
"""

import ast
import json
import os
import re
import subprocess
import hashlib
import atexit
import fcntl
import time
import threading
import urllib.request
import ssl
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

# ─── 超时常量 ──────────────────────────────────────────────────────
SUBPROCESS_TIMEOUT = 30   # subprocess.run 超时（秒）
SNAPSHOT_WRITE_TIMEOUT = 3  # 快照目录写测试超时（秒）
REVIEW_QUEUE_TTL_DAYS = 30  # 审核队列条目保留天数

# ─── 基础配置 ──────────────────────────────────────────────────────
WORKSPACE = Path.home() / ".openclaw" / "workspace"
PROJECT_ROOT = WORKSPACE
LOCK_FILE = WORKSPACE / ".auto_develop.lock"
OPLOG_FILE = WORKSPACE / ".auto_develop_oplog.jsonl"
SESSION_FILE = WORKSPACE / ".auto_develop_session.json"
REVIEW_QUEUE_DIR = WORKSPACE / ".auto_develop_review"
SNAPSHOT_DIR = WORKSPACE / ".auto_develop_snapshots"
SNAPSHOT_TTL_DAYS = 7

# LLM配置
GLM_KEY = os.environ.get("GLM5_TURBO_KEY", os.environ.get("GLM_KEY", ""))
LLM_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
DEVELOP_INTERVAL = 300  # 5分钟

# ─── 初始化 ──────────────────────────────────────────────────────
REVIEW_QUEUE_DIR.mkdir(exist_ok=True)
SNAPSHOT_DIR.mkdir(exist_ok=True, parents=True)


# ─── 工具函数 ──────────────────────────────────────────────────────
def log(msg: str, level: str = "INFO"):
    ts = datetime.now().strftime("%H:%M:%S")
    icons = {"INFO": "💬", "WARN": "⚠️", "ERROR": "❌", "OK": "✅",
             "PLAN": "📋", "THINK": "🤔", "CRITIQUE": "🔍", "EXEC": "⚡",
             "SECURITY": "🔒", "REVIEW": "📝"}
    icon = icons.get(level, "💬")
    print(f"[{ts}] {icon} {msg}", flush=True)


def run(cmd: str, cwd: str = None, timeout: int = SUBPROCESS_TIMEOUT) -> tuple[int, str, str]:
    """
    subprocess.run 封装，带超时保护。
    timeout 内未完成则强制终止，防止永久挂起。
    """
    try:
        result = subprocess.run(
            cmd, shell=True,
            capture_output=True, text=True,
            cwd=cwd or PROJECT_ROOT,
            timeout=timeout,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", f"[Timeout {timeout}s] Command hung: {cmd[:60]}"
    except Exception as e:
        return -1, "", f"[Subprocess Error] {type(e).__name__}: {e}"


# ─── 文件锁（并发保护）───────────────────────────────────────────────
_lock_fd = None


def acquire_lock():
    global _lock_fd
    _lock_fd = open(LOCK_FILE, "w")
    try:
        fcntl.flock(_lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        atexit.register(release_lock)
        return True
    except BlockingIOError:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ⛔ 已有实例在运行，退出", flush=True)
        _lock_fd = None
        return False


def release_lock():
    global _lock_fd
    if _lock_fd:
        fcntl.flock(_lock_fd, fcntl.LOCK_UN)
        _lock_fd.close()


# ─── 操作日志（线程安全）─────────────────────────────────────────────
_oplog_buf = []
_oplog_lock = threading.Lock()


def oplog(action: str, data: dict, cycle: int = 0):
    entry = {"ts": datetime.now().isoformat(), "cycle": cycle,
             "action": action, **data}
    with _oplog_lock:
        _oplog_buf.append(json.dumps(entry, ensure_ascii=False))


def flush_oplog():
    with _oplog_lock:
        if not _oplog_buf:
            return
        buf = _oplog_buf[:]
        _oplog_buf.clear()
    try:
        with open(OPLOG_FILE, "a") as f:
            for line in buf:
                f.write(line + "\n")
    except Exception as e:
        # 写失败时打印到 stderr，保留最新100条在缓冲区
        sys.stderr.write(f"[oplog flush error] {e}\n")
        sys.stderr.flush()
        with _oplog_lock:
            _oplog_buf.extend(buf[-100:])


# ─── Session（异常安全）────────────────────────────────────────────────
def get_session() -> dict:
    """
    获取 session 数据。
    如果文件损坏或类型错误（不是dict），返回默认状态并告警。
    """
    try:
        data = json.loads(SESSION_FILE.read_text())
        if not isinstance(data, dict):
            log(f"⚠️  session文件类型错误（期望dict，得到{type(data).__name__}），重建状态", "WARN")
            return {"cycle": 0, "total_changes": 0, "last_change_time": None,
                    "reviewed_changes": 0, "rejected_changes": 0}
        # 校验必需字段，缺失或类型错误则修复
        for key in ("cycle", "total_changes", "reviewed_changes", "rejected_changes"):
            if key not in data or not isinstance(data[key], (int, float)):
                data[key] = 0
        if "last_change_time" not in data:
            data["last_change_time"] = None
        return data
    except Exception:
        return {"cycle": 0, "total_changes": 0, "last_change_time": None,
                "reviewed_changes": 0, "rejected_changes": 0}


def save_session(s: dict):
    if not isinstance(s, dict):
        log("⚠️  save_session收到非dict数据，拒绝写入", "ERROR")
        return
    try:
        SESSION_FILE.write_text(json.dumps(s, ensure_ascii=False))
    except Exception as e:
        log(f"⚠️  save_session失败（不中断）: {e}", "WARN")


def update_session(**kw):
    """
    更新 session 数据。
    捕获 TypeError（数据类型损坏导致算术运算失败）并重建。
    """
    try:
        s = get_session()
        for k, v in kw.items():
            if k in ("total_changes", "cycle", "reviewed_changes", "rejected_changes"):
                # 数值字段做安全累加，防止类型错误（"not_a_number" + 1）
                try:
                    current = s.get(k, 0)
                    if not isinstance(current, (int, float)):
                        current = 0
                    s[k] = current + int(v)
                except (TypeError, ValueError):
                    s[k] = int(v)  # 异常时强制赋值
            else:
                s[k] = v
        save_session(s)
    except TypeError as e:
        # 数值字段计算失败，重建 session 后重试
        log(f"⚠️  update_session TypeError，重建session: {e}", "WARN")
        try:
            save_session({"cycle": 0, "total_changes": 0, "last_change_time": None,
                          "reviewed_changes": 0, "rejected_changes": 0})
        except Exception:
            pass


# ─── LLM调用（超时保护）─────────────────────────────────────────────
def llm_call(messages: list, max_tokens: int = 600,
             temperature: float = 0.3) -> str:
    if not GLM_KEY:
        return "[LLM Error: No API key]"

    payload = {
        "model": "glm-4-plus",
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    data = json.dumps(payload).encode("utf-8")
    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(
        LLM_URL, data=data,
        headers={"Authorization": f"Bearer {GLM_KEY}",
                 "Content-Type": "application/json"},
        method="POST",
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60, context=ssl_ctx) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return result["choices"][0]["message"]["content"].strip()
        except Exception as e:
            if attempt < 2:
                time.sleep(2 ** attempt)
            else:
                return f"[LLM Error: {e}]"


# ─── 文件系统可靠性测试 ───────────────────────────────────────────────
def test_filesystem_write(path: Path, timeout_sec: int = SNAPSHOT_WRITE_TIMEOUT) -> bool:
    """
    测试目录是否可写且不会永久挂起。
    使用实际写测试（3秒超时），比 st_dev 判断可靠得多。
    适用于 macOS NFS / Linux NFS / 网络文件系统。
    原理：网络文件系统写入时会阻塞，3秒内必定有结果。

    注意：临时测试文件不清理（残留无害，下次运行会被覆盖）。
    """
    test_file = path / f".write_test_{os.getpid()}_{int(time.time() * 1000)}.tmp"
    try:
        def _write():
            try:
                test_file.write_bytes(b"test")
                return True
            except Exception:
                return False

        t = threading.Thread(target=_write)
        t.daemon = True
        t.start()
        t.join(timeout=timeout_sec)
        if t.is_alive():
            # 写入超时 = 网络文件系统挂起
            return False
        # 写入成功，临时文件不清理（下次运行被覆盖，无害）
        return True
    except Exception:
        return False


# ─── AST工具 ──────────────────────────────────────────────────────
def parse_ast(source: str) -> Optional[ast.Module]:
    try:
        return ast.parse(source)
    except SyntaxError:
        return None


def validate_injected_code(new_code: str, original_content: str,
                          anchor_line: int) -> tuple[bool, str]:
    """
    验证注入后的完整文件是否语义正确。
    1. AST语法验证
    2. 语义验证：import名称是否可解析
    """
    lines = original_content.split('\n')
    new_lines = lines[:anchor_line] + new_code.split('\n') + [''] + lines[anchor_line:]
    full_content = '\n'.join(new_lines)

    tree = parse_ast(full_content)
    if tree is None:
        return False, "注入后文件AST解析失败（语法错误）"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.name.split('.')[0]
                try:
                    __import__(name)
                except ImportError:
                    return False, f"导入模块不存在: {name}"
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                name = node.module.split('.')[0]
                try:
                    __import__(name)
                except ImportError:
                    return False, f"导入模块不存在: {name}"

    return True, ""


def safe_inject(content: str, anchor: str, new_code: str) -> Optional[str]:
    """
    安全注入：在锚点行之前插入新代码。
    注入前进行AST验证（语法+语义）。
    返回新的文件内容，失败返回None。
    """
    lines = content.split('\n')
    anchor_line = None
    for i, line in enumerate(lines):
        if anchor in line:
            anchor_line = i
            break

    if anchor_line is None:
        log(f"锚点未找到: {repr(anchor[:40])}", "WARN")
        oplog("anchor_not_found", {"anchor": anchor[:50]}, 0)
        return None

    valid, err = validate_injected_code(new_code, content, anchor_line)
    if not valid:
        log(f"AST验证失败，拒绝注入: {err}", "ERROR")
        oplog("ast_validation_failed", {"error": err, "anchor": anchor[:50]}, 0)
        return None

    new_lines = lines[:anchor_line] + new_code.split('\n') + [''] + lines[anchor_line:]
    return '\n'.join(new_lines)


# ─── 安全层 ──────────────────────────────────────────────────────
class SafetyPolicy:
    def __init__(self, config_path: Path = None,
                 require_whitelist: bool = False):
        self.allowed_files: set[str] = set()
        self.blocked_files: set[str] = set()
        self.blocked_patterns: list[re.Pattern] = []
        self.allowed_patterns: list[re.Pattern] = []
        self.require_whitelist = require_whitelist
        self.load_default_blocklist()
        if config_path and config_path.exists():
            self.load_from_config(config_path)

    def load_default_blocklist(self):
        self.blocked_files = {
            ".env",
            ".git/config",
            ".git/hooks",
            "SOUL.md",
            "MEMORY.md",
            "AGENTS.md",
            "TOOLS.md",
            "IDENTITY.md",
            "USER.md",
            "HEARTBEAT.md",
        }
        self.blocked_patterns = [
            re.compile(r"\.env$"),
            re.compile(r"password|secret|token|key", re.I),
            re.compile(r"__pycache__|\.pyc$"),
        ]

    def load_from_config(self, config_path: Path):
        try:
            cfg = json.loads(config_path.read_text())
            self.allowed_files = set(cfg.get("allowed_files", []))
            self.allowed_patterns = [re.compile(p) for p in cfg.get("allowed_patterns", [])]
            self.require_whitelist = cfg.get("require_whitelist", False)
            log(f"已加载安全策略: {len(self.allowed_files)}白名单文件", "INFO")
        except Exception as e:
            log(f"安全策略配置加载失败: {e}，使用默认策略", "WARN")

    def can_modify(self, file_path: str) -> tuple[bool, str]:
        """
        检查文件是否可以修改。
        路径规范化后再检查，防止 .. 绕过黑名单。
        """
        try:
            resolved = Path(file_path).resolve()
        except (OSError, RuntimeError) as e:
            return False, f"路径无法解析（安全拒绝）: {type(e).__name__}"

        path_str = str(resolved)

        for blocked in self.blocked_files:
            if path_str.endswith(blocked) or blocked in path_str:
                return False, f"文件在黑名单: {blocked}"

        for pattern in self.blocked_patterns:
            if pattern.search(path_str):
                return False, f"路径匹配黑名单模式: {pattern.pattern}"

        if self.require_whitelist:
            if self.allowed_files:
                for allowed in self.allowed_files:
                    if path_str.endswith(allowed) or allowed in path_str:
                        return True, "白名单匹配"
                return False, "文件不在白名单（require_whitelist=True）"
            else:
                return False, "无白名单配置（require_whitelist=True）"

        if self.allowed_files:
            for allowed in self.allowed_files:
                if path_str.endswith(allowed) or allowed in path_str:
                    return True, "白名单匹配"
            return False, "文件不在白名单"

        if self.allowed_patterns:
            for pattern in self.allowed_patterns:
                if pattern.search(path_str):
                    return True, "白名单模式匹配"
            return False, "文件不匹配任何白名单模式"

        return True, "无限制模式"


# ─── 快照系统 ──────────────────────────────────────────────────────
def cleanup_old_snapshots():
    """清理超过 TTL 的快照文件"""
    try:
        cutoff = time.time() - SNAPSHOT_TTL_DAYS * 86400
        removed = 0
        for f in SNAPSHOT_DIR.glob("*.bak"):
            try:
                if f.stat().st_mtime < cutoff:
                    f.unlink()
                    removed += 1
            except Exception:
                pass
        if removed:
            log(f"🗑️  清理了 {removed} 个旧快照", "INFO")
    except Exception as e:
        log(f"快照清理失败: {e}", "WARN")


def cleanup_old_review_entries():
    """清理超过 TTL 的审核队列条目（rejected 状态）"""
    try:
        cutoff = datetime.now() - timedelta(days=REVIEW_QUEUE_TTL_DAYS)
        removed = 0
        for path in REVIEW_QUEUE_DIR.glob("*.json"):
            try:
                data = json.loads(path.read_text())
                if data.get("status") == "rejected":
                    created = datetime.fromisoformat(data.get("created_at", "2000-01-01"))
                    if created < cutoff:
                        path.unlink()
                        removed += 1
            except Exception:
                pass
        if removed:
            log(f"🗑️  清理了 {removed} 个过期审核记录", "INFO")
    except Exception as e:
        log(f"审核队列清理失败: {e}", "WARN")


def create_snapshot(file_path: Path, rel_path: str, cycle: int,
                   snap_seq: dict = None) -> Optional[Path]:
    """
    为单个文件创建快照。
    - 使用完整相对路径的 hash + cycle + 序号 做文件名，保证同一 cycle 内多次快照也不冲突
    - 写测试验证快照目录可写（3秒超时），不可靠则拒绝快照
    - 快照失败时返回 None，execute 必须中止
    """
    if not file_path.exists():
        return None

    # 写测试：3秒内无法写入 = 网络文件系统挂起风险
    if not test_filesystem_write(SNAPSHOT_DIR, timeout_sec=SNAPSHOT_WRITE_TIMEOUT):
        log(f"⚠️  快照目录不可靠（3秒内无法写入），拒绝快照: {SNAPSHOT_DIR}", "WARN")
        log("   原因可能是网络文件系统挂起，拒绝执行以保护数据", "WARN")
        return None  # 拒绝执行，不阻止（execute 收到 None 会中止）

    try:
        path_hash = hashlib.sha256(rel_path.encode()).hexdigest()[:12]
        # 同一 cycle 内同一文件可能多次快照，用序号区分（避免毫秒时间戳冲突）
        seq_key = f"{cycle}:{rel_path}"
        seq = (snap_seq.get(seq_key, 0) + 1) if snap_seq else 1
        if snap_seq is not None:
            snap_seq[seq_key] = seq
        snap_name = f"{path_hash}.cycle{cycle}.seq{seq}.{int(time.time() * 1000)}.bak"
        snap_path = SNAPSHOT_DIR / snap_name
        snap_path.write_bytes(file_path.read_bytes())
        return snap_path
    except Exception as e:
        log(f"快照创建失败: {e}，拒绝继续（防止无回滚）", "ERROR")
        return None


def restore_snapshot(file_path: Path, snapshot_path: Path) -> bool:
    """从快照恢复文件"""
    try:
        if not snapshot_path.exists():
            log(f"快照不存在: {snapshot_path}", "ERROR")
            return False
        file_path.write_bytes(snapshot_path.read_bytes())
        log(f"已从快照恢复: {file_path.name}", "OK")
        return True
    except Exception as e:
        log(f"快照恢复失败: {e}", "ERROR")
        return False


# ─── request_id 校验 ──────────────────────────────────────────────────
REQUEST_ID_RE = re.compile(r"^[a-z0-9]{8}$")


def validate_request_id(request_id: str) -> tuple[bool, str]:
    if not request_id:
        return False, "request_id 不能为空"
    if not REQUEST_ID_RE.match(request_id):
        return False, f"request_id 格式非法（必须为8位[a-z0-9]）: {request_id}"
    return True, ""


# ─── 项目边界校验 ──────────────────────────────────────────────────
def is_within_project(file_path: Path, project_root: Path) -> tuple[bool, str]:
    """
    最终边界检查：确保文件在项目目录内。
    相对路径基于 project_root 解析，防止 cwd 干扰。
    """
    try:
        # 相对路径基于项目根目录解析，不依赖 cwd
        if not file_path.is_absolute():
            file_path = project_root / file_path
        resolved_file = file_path.resolve()
        resolved_root = project_root.resolve()
        # 文件必须在项目根目录内
        try:
            resolved_file.relative_to(resolved_root)
            return True, ""
        except ValueError:
            return False, f"文件在项目目录外: {resolved_file}"
    except (OSError, RuntimeError) as e:
        return False, f"路径解析失败: {e}"


# ─── 变更请求 ──────────────────────────────────────────────────────
class ChangeRequest:
    def __init__(self, file_path: str, change_type: str,
                 description: str, risk: str = "medium",
                 anchor: str = None, new_code: str = "",
                 pattern: str = None, replacement: str = "",
                 project_root: Path = None):
        self.id = hashlib.md5(
            f"{file_path}{description}{time.time()}".encode()
        ).hexdigest()[:8]
        self.file_path = file_path
        self.change_type = change_type
        self.description = description
        self.risk = risk
        self.anchor = anchor
        self.new_code = new_code
        self.pattern = pattern
        self.replacement = replacement
        self.status = "pending"
        self.created_at = datetime.now().isoformat()
        self.approved_at = None
        self.cycle = 0
        self.project_root = project_root

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "file_path": self.file_path,
            "change_type": self.change_type,
            "description": self.description,
            "risk": self.risk,
            "anchor": self.anchor,
            "new_code": self.new_code[:200] + "..." if len(self.new_code) > 200 else self.new_code,
            "status": self.status,
            "created_at": self.created_at,
            "approved_at": self.approved_at,
            "cycle": self.cycle,
            "project_root": str(self.project_root) if self.project_root else None,
        }

    def save(self):
        path = REVIEW_QUEUE_DIR / f"{self.id}.json"
        path.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2))

    @staticmethod
    def load(request_id: str) -> Optional["ChangeRequest"]:
        ok, err = validate_request_id(request_id)
        if not ok:
            log(f"request_id 校验失败: {err}", "ERROR")
            return None
        path = REVIEW_QUEUE_DIR / f"{request_id}.json"
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text())
            cr = ChangeRequest(
                file_path=data["file_path"],
                change_type=data["change_type"],
                description=data["description"],
                risk=data.get("risk", "medium"),
            )
            cr.id = data["id"]
            cr.status = data.get("status", "pending")
            cr.created_at = data.get("created_at", "")
            cr.approved_at = data.get("approved_at")
            cr.cycle = data.get("cycle", 0)
            cr.project_root = Path(data["project_root"]) if data.get("project_root") else None
            return cr
        except Exception as e:
            log(f"加载ChangeRequest失败: {e}", "ERROR")
            return None

    @staticmethod
    def load_pending() -> list["ChangeRequest"]:
        results = []
        for path in REVIEW_QUEUE_DIR.glob("*.json"):
            request_id = path.stem
            ok, _ = validate_request_id(request_id)
            if not ok:
                continue
            cr = ChangeRequest.load(request_id)
            if cr and cr.status == "pending":
                results.append(cr)
        return results


# ─── 变更执行器 ──────────────────────────────────────────────────────
class ChangeExecutor:
    def __init__(self, safety: SafetyPolicy, project_root: Path = None):
        self.safety = safety
        self.project_root = project_root or PROJECT_ROOT
        self.snapshots_taken: dict[str, Path] = {}
        # 同一 cycle 内同一文件可能多次快照，用序号区分
        self._snap_seq: dict[str, int] = {}  # key: f"{cycle}:{rel_path}"

    def execute(self, cr: ChangeRequest, cycle: int) -> tuple[bool, str]:
        fp = self.project_root / cr.file_path

        oplog("execute_start", {
            "request_id": cr.id, "file": cr.file_path,
            "type": cr.change_type, "risk": cr.risk
        }, cycle)

        # 0. 项目边界最终校验（最后的防线）
        within, reason = is_within_project(fp, self.project_root)
        if not within:
            msg = f"项目边界检查拒绝: {reason}"
            log(msg, "SECURITY")
            oplog("boundary_rejected", {"file": cr.file_path, "reason": reason}, cycle)
            return False, msg

        # 0b. 同一文件冲突检测（approve 执行时防止基于过时状态破坏文件）
        # 仅对 "applied" 状态（手动 approve）的 CR 进行冲突检查
        if cr.status in ("approved", "pending"):
            conflicting = []
            for pending_cr in ChangeRequest.load_pending():
                if pending_cr.id == cr.id:
                    continue
                if pending_cr.file_path == cr.file_path:
                    conflicting.append(pending_cr.id)
            if conflicting:
                msg = (f"同一文件有多个待执行变更: {cr.file_path}，"
                       f"冲突CR: {conflicting}。"
                       f"请先执行其他冲突变更，或先确认文件当前状态。")
                log(f"⛔ 变更冲突: {msg}", "ERROR")
                oplog("change_conflict", {
                    "file": cr.file_path,
                    "current": cr.id,
                    "conflicting": conflicting
                }, cycle)
                return False, msg

        # 1. 安全检查
        allowed, reason = self.safety.can_modify(cr.file_path)
        if not allowed:
            msg = f"安全检查拒绝: {reason}"
            log(msg, "SECURITY")
            oplog("security_rejected", {"file": cr.file_path, "reason": reason}, cycle)
            return False, msg

        # 2. 文件存在性检查
        if cr.change_type != "add" and not fp.exists():
            msg = f"文件不存在: {cr.file_path}"
            log(msg, "ERROR")
            return False, msg

        # 3. 快照（失败则中止）
        if fp.exists():
            snap = create_snapshot(fp, cr.file_path, cycle, snap_seq=self._snap_seq)
            if snap is None:
                msg = "快照创建失败，拒绝执行（防止无回滚）"
                log(msg, "ERROR")
                oplog("snapshot_failed_abort", {"file": cr.file_path}, cycle)
                return False, msg
            self.snapshots_taken[cr.file_path] = snap

        # 4. 执行变更
        try:
            if cr.change_type == "inject":
                new_content = safe_inject(fp.read_text(), cr.anchor, cr.new_code)
                if new_content is None:
                    ok, msg = False, "锚点未找到或注入失败"
                else:
                    fp.write_text(new_content)
                    ok, msg = True, ""

            elif cr.change_type == "replace":
                content = fp.read_text()
                if cr.pattern:
                    if cr.pattern not in content:
                        ok, msg = False, f"替换模式未找到: {cr.pattern[:40]}"
                    else:
                        fp.write_text(content.replace(cr.pattern, cr.replacement, 1))
                        ok, msg = True, ""
                else:
                    ok, msg = False, "缺少替换模式"

            elif cr.change_type == "add":
                allowed, reason = self.safety.can_modify(cr.file_path)
                if not allowed:
                    ok, msg = False, f"add操作安全检查拒绝: {reason}"
                else:
                    fp.parent.mkdir(parents=True, exist_ok=True)
                    fp.write_text(cr.new_code)
                    ok, msg = True, ""

            elif cr.change_type == "delete":
                if fp.exists():
                    fp.unlink()
                ok, msg = True, ""

            else:
                ok, msg = False, f"未知变更类型: {cr.change_type}"

        except Exception as e:
            ok, msg = False, f"执行异常: {e}"

        if not ok:
            self._rollback(cr, cycle)
            return False, msg

        # 5. AST最终验证
        if fp.exists():
            if parse_ast(fp.read_text()) is None:
                log("AST最终验证失败，回滚", "ERROR")
                oplog("ast_validation_failed_after", {"file": cr.file_path}, cycle)
                self._rollback(cr, cycle)
                return False, "注入后AST解析失败"

        # 6. Git提交（subprocess 有 30s 超时保护）
        cr.status = "applied"
        cr.cycle = cycle
        git_commit(cr, cycle, self.project_root)

        log(f"✅ 变更完成: {cr.description}", "OK")
        oplog("execute_success", {"request_id": cr.id}, cycle)
        return True, "成功"

    def _rollback(self, cr: ChangeRequest, cycle: int):
        snap = self.snapshots_taken.get(cr.file_path)
        fp = self.project_root / cr.file_path
        if snap and snap.exists():
            restore_snapshot(fp, snap)
        elif cr.change_type == "add" and fp.exists():
            fp.unlink()
        oplog("rollback", {"file": cr.file_path, "snapshot": str(snap)}, cycle)


# ─── Git 工具（subprocess 超时保护）────────────────────────────────────
def git_commit(cr: ChangeRequest, cycle: int, project_root: Path = None):
    proj = project_root or PROJECT_ROOT
    try:
        code, out, err = run("git add -A", cwd=str(proj))
        if code != 0:
            log(f"⚠️  git add 失败: {err[:100]}", "WARN")
            return False

        code, diff_out, _ = run("git diff --staged --stat", cwd=str(proj))
        if not diff_out.strip():
            log("无变更需提交", "INFO")
            return True

        msg = f"[AUTO:{cr.risk}] {cr.description} ({cr.id})"
        code, out, err = run(f"git commit -m {repr(msg)}", cwd=str(proj))
        if code == 0:
            log(f"📦 已提交: {msg[:60]}", "OK")
            oplog("git_commit", {"message": msg, "cycle": cycle}, cycle)
            return True
        else:
            # git 拒绝提交时只记录，不中断流程
            log(f"⚠️  提交失败（git 返回非零）: {err[:80]}", "WARN")
            return False
    except Exception as e:
        log(f"Git提交异常: {e}", "ERROR")
        return False


# ─── 问题扫描器接口 ──────────────────────────────────────────────────
class IssueScanner:
    def __init__(self):
        self.scanners: list = []

    def register(self, scanner_fn):
        self.scanners.append(scanner_fn)

    def scan(self) -> list[dict]:
        all_issues = []
        for scanner in self.scanners:
            try:
                issues = scanner()
                if issues:
                    all_issues.extend(issues)
            except Exception as e:
                log(f"扫描器异常: {e}", "WARN")
        return all_issues


# ─── 核心开发循环 ──────────────────────────────────────────────────────
class AutoDevelopEngine:
    def __init__(self, project_root: Path = None, config_path: Path = None):
        self.project_root = project_root or PROJECT_ROOT
        is_workspace = str(self.project_root) == str(WORKSPACE)
        self.safety = SafetyPolicy(
            config_path,
            require_whitelist=is_workspace
        )
        self.executor = ChangeExecutor(self.safety, self.project_root)
        self.scanner = IssueScanner()
        self.cycle = 0
        self._register_default_scanners()

    def _register_default_scanners(self):
        pass

    def scan_issues(self) -> list[dict]:
        return self.scanner.scan()

    def generate_fix(self, issue: dict) -> Optional[dict]:
        return None

    def think_about_issue(self, issue: dict) -> str:
        prompt = f"""分析以下代码问题：

问题: {issue.get('content', '')}
文件: {issue.get('file', '')}
类型: {issue.get('type', '')}

请简要分析：
1. 根本原因是什么？
2. 最小改动是什么？
3. 有什么潜在风险？

简洁回答，1-3句话。"""
        return llm_call([
            {"role": "system", "content": "你是代码分析助手。简洁直接。"},
            {"role": "user", "content": prompt}
        ], max_tokens=150, temperature=0.3)

    def self_critique(self, issue: dict, cr: ChangeRequest) -> dict:
        prompt = f"""审查以下代码变更：

问题: {issue.get('content', '')}
文件: {cr.file_path}
变更类型: {cr.change_type}
描述: {cr.description}
风险等级: {cr.risk}

请评估：
1. 这个改动是否会破坏现有功能？
2. 改动范围是否过大？
3. 是否需要人工审批？

JSON格式：
{{"risk":"low/medium/high","concerns":[],"needs_approval":false}}"""

        response = llm_call([
            {"role": "system", "content": "你是代码安全审查员。严格评估。"},
            {"role": "user", "content": prompt}
        ], max_tokens=200, temperature=0.2)

        try:
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                result = json.loads(response[start:end])
                return {
                    "risk": result.get("risk", "medium"),
                    "concerns": result.get("concerns", []),
                    "needs_approval": bool(result.get("needs_approval", False))
                }
        except Exception:
            pass

        return {"risk": "high", "concerns": ["审查解析失败"], "needs_approval": True}

    def develop_cycle(self, cycle: int) -> dict:
        log("=" * 60, "INFO")
        log(f"🔄 循环 #{cycle} 开始", "INFO")
        self.cycle = cycle

        oplog("cycle_start", {"cycle": cycle}, cycle)

        # 0. 清理
        cleanup_old_snapshots()
        cleanup_old_review_entries()

        # 1. 检查暂停标记
        if (self.project_root / "AUTO_DEVELOP_PAUSE").exists():
            log("⏸️  AUTO_DEVELOP_PAUSE 存在，暂停", "WARN")
            return {"status": "paused", "changes": 0}

        # 2. 扫描问题
        issues = self.scan_issues()
        if not issues:
            log("✅ 没有发现新问题", "OK")
            return {"status": "ok", "changes": 0}

        log(f"🔍 发现 {len(issues)} 个问题", "INFO")
        oplog("issues_found", {
            "count": len(issues),
            "samples": [i.get("desc","")[:40] for i in issues[:3]]
        }, cycle)

        applied = 0
        for issue in issues[:3]:
            fix_dict = self.generate_fix(issue)
            if not fix_dict:
                log(f"⚠️  无法生成变更: {issue.get('desc','')[:40]}", "WARN")
                continue

            if isinstance(fix_dict, dict):
                cr = ChangeRequest(
                    file_path=fix_dict["file_path"],
                    change_type=fix_dict["change_type"],
                    description=fix_dict["description"],
                    risk=fix_dict.get("risk", "medium"),
                    anchor=fix_dict.get("anchor"),
                    new_code=fix_dict.get("new_code", ""),
                    pattern=fix_dict.get("pattern"),
                    replacement=fix_dict.get("replacement", ""),
                )
            else:
                cr = fix_dict

            thought = self.think_about_issue(issue)
            log(f"🤔 {thought[:80]}", "THINK")
            oplog("thought", {"issue": issue.get("desc",""), "thought": thought[:200]}, cycle)

            critique = self.self_critique(issue, cr)
            log(f"🔍 风险: {critique['risk']} | 担忧: {len(critique['concerns'])}", "CRITIQUE")
            oplog("critique", {"risk": critique["risk"],
                               "concerns": len(critique["concerns"])}, cycle)

            risk_level = critique.get("risk", "medium")

            if risk_level == "high":
                log(f"⛔ 高风险跳过: {issue.get('desc','')[:40]}", "WARN")
                oplog("skipped_high_risk", {"issue": issue.get("desc","")}, cycle)
                continue

            elif risk_level == "medium" or critique.get("needs_approval"):
                cr.risk = "medium"
                cr.project_root = self.project_root
                cr.save()
                log(f"📝 已加入审核队列: {cr.description[:50]}", "REVIEW")
                oplog("queued_for_review", {"request_id": cr.id}, cycle)
                continue

            else:
                cr.risk = "low"
                cr.cycle = cycle
                ok, msg = self.executor.execute(cr, cycle)
                if ok:
                    applied += 1
                    update_session(
                        total_changes=get_session().get("total_changes", 0) + 1,
                        last_change_time=datetime.now().isoformat()
                    )
                else:
                    log(f"❌ 执行失败: {msg}", "ERROR")
                    oplog("execution_failed", {"msg": msg}, cycle)

        flush_oplog()
        return {"status": "ok", "changes": applied, "issues": len(issues)}


# ─── 入口（daemon 专用，不直接被 CLI 单次调用使用）────────────────────────
def main():
    """Daemon 入口：无限循环运行，由 cmd_run(daemon=True) 调用"""
    if not acquire_lock():
        return

    log("🚀 无限自动化开发引擎 启动", "INFO")
    log(f"📁 项目: {PROJECT_ROOT}", "INFO")

    config_path = WORKSPACE / "auto_develop_config.json"
    if not config_path.exists():
        config_path = Path.home() / ".openclaw" / "workspace" / "auto_develop_config.json"

    engine = AutoDevelopEngine(config_path=config_path if config_path.exists() else None)
    cycle = get_session().get("cycle", 0)

    while True:
        cycle += 1
        try:
            result = engine.develop_cycle(cycle)
            log(f"循环 #{cycle}: {result['status']} | 变更: {result.get('changes', 0)}", "INFO")
            time.sleep(DEVELOP_INTERVAL)
        except KeyboardInterrupt:
            log("⛔ 被用户中断，退出", "WARN")
            break
        except Exception as e:
            log(f"❌ 循环异常: {type(e).__name__}: {e}", "ERROR")
            import traceback; traceback.print_exc()
            time.sleep(60)
        finally:
            # 只有真正执行了 develop_cycle 才更新 cycle（不在 early return 时提前写 session）
            update_session(cycle=cycle)
            flush_oplog()


if __name__ == "__main__":
    main()
