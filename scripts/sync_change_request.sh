#!/usr/bin/env bash
# sync_change_request.sh — 规格变更同步
#
# 功能：当 spec 变更时刷新任务图，打回失效任务
# 用法：bash scripts/sync_change_request.sh <feature_id>
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

FEATURE_ID="${1:-}"
SPEC_DIR="$AUTODEV/specs/$FEATURE_ID"
SPEC="$SPEC_DIR/spec.md"
TASK_STATE="$AUTODEV/runtime/task_state.json"
FAILURES="$AUTODEV/runtime/failures.md"
PROGRESS="$AUTODEV/runtime/progress.md"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

if [[ -z "$FEATURE_ID" ]]; then
    echo "[sync_change] ERROR: 必须提供 feature_id" >&2
    exit 1
fi

if [[ ! -f "$SPEC" ]]; then
    echo "[sync_change] ERROR: spec.md 不存在" >&2
    exit 1
fi

echo "[sync_change] 检测 $FEATURE_ID 规格变更..."

# 获取 spec 的修改时间
if [[ -f "$SPEC" ]]; then
    SPEC_MTIME=$(stat -f "%m" "$SPEC" 2>/dev/null || stat -c "%Y" "$SPEC" 2>/dev/null)
else
    echo "[sync_change] ERROR: spec.md 不存在"
    exit 1
fi

# 获取 tasks.md 的修改时间
TASKS="$SPEC_DIR/tasks.md"
if [[ -f "$TASKS" ]]; then
    TASKS_MTIME=$(stat -f "%m" "$TASKS" 2>/dev/null || stat -c "%Y" "$TASKS" 2>/dev/null)
else
    TASKS_MTIME=0
fi

if [[ "$SPEC_MTIME" -gt "$TASKS_MTIME" ]]; then
    echo "[sync_change] ⚠️  spec.md 比 tasks.md 新，触发刷新"
else
    echo "[sync_change] ✅ spec.md 和 tasks.md 一致，无需刷新"
    exit 0
fi

echo "[sync_change] 开始刷新任务图..."

# 找出该 feature 所有 todo/ready 任务，标记为 superseded
SUPERSEDED_COUNT=$(python3 << PYEOF
import json

with open('$TASK_STATE') as f:
    state = json.load(f)

count = 0
for t in state.get('tasks', []):
    if t.get('feature_id') == '$FEATURE_ID' and t.get('status') in ['todo', 'ready']:
        t['rollback_hint'] = 'SPEC_CHANGED_SUPERSEDED'
        t['blocked_reason'] = 'spec 变更后被 sync_change_request.sh 标记为 superseded'
        count += 1

with open('$TASK_STATE', 'w') as f:
    json.dump(state, f, indent=2)

print(count)
PYEOF
)

echo "[sync_change] 标记了 $SUPERSEDED_COUNT 个任务为 superseded"

# 记录到 progress.md
{
    echo ""
    echo "| $(date +%Y-%m-%d) | $TS | spec-change-$FEATURE_ID | ⚠️ superseded | $SUPERSEDED_COUNT 个任务刷新 |"
} >> "$PROGRESS"

# 记录到 failures.md
{
    echo ""
    echo "### [SPEC-CHANGE] 时间：$TS | feature：$FEATURE_ID"
    echo ""
    echo "- **类型**：规格变更触发任务图刷新"
    echo "- **受影响任务**：$SUPERSEDED_COUNT 个（已标记为 superseded）"
    echo "- **触发条件**：spec.md 修改时间 > tasks.md 修改时间"
    echo "- **处理**：tasks.md 需要重新派生"
    echo ""
} >> "$FAILURES"

echo "[sync_change] ✅ 刷新完成"
echo "[sync_change] 💡 下一步：bash scripts/derive_tasks.sh $FEATURE_ID"
