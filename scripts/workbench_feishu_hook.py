#!/usr/bin/env python3
"""
workbench_feishu_hook.py — 飞书消息拦截器
当主人发来消息时，检测是否为工作台指令
如果是工作台指令，执行控制命令并返回更新后的工作台
如果不是，返回 None 让正常流程处理
"""
import subprocess, sys, os, json

WORKSPACE = "/Users/mima1234/.openclaw/workspace"

def is_workbench_command(text):
    text = text.strip().lower()
    cmds = ["暂停", "继续", "驳回", "批准", "修改", "跳过", "阻塞", "指定", "回退", "工作台",
            "pause", "resume", "reject", "approve", "edit", "skip", "block", "next",
            "⏸", "▶", "❌", "✅", "⏭", "🚫", "📋", "status", "状态"]
    return any(text.startswith(c) or c in text for c in cmds)

def parse_command(text):
    """将人类语言解析为控制命令"""
    t = text.strip()

    if t in ("暂停", "⏸", "pause"):
        return ("pause", "")
    if t in ("继续", "▶", "resume"):
        return ("resume", "")
    if t.startswith(("驳回", "reject", "❌")):
        reason = t.split(maxsplit=1)[1] if len(t.split(maxsplit=1)) > 1 else ""
        return ("reject", reason)
    if t.startswith(("批准", "approve", "✅")):
        return ("approve", "")
    if t.startswith(("跳过", "⏭", "skip")):
        parts = t.split(maxsplit=1)
        tid = parts[1].strip() if len(parts) > 1 else ""
        return ("skip", tid)
    if t.startswith(("阻塞", "🚫", "block")):
        parts = t.split(maxsplit=1)
        rest = parts[1].strip() if len(parts) > 1 else ""
        if rest:
            p2 = rest.split(maxsplit=1)
            tid = p2[0].strip()
            reason = p2[1].strip() if len(p2) > 1 else ""
        else:
            tid, reason = "", ""
        return ("block", tid, reason)
    if t.startswith(("指定", "next", "⏭")):
        parts = t.split(maxsplit=1)
        tid = parts[1].strip() if len(parts) > 1 else ""
        return ("set_next", tid)
    if t.startswith(("修改", "edit")):
        content = t.split(maxsplit=1)[1] if len(t.split(maxsplit=1)) > 1 else ""
        return ("edit", content)
    if t.startswith(("回退", "rollback")):
        return ("rollback", "")
    if t in ("工作台", "📋", "status", "状态"):
        return ("status", "")
    if t.startswith("set_step "):
        parts = t.split(maxsplit=2)
        step = parts[1] if len(parts) > 1 else ""
        output = parts[2] if len(parts) > 2 else ""
        return ("set_step", step, output)

    return None

def handle_workbench_command(text):
    """处理工作台指令，返回要发送给主人的文本"""
    parsed = parse_command(text)
    if not parsed:
        return None

    cmd = parsed[0]
    args = parsed[1:]

    # Execute command
    if cmd == "status":
        result = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
            capture_output=True, text=True, cwd=WORKSPACE,
            env={**os.environ, "WORKSPACE": WORKSPACE}
        )
        return result.stdout.strip() if result.returncode == 0 else f"渲染失败：{result.stderr}"

    elif cmd == "pause":
        result = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/workbench_control.py", "pause"],
            capture_output=True, text=True, cwd=WORKSPACE
        )
        msg = result.stdout.strip()
        # Render updated workbench
        result2 = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
            capture_output=True, text=True, cwd=WORKSPACE,
            env={**os.environ, "WORKSPACE": WORKSPACE}
        )
        return (msg + "\n\n" + result2.stdout.strip()) if result2.returncode == 0 else msg

    elif cmd == "resume":
        result = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/workbench_control.py", "resume"],
            capture_output=True, text=True, cwd=WORKSPACE
        )
        msg = result.stdout.strip()
        result2 = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
            capture_output=True, text=True, cwd=WORKSPACE,
            env={**os.environ, "WORKSPACE": WORKSPACE}
        )
        return (msg + "\n\n" + result2.stdout.strip()) if result2.returncode == 0 else msg

    elif cmd == "reject":
        reason = args[0] if args else ""
        result = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/workbench_control.py", "reject", reason],
            capture_output=True, text=True, cwd=WORKSPACE
        )
        msg = result.stdout.strip()
        result2 = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
            capture_output=True, text=True, cwd=WORKSPACE,
            env={**os.environ, "WORKSPACE": WORKSPACE}
        )
        return (msg + "\n\n" + result2.stdout.strip()) if result2.returncode == 0 else msg

    elif cmd == "approve":
        result = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/workbench_control.py", "approve"],
            capture_output=True, text=True, cwd=WORKSPACE
        )
        msg = result.stdout.strip()
        result2 = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
            capture_output=True, text=True, cwd=WORKSPACE,
            env={**os.environ, "WORKSPACE": WORKSPACE}
        )
        return (msg + "\n\n" + result2.stdout.strip()) if result2.returncode == 0 else msg

    elif cmd == "skip":
        tid = args[0] if args else ""
        result = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/workbench_control.py", "skip", tid],
            capture_output=True, text=True, cwd=WORKSPACE
        )
        msg = result.stdout.strip()
        result2 = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
            capture_output=True, text=True, cwd=WORKSPACE,
            env={**os.environ, "WORKSPACE": WORKSPACE}
        )
        return (msg + "\n\n" + result2.stdout.strip()) if result2.returncode == 0 else msg

    elif cmd == "set_next":
        tid = args[0] if args else ""
        result = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/workbench_control.py", "set_next", tid],
            capture_output=True, text=True, cwd=WORKSPACE
        )
        msg = result.stdout.strip()
        result2 = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
            capture_output=True, text=True, cwd=WORKSPACE,
            env={**os.environ, "WORKSPACE": WORKSPACE}
        )
        return (msg + "\n\n" + result2.stdout.strip()) if result2.returncode == 0 else msg

    elif cmd == "edit":
        content = args[0] if args else ""
        result = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/workbench_control.py", "edit", content],
            capture_output=True, text=True, cwd=WORKSPACE
        )
        msg = result.stdout.strip()
        result2 = subprocess.run(
            ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
            capture_output=True, text=True, cwd=WORKSPACE,
            env={**os.environ, "WORKSPACE": WORKSPACE}
        )
        return (msg + "\n\n" + result2.stdout.strip()) if result2.returncode == 0 else msg

    return None

if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else ""
    if not text:
        text = sys.stdin.read().strip()
    result = handle_workbench_command(text)
    if result:
        print(result)
    else:
        print("NOT_WORKBENCH_COMMAND")
