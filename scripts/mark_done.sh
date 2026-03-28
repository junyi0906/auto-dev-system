#!/usr/bin/env bash
# mark_done.sh — 将 verified 任务标记为 done
#
# 功能：将通过验证的任务从 verified 移到 done
# 用法：bash scripts/mark_done.sh <task_id>
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

TASK_ID="${1:-}"
TASK_STATE="$AUTODEV/runtime/task_state.json"
LOOP_STATE="$AUTODEV/runtime/loop_state.json"
PROGRESS="$AUTODEV/runtime/progress.md"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

if [[ -z "$TASK_ID" ]]; then
    echo "[mark_done] ERROR: 必须提供 task_id" >&2
    exit 1
fi

# 检查任务是否在 verified
IS_VERIFIED=$(python3 -c "
import json
with open('$TASK_STATE') as f:
    state = json.load(f)
print('YES' if '$TASK_ID' in state.get('by_status', {}).get('verified', []) else 'NO')
" 2>&1)

if [[ "$IS_VERIFIED" != "YES" ]]; then
    echo "[mark_done] ERROR: 任务 $TASK_ID 不在 verified 状态" >&2
    echo "[mark_done] 请先运行 verify.sh $TASK_ID" >&2
    exit 1
fi

# 移动到 done
python3 << PYEOF
import json, datetime

now = '$TS'

with open('$TASK_STATE') as f:
    state = json.load(f)

# 从 verified 移除
if '$TASK_ID' in state['by_status'].get('verified', []):
    state['by_status']['verified'].remove('$TASK_ID')

# 加入 done
state['by_status'].setdefault('done', []).append('$TASK_ID')

# 更新任务对象
for t in state.get('tasks', []):
    if t.get('task_id') == '$TASK_ID':
        t['status'] = 'done'
        break

with open('$TASK_STATE', 'w') as f:
    json.dump(state, f, indent=2, ensure_ascii=False)

print("task_state.json 已更新：$TASK_ID → done")
PYEOF

# 更新 loop_state
python3 << PYEOF
import json

with open('$LOOP_STATE') as f:
    loop = json.load(f)

loop['total_completed'] = loop.get('total_completed', 0) + 1
loop['consecutive_failures'] = 0
loop['status'] = 'idle'

with open('$LOOP_STATE', 'w') as f:
    json.dump(loop, f, indent=2)
PYEOF

# 写 progress.md
{
    echo ""
    echo "| $(date +%Y-%m-%d) | $TS | $TASK_ID | ✅ done | verified 后标记 |"
} >> "$PROGRESS"

echo "[mark_done] ✅ 任务 $TASK_ID 已标记为 done"
echo "[mark_done] 总完成任务：$(python3 -c "import json; print(json.load(open('$LOOP_STATE')).get('total_completed',0))")"
