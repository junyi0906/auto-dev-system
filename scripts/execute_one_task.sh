#!/usr/bin/env bash
# execute_one_task.sh — 执行单个任务（通过标准管道）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

TASK_ID="${1:?用法：bash $0 <task_id>}"
FEATURE_ID="${2:-}"

if [[ -z "$FEATURE_ID" ]]; then
    FEATURE_ID=$(python3 -c "import json; print(json.load(open('$AUTODEV/runtime/feature_state.json')).get('feature_id',''))" 2>/dev/null || echo "")
fi

echo "[execute_one_task] === 执行任务（feature: $FEATURE_ID, task: $TASK_ID）==="

FS="$AUTODEV/runtime/feature_state.json"
TS_FILE="$AUTODEV/runtime/task_state.json"

if [[ ! -f "$FS" ]]; then echo "ERROR: feature_state.json 不存在（G1）" >&2; exit 1; fi
if [[ ! -f "$TS_FILE" ]]; then echo "ERROR: task_state.json 不存在（G2）" >&2; exit 1; fi

CURRENT_FEATURE=$(python3 -c "import json; print(json.load(open('$FS')).get('feature_id',''))" 2>/dev/null || echo "")
if [[ -n "$FEATURE_ID" && "$CURRENT_FEATURE" != "$FEATURE_ID" ]]; then echo "ERROR: feature_id 不匹配（G3）" >&2; exit 1; fi
if [[ -z "$CURRENT_FEATURE" ]]; then echo "ERROR: feature_id 为空（G4）" >&2; exit 1; fi

echo "[execute_one_task] G17: 调用 check_owner_gate.py..."
G17_RESULT=$(python3 "$SCRIPT_DIR/check_owner_gate.py" "$FEATURE_ID" 2>&1)
G17_RC=$?
if [[ $G17_RC -ne 0 ]]; then
    echo "[execute_one_task] ERROR: 主人门禁未通过"
    echo "$G17_RESULT"
    echo "[execute_one_task] 门禁 G17 未通过" >&2
    exit 1
fi
echo "[execute_one_task] G17 检查通过"

TASK_STATUS=$(python3 -c "
import json
tasks = json.load(open('$TS_FILE')).get('tasks', [])
for t in tasks:
    if t.get('task_id') == '$TASK_ID':
        print(t.get('status',''))
        break
" 2>/dev/null || echo "")

if [[ -z "$TASK_STATUS" ]]; then echo "ERROR: TASK_ID not in task_state.json（G5）" >&2; exit 1; fi
if [[ "$TASK_STATUS" != "todo" && "$TASK_STATUS" != "ready" ]]; then echo "ERROR: TASK_STATUS=$TASK_STATUS（G6）" >&2; exit 1; fi

DEPS_MET=$(python3 -c "
import json
tasks = json.load(open('$TS_FILE')).get('tasks', [])
current = next((t for t in tasks if t.get('task_id')=='$TASK_ID'), None)
if not current: print('missing'); exit
deps = current.get('depends_on', [])
if not deps: print('ok'); exit
task_map = {t.get('task_id'): t for t in tasks}
for dep in deps:
    t = task_map.get(dep)
    if not t or t.get('status') not in ('done', 'verified'): print('blocked'); exit
print('ok')
" 2>/dev/null)

if [[ "$DEPS_MET" != "ok" ]]; then echo "ERROR: 依赖任务未完成（G7）" >&2; exit 1; fi
echo "[execute_one_task] G5/G6/G7 通过: TASK_STATUS=$TASK_STATUS"

FEATURE_DIR="$AUTODEV/specs/$CURRENT_FEATURE"
SCRIPT_PATH=$(python3 -c "
import json
tasks = json.load(open('$TS_FILE')).get('tasks', [])
for t in tasks:
    if t.get('task_id') == '$TASK_ID':
        print(t.get('script',''))
        break
" 2>/dev/null || echo "")

if [[ -z "$SCRIPT_PATH" ]]; then echo "ERROR: no script for TASK_ID" >&2; exit 1; fi

if [[ "$SCRIPT_PATH" == /* ]]; then ACTUAL_SCRIPT="$SCRIPT_PATH"
else ACTUAL_SCRIPT="$FEATURE_DIR/scripts/$SCRIPT_PATH"; fi

if [[ ! -f "$ACTUAL_SCRIPT" ]]; then echo "ERROR: script not found: $ACTUAL_SCRIPT" >&2; exit 1; fi
echo "[execute_one_task] 执行: $ACTUAL_SCRIPT"

python3 -c "
import json
from datetime import datetime
data = json.load(open('$TS_FILE'))
for t in data.get('tasks', []):
    if t.get('task_id') == '$TASK_ID':
        t['status'] = 'in_progress'
        t['started_at'] = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
        break
json.dump(data, open('$TS_FILE', 'w'), indent=2)
"

bash "$ACTUAL_SCRIPT" && SCRIPT_RC=0 || SCRIPT_RC=$?

if [[ $SCRIPT_RC -eq 0 ]]; then
    echo "[execute_one_task] 脚本执行成功"
    python3 -c "
import json
from datetime import datetime
data = json.load(open('$TS_FILE'))
for t in data.get('tasks', []):
    if t.get('task_id') == '$TASK_ID':
        t['status'] = 'done'
        t['completed_at'] = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
        break
json.dump(data, open('$TS_FILE', 'w'), indent=2)
"
    echo "[execute_one_task] done: $TASK_ID"
else
    echo "[execute_one_task] FAILED (RC=$SCRIPT_RC)"
    python3 -c "
import json
from datetime import datetime
data = json.load(open('$TS_FILE'))
for t in data.get('tasks', []):
    if t.get('task_id') == '$TASK_ID':
        t['status'] = 'failed'
        t['failed_at'] = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
        break
json.dump(data, open('$TS_FILE', 'w'), indent=2)
"
    exit $SCRIPT_RC
fi
