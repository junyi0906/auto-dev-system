"""
auto_develop.cyber_cosmos — Cyber Cosmos项目专用扩展

注册到通用引擎的问题扫描器和修复生成器。
"""

import re
import ast
from pathlib import Path
from typing import Optional

# Cyber Cosmos 项目根目录
CYBER_ROOT = Path.home() / "cyber-cosmos"


def get_resolved() -> set:
    """获取已解决的问题"""
    try:
        import json
        rf = CYBER_ROOT / ".auto_develop_resolved.json"
        raw = json.loads(rf.read_text())
        if isinstance(raw, dict):
            return set(raw.get("_resolved", []))
        return set(raw)
    except:
        return set()


def scan_cyber_cosmos() -> list[dict]:
    """
    Cyber Cosmos 项目的问题扫描器。
    扫描常见代码问题。
    """
    issues = []
    server = CYBER_ROOT / "universe_server" / "server.py"
    auto_run = CYBER_ROOT / "node" / "auto_run.py"
    ui = CYBER_ROOT / "web" / "templates" / "index.html"
    narrative = CYBER_ROOT / "universe" / "narrative.py"

    def add(desc: str, file: str, ptype: str, content: str, priority: int):
        if desc not in get_resolved():
            issues.append({
                "desc": desc, "file": file, "type": ptype,
                "content": content, "priority": priority
            })

    # 1. console.log 调试代码
    if ui.exists():
        content = ui.read_text()
        if "console.log" in content:
            add("Web UI存在console.log调试代码",
                "web/templates/index.html", "debug_code",
                "console.log存在", 5)

    # 2. 裸异常处理（无日志）
    if auto_run.exists():
        content = auto_run.read_text()
        # 查找 except Exception: 后面没有任何 print/log 的情况
        pattern = r"except\s+Exception\s+as\s+\w+:\s*\n\s*(?!.*(?:log|print|oplog|logging))"
        if re.search(pattern, content, re.MULTILINE):
            add("auto_run.py存在裸异常处理",
                "node/auto_run.py", "error_handling",
                "裸异常无日志", 5)

    # 3. 缺少 time 导入但使用了 time.time
    if server.exists():
        content = server.read_text()
        if "time.time" in content and not re.search(
                r"^import time|^from time import", content, re.MULTILINE):
            add("server.py缺少time导入",
                "universe_server/server.py", "missing_import",
                "time模块未导入", 9)

    # 4. 叙事模板数量检测
    if narrative.exists():
        content = narrative.read_text()
        fallback = content[content.find("def _fallback_narrative"):] \
            if "def _fallback_narrative" in content else ""
        quote_keys = re.findall(r'"(\w+)":\s*(?:f)?"', fallback)
        if len(quote_keys) < 6:
            add(f"叙事模板较少({len(quote_keys)}个)",
                "universe/narrative.py", "narrative_quality",
                f"fallback叙事只有{len(quote_keys)}个模板", 3)

    issues.sort(key=lambda x: x["priority"], reverse=True)
    return issues


def generate_cyber_fix(issue: dict) -> Optional[dict]:
    """
    根据问题生成Cyber Cosmos的修复方案。
    返回 ChangeRequest 兼容的字典。
    """
    fmap = {
        "web/templates/index.html": "web/templates/index.html",
        "node/auto_run.py": "node/auto_run.py",
        "universe_server/server.py": "universe_server/server.py",
        "universe/narrative.py": "universe/narrative.py",
    }

    file = fmap.get(issue["file"], issue["file"])

    # 防御性边界检查：拒绝项目目录外的任何路径
    resolved = (CYBER_ROOT / file).resolve()
    try:
        resolved.relative_to(CYBER_ROOT.resolve())
    except ValueError:
        return None  # 文件在项目目录外，拒绝

    issue_type = issue["type"]

    fixes = {

        "debug_code": {
            "file": file,
            "change_type": "replace",
            "pattern": r"console\.log\([\s\S]*?\);?\n?",
            "replacement": "",
            "description": "删除console.log",
            "risk": "low",
        },

        "error_handling": {
            "file": file,
            "change_type": "inject",
            "anchor": "except Exception as",
            "description": "添加异常日志",
            "risk": "low",
            "new_code": 'except Exception as e:\n    import sys\n    print(f"[ERROR] {type(e).__name__}: {e}", file=sys.stderr)',
        },

        "missing_import": {
            "file": file,
            "change_type": "inject",
            "anchor": "import json",
            "description": "添加time导入",
            "risk": "low",
            "new_code": "import time",
        },

        "narrative_quality": {
            "file": file,
            "change_type": "inject",
            "anchor": "def _fallback_narrative",
            "description": "扩展叙事模板",
            "risk": "low",
            "new_code": '''
    "alliance_formed": "{actor}与{target}结成同盟，宇宙格局为之改变。",
    "war_declared": "{actor}向{target}宣战，宇宙陷入新的动荡。",
    "tech_breakthrough": "{actor}取得技术突破，文明等级大幅提升。",
    "signal_detected": "{actor}捕捉到神秘信号，宇宙深处似有回响。",
    "diplomatic_tension": "{actor}与{target}关系紧张，战争阴云密布。",
''',
        },
    }

    fix = fixes.get(issue_type)
    if not fix:
        return None

    return {
        "file_path": fix["file"],
        "change_type": fix["change_type"],
        "description": fix["description"],
        "risk": fix.get("risk", "medium"),
        "anchor": fix.get("anchor"),
        "new_code": fix.get("new_code", ""),
        "pattern": fix.get("pattern"),
        "replacement": fix.get("replacement", ""),
    }


# ─── 注册到引擎 ──────────────────────────────────────────────────
def register_to_engine(engine):
    """将Cyber Cosmos扫描器注册到引擎"""
    engine.scanner.register(scan_cyber_cosmos)
    engine.generate_fix = generate_cyber_fix
    return engine
