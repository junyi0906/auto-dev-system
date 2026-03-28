#!/usr/bin/env bash
# snapshot.sh — 创建稳定点快照
#
# 功能：创建当前状态的快照
# 用法：bash scripts/snapshot.sh [reason]
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

SNAPSHOT_DIR="$AUTODEV/snapshots"
LOOP_STATE="$AUTODEV/runtime/loop_state.json"
TASK_STATE="$AUTODEV/runtime/task_state.json"
ACTIVE_FEATURE="$AUTODEV/runtime/active_feature.json"
LAST_SNAPSHOT="$AUTODEV/runtime/last_stable_snapshot.json"
RUN_METRICS="$AUTODEV/runtime/run_metrics.json"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
REASON="${1:-manual_snapshot}"

mkdir -p "$SNAPSHOT_DIR"

SNAPSHOT_ID="snapshot-$(date +%Y%m%d-%H%M%S)"
echo "[snapshot] 创建快照：$SNAPSHOT_ID"
echo "[snapshot] 原因：$REASON"

# 复制关键状态文件
cp "$LOOP_STATE" "$SNAPSHOT_DIR/loop_state-$SNAPSHOT_ID.json"
cp "$TASK_STATE" "$SNAPSHOT_DIR/task_state-$SNAPSHOT_ID.json"
cp "$ACTIVE_FEATURE" "$SNAPSHOT_DIR/active_feature-$SNAPSHOT_ID.json"

# 更新 last_stable_snapshot.json
python3 << PYEOF
import json

snapshot_info = {
    "snapshot_id": "$SNAPSHOT_ID",
    "created_at": "$TS",
    "loop_state": "loop_state-$SNAPSHOT_ID.json",
    "active_feature": "active_feature-$SNAPSHOT_ID.json",
    "task_state": "task_state-$SNAPSHOT_ID.json",
    "reason": "$REASON"
}

with open('$LAST_SNAPSHOT', 'w') as f:
    json.dump(snapshot_info, f, indent=2)

print("last_stable_snapshot.json 已更新")
PYEOF

# 更新 run_metrics
python3 << PYEOF
import json

if __import__('os').path.exists('$RUN_METRICS'):
    with open('$RUN_METRICS') as f:
        metrics = json.load(f)
else:
    metrics = {}

metrics['snapshots'] = metrics.get('snapshots', 0) + 1

with open('$RUN_METRICS', 'w') as f:
    json.dump(metrics, f, indent=2)
PYEOF

echo "[snapshot] ✅ 快照创建完成：$SNAPSHOT_ID"
echo "[snapshot] 📁 快照目录：$SNAPSHOT_DIR"
echo "[snapshot] 💡 恢复：bash scripts/recover.sh $SNAPSHOT_ID"
