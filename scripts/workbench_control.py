#!/usr/bin/env python3
"""
workbench_control.py — 人类干预控制器
处理暂停/继续/驳回/批准/修改/跳过/阻塞/回退等指令
"""
import json, os, sys
from datetime import datetime

WORKSPACE = os.environ.get("WORKSPACE", "/Users/mima1234/.openclaw/workspace")
WB_DIR = f"{WORKSPACE}/.autodev/runtime"
TS_UTC = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
TS_LOCAL = datetime.utcnow().strftime("%Y-%m-%d %H:%M")

def load_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except:
        return {}

def save_json(path, data):
    with open(path, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def append_timeline(etype, message):
    path = f"{WB_DIR}/workbench_timeline.jsonl"
    entry = {"type": etype, "timestamp": TS_UTC, "message": message}
    with open(path, 'a') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

def update_workbench(**kwargs):
    path = f"{WB_DIR}/workbench_state.json"
    data = load_json(path)
    data["updated_at"] = TS_UTC
    data.update(kwargs)
    save_json(path, data)

def update_step_output(content):
    try:
        with open(f"{WORKSPACE}/.autodev/runtime/current_step_output.md", 'w') as f:
            f.write(content)
    except:
        pass

# === COMMANDS ===

def cmd_pause(reason=""):
    wb = load_json(f"{WB_DIR}/workbench_state.json")
    current = wb.get("workflow")
    if current == "paused":
        return "⚠️ 已经处于暂停状态"
    if current == "idle":
        return "⚠️ 当前没有运行中的流程"
    update_workbench(previous_workflow=current, workflow="paused")
    append_timeline("human_pause", reason or f"从 {current} 暂停")
    return f"⏸ 已暂停（从 {current}）。回复「继续」恢复。"

def cmd_resume():
    wb = load_json(f"{WB_DIR}/workbench_state.json")
    if wb.get("workflow") != "paused":
        return "⚠️ 当前未处于暂停状态"
    prev = wb.get("previous_workflow", "idle")
    update_workbench(workflow=prev, previous_workflow=None)
    append_timeline("human_resume", f"从暂停恢复到 {prev}")
    return f"▶ 已恢复，继续执行（{prev}）"

def cmd_reject(reason=""):
    wb = load_json(f"{WB_DIR}/workbench_state.json")
    current = wb.get("workflow")
    step_output = wb.get("step_output_file", ".autodev/runtime/current_step_output.md")
    # Clear step output and go back to the previous step of current
    update_step_output(f"【被驳回】（{TS_LOCAL}）\n驳回原因：{reason}\n等待重新执行...")
    append_timeline("human_reject", reason or f"驳回了 {current}")
    update_workbench(waiting_human=False, waiting_since=None)
    return f"❌ 已驳回当前步骤。请说明修改要求，系统将基于驳回原因重做。"

def cmd_approve():
    wb = load_json(f"{WB_DIR}/workbench_state.json")
    current = wb.get("workflow")
    if not wb.get("waiting_human"):
        return "⚠️ 当前没有等待确认的节点"
    # Advance to next logical step
    # Special case: plan_confirmation must go to plan_detail
    # Special case: task_generation must go to task_queue
    if current == "plan_confirmation":
        next_step = "plan_detail"
    elif current == "task_generation":
        next_step = "task_queue"
    else:
        step_order = ["idle", "requirement_analysis", "requirement_breakdown", "solution_planning", "plan_confirmation", "plan_detail", "task_generation", "task_queue", "executing", "verifying", "waiting_confirmation", "completed"]
        try:
            idx = step_order.index(current)
            next_step = step_order[idx + 1] if idx + 1 < len(step_order) else "completed"
        except:
            next_step = "executing"
    update_workbench(workflow=next_step, waiting_human=False, waiting_since=None)
    append_timeline("human_approve", f"批准从 {current} 进入 {next_step}")
    return f"✅ 已批准。进入步骤：{next_step}"

def cmd_edit(new_content):
    wb = load_json(f"{WB_DIR}/workbench_state.json")
    current = wb.get("workflow")
    step_output_path = f"{WORKSPACE}/.autodev/runtime/current_step_output.md"
    with open(step_output_path, 'w') as f:
        f.write(f"【已修改】（{TS_LOCAL}）\n新内容：\n{new_content}\n")
    append_timeline("human_edit", f"修改了 {current} 的产出内容")
    return f"✅ 已修改当前步骤产出。回复「批准」继续流程。"

def cmd_skip_task(task_id=None):
    # Skip current task or specified task
    tasks = load_json(f"{WB_DIR}/task_state.json")
    target = task_id or load_json(f"{WB_DIR}/workbench_state.json").get("current_task_id")
    if not target:
        return "⚠️ 没有可跳过的任务"
    updated = False
    for t in tasks.get("tasks", []):
        if t["task_id"] == target:
            t["status"] = "ready"
            # Remove from in_progress
            if target in tasks["by_status"].get("in_progress", []):
                tasks["by_status"]["in_progress"].remove(target)
            tasks["by_status"].setdefault("ready", []).append(target)
            updated = True
            break
    if updated:
        save_json(f"{WB_DIR}/task_state.json", tasks)
        append_timeline("task_skipped", f"跳过任务 {target}")
        return f"⏭ 已跳过任务 {target}，重新放回就绪队列"
    return f"⚠️ 未找到任务 {target}"

def cmd_block_task(task_id, reason=""):
    tasks = load_json(f"{WB_DIR}/task_state.json")
    found = False
    for t in tasks.get("tasks", []):
        if t["task_id"] == task_id:
            t["status"] = "blocked"
            t["blocked_reason"] = reason
            for s in ["ready", "in_progress", "todo"]:
                if task_id in tasks["by_status"].get(s, []):
                    tasks["by_status"][s].remove(task_id)
            tasks["by_status"].setdefault("blocked", []).append(task_id)
            found = True
            break
    if found:
        save_json(f"{WB_DIR}/task_state.json", tasks)
        append_timeline("task_blocked", f"任务 {task_id} 被标记阻塞：{reason}")
        return f"🚫 已将任务 {task_id} 标记为阻塞（原因：{reason}）"
    return f"⚠️ 未找到任务 {task_id}"

def cmd_set_next_task(task_id):
    tasks = load_json(f"{WB_DIR}/task_state.json")
    found = any(t["task_id"] == task_id for t in tasks.get("tasks", []))
    if not found:
        return f"⚠️ 未找到任务 {task_id}"
    update_workbench(next_task_id=task_id)
    append_timeline("force_next_task", f"手动指定下一个任务为 {task_id}")
    return f"⏭ 已手动指定下一个任务为 {task_id}。当前任务完成后将执行此项。"

def cmd_require_confirm():
    wb = load_json(f"{WB_DIR}/workbench_state.json")
    current = wb.get("workflow")
    update_workbench(waiting_human=True, waiting_since=TS_LOCAL)
    append_timeline("require_confirm", f"进入等待确认：{current}")
    return f"⏳ 已进入等待确认状态。回复「批准」继续或「驳回」要求重做。"

def cmd_set_step(step, output=""):
    """Set current step and optionally its output"""
    # Gate steps (plan_confirmation, waiting_confirmation) require human action
    gate_steps = {"plan_confirmation", "task_generation", "waiting_confirmation"}
    is_gate = step in gate_steps
    update_workbench(
        workflow=step,
        waiting_human=is_gate,
        waiting_since=TS_LOCAL if is_gate else None
    )
    if output:
        with open(f"{WORKSPACE}/.autodev/runtime/current_step_output.md", 'w') as f:
            f.write(output)
    append_timeline("step_enter", step)
    wait_msg = "（已自动进入等待确认状态）" if is_gate else ""
    return f"🟢 进入步骤：{step}{wait_msg}"

def cmd_task_claimed(task_id, task_title):
    wb = load_json(f"{WB_DIR}/workbench_state.json")
    update_workbench(current_task_id=task_id, current_task_title=task_title,
                     workflow="executing", waiting_human=False, waiting_since=None)
    append_timeline("task_claimed", f"{task_id}: {task_title}")
    output = f"【任务已领取】（{TS_LOCAL}）\n任务ID：{task_id}\n任务名称：{task_title}\n当前状态：执行中\n等待完成..."
    with open(f"{WORKSPACE}/.autodev/runtime/current_step_output.md", 'w') as f:
        f.write(output)
    return f"⚙️ 已领取任务：{task_id} {task_title}"

def cmd_task_completed(task_id):
    wb = load_json(f"{WB_DIR}/workbench_state.json")
    tasks = load_json(f"{WB_DIR}/task_state.json")
    # Mark task as verified
    for t in tasks.get("tasks", []):
        if t["task_id"] == task_id:
            old = t["status"]
            t["status"] = "verified"
            for s in ["in_progress", "ready"]:
                if task_id in tasks["by_status"].get(s, []):
                    tasks["by_status"][s].remove(task_id)
            tasks["by_status"].setdefault("verified", []).append(task_id)
            break
    save_json(f"{WB_DIR}/task_state.json", tasks)
    update_workbench(current_task_id=None, current_task_title=None,
                     workflow="waiting_confirmation", waiting_human=True, waiting_since=TS_LOCAL)
    append_timeline("task_completed", f"{task_id} 完成，等待验证")
    return f"✅ 任务 {task_id} 已完成，进入验证阶段"

def cmd_status():
    """Just render current workbench status"""
    import subprocess
    result = subprocess.run(["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
                          capture_output=True, text=True, cwd=WORKSPACE,
                          env={**os.environ, "WORKSPACE": WORKSPACE})
    return result.stdout if result.returncode == 0 else "⚠️ 无法渲染工作台"

# === COMMAND ROUTER ===

COMMANDS = {
    "pause": cmd_pause,
    "继续": cmd_resume,
    "resume": cmd_resume,
    "驳回": cmd_reject,
    "reject": cmd_reject,
    "批准": cmd_approve,
    "approve": cmd_approve,
    "修改": cmd_edit,
    "edit": cmd_edit,
    "skip": cmd_skip_task,
    "跳过": cmd_skip_task,
    "block": cmd_block_task,
    "阻塞": cmd_block_task,
    "next": cmd_set_next_task,
    "指定": cmd_set_next_task,
    "require_confirm": cmd_require_confirm,
    "require_confirmation": cmd_require_confirm,
    "set_step": cmd_set_step,
    "status": cmd_status,
    "任务已领取": cmd_task_claimed,
    "task_claimed": cmd_task_claimed,
    "任务完成": cmd_task_completed,
    "task_completed": cmd_task_completed,
}

def route(user_input):
    user_input = user_input.strip()
    if not user_input:
        return cmd_status()

    # Parse command and args
    parts = user_input.split(maxsplit=1)
    cmd = parts[0].lower()
    args = parts[1] if len(parts) > 1 else ""

    # Route
    if cmd in COMMANDS:
        fn = COMMANDS[cmd]
        # Handle commands that need args
        if cmd in ("edit", "修改"):
            if not args:
                return "⚠️ 请说明要修改的内容，例如：「修改 新的方案描述」"
            return fn(args)
        elif cmd in ("skip", "跳过"):
            return fn(args or None)
        elif cmd in ("block", "阻塞"):
            if not args:
                return "⚠️ 请指定要阻塞的任务ID，例如：「阻塞 001-003」"
            parts2 = args.split(maxsplit=1)
            tid = parts2[0]
            reason = parts2[1] if len(parts2) > 1 else ""
            return fn(tid, reason)
        elif cmd in ("next", "指定"):
            if not args:
                return "⚠️ 请指定任务ID，例如：「指定 001-004」"
            return fn(args.strip())
        elif cmd == "set_step":
            parts2 = args.split(maxsplit=1)
            step = parts2[0]
            output = parts2[1] if len(parts2) > 1 else ""
            return fn(step, output)
        elif cmd == "task_claimed":
            parts2 = args.split(maxsplit=1)
            return fn(parts2[0], parts2[1] if len(parts2) > 1 else "")
        elif cmd == "reject" or cmd == "驳回":
            return fn(args)
        else:
            return fn(args) if fn.__code__.co_argcount > 0 else fn()
    else:
        return f"⚠️ 未知指令：「{cmd}」\n可用的指令：{' / '.join(sorted(set(COMMANDS.keys()))) if not isinstance(list(COMMANDS.keys())[0], str) else '/'.join(sorted(COMMANDS.keys()))}"

if __name__ == "__main__":
    user_input = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else ""
    if not user_input and os.isatty(0):
        print("Usage: python3 workbench_control.py <command> [args]")
        print("Commands:", list(COMMANDS.keys()))
        sys.exit(1)
    if not user_input:
        user_input = sys.stdin.read().strip()
    print(route(user_input))
