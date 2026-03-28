#!/usr/bin/env bash
# pick_next_task.sh — 选择下一个任务
#
# 功能：从 task_state.json 选择最重要的 ready 任务
# 用法：bash scripts/pick_next_task.sh
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

TASK_STATE="$AUTODEV/runtime/task_state.json"

if [[ ! -f "$TASK_STATE" ]]; then
    echo "[pick_next_task] ERROR: task_state.json 不存在" >&2
    echo "请先运行 bash scripts/bootstrap_system.sh" >&2
    exit 1
fi

# 读取 ready 任务
READY_TASKS=$(python3 -c "
import json, sys, os

if not os.path.exists('$TASK_STATE'):
    print('STATE_NOT_FOUND')
    sys.exit(0)

with open('$TASK_STATE') as f:
    state = json.load(f)

ready = state.get('by_status', {}).get('ready', [])
if not ready:
    print('NO_READY_TASKS')
    sys.exit(0)

# 按 depends_on 拓扑排序（简化版：按出现顺序）
task_ids = ready[:]

# 选择第一个
task_id = task_ids[0]

# 找到任务详情
for t in state.get('tasks', []):
    if t.get('task_id') == task_id:
        print(json.dumps(t))
        break
else:
    print('TASK_NOT_FOUND')
" 2>&1 || echo "ERROR")

if [[ "$READY_TASKS" == "NO_READY_TASKS" ]]; then
    echo "[pick_next_task] 无 ready 任务，系统空闲"
    exit 0
fi

if [[ "$READY_TASKS" == "ERROR" ]] || [[ "$READY_TASKS" == "TASK_NOT_FOUND" ]] || [[ "$READY_TASKS" == "STATE_NOT_FOUND" ]]; then
    echo "[pick_next_task] ERROR: 无法读取 ready 任务" >&2
    exit 1
fi

TASK_ID=$(echo "$READY_TASKS" | python3 -c "import json,sys; print(json.load(sys.stdin).get('task_id',''))")
FEATURE_ID=$(echo "$READY_TASKS" | python3 -c "import json,sys; print(json.load(sys.stdin).get('feature_id',''))")
TITLE=$(echo "$READY_TASKS" | python3 -c "import json,sys; print(json.load(sys.stdin).get('title',''))")
PURPOSE=$(echo "$READY_TASKS" | python3 -c "import json,sys; print(json.load(sys.stdin).get('purpose',''))")

echo "[pick_next_task] 选中任务：$TASK_ID"
echo "[pick_next_task] Feature：$FEATURE_ID"
echo "[pick_next_task] 标题：$TITLE"
echo "[pick_next_task] 目的：$PURPOSE"

# 输出任务 ID（供主循环使用）
echo "$TASK_ID"
