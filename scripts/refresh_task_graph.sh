#!/usr/bin/env bash
# refresh_task_graph.sh — 规格变更后刷新任务图
#
# 功能：检测 spec 变更并标记需要刷新的任务
# 用法：bash scripts/refresh_task_graph.sh <feature_id>
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

FEATURE_ID="${1:-}"
SPEC_DIR="$AUTODEV/specs/$FEATURE_ID"
TASK_STATE="$AUTODEV/runtime/task_state.json"

if [[ -z "$FEATURE_ID" ]]; then
    echo "[refresh_task_graph] ERROR: 必须提供 feature_id" >&2
    exit 1
fi

if [[ ! -f "$SPEC_DIR/spec.md" ]] || [[ ! -f "$SPEC_DIR/tasks.md" ]]; then
    echo "[refresh_task_graph] ERROR: spec.md 或 tasks.md 不存在" >&2
    exit 1
fi

echo "[refresh_task_graph] 检测 $FEATURE_ID 规格变更..."

SPEC_MTIME=$(stat -f "%m" "$SPEC_DIR/spec.md" 2>/dev/null || stat -c "%Y" "$SPEC_DIR/spec.md" 2>/dev/null)
TASKS_MTIME=$(stat -f "%m" "$SPEC_DIR/tasks.md" 2>/dev/null || stat -c "%Y" "$SPEC_DIR/tasks.md" 2>/dev/null)

if [[ "$SPEC_MTIME" -gt "$TASKS_MTIME" ]]; then
    echo "[refresh_task_graph] ⚠️  spec.md 比 tasks.md 新，需要刷新"

    python3 << PYEOF
import json

with open('$TASK_STATE') as f:
    state = json.load(f)

superseded_count = 0
for t in state.get('tasks', []):
    if t.get('feature_id') == '$FEATURE_ID' and t.get('status') in ['todo', 'ready']:
        t['rollback_hint'] = 'SPEC_CHANGED_REFRESH'
        t['blocked_reason'] = 'spec 变更后被标记，需重新派生'
        superseded_count += 1

with open('$TASK_STATE', 'w') as f:
    json.dump(state, f, indent=2)

print(f"[refresh_task_graph] 标记了 {superseded_count} 个任务需要刷新")
PYEOF

    echo "[refresh_task_graph] 💡 下一步：bash scripts/derive_tasks.sh $FEATURE_ID"
else
    echo "[refresh_task_graph] ✅ 无需刷新，spec.md 和 tasks.md 一致"
fi
