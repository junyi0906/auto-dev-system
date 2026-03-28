#!/usr/bin/env bash
# recover.sh — 从快照恢复（10文件覆盖版）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
SNAPSHOT_DIR="$AUTODEV/snapshots"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
LOG_FILE="$AUTODEV/runtime/recovery_execution_log.txt"

# 10个需恢复的运行时文件
RUNTIME_FILES=(
    "loop_state.json"
    "task_state.json"
    "active_feature.json"
    "plan_issue_ledger.json"
    "taskpool_issue_ledger.json"
    "plan_eval_round_state.json"
    "taskpool_eval_round_state.json"
    "plan_eval_config.json"
    "taskpool_eval_config.json"
    "owner_review_decision.json"
)

echo "[recover] === 恢复开始: $TS ==="

# 确定快照目录
if [[ $# -ge 1 ]]; then
    SNAP_ID="$1"
    SNAP_DIR="$SNAPSHOT_DIR/$SNAP_ID"
else
    SNAP_DIR=$(ls -td "$SNAPSHOT_DIR"/snapshot-*/ 2>/dev/null | head -1 || echo "")
    if [[ -z "$SNAP_DIR" ]]; then
        echo "ERROR: 无可用快照" >&2
        exit 1
    fi
    SNAP_ID=$(basename "$SNAP_DIR")
fi

echo "[recover] 使用快照: $SNAP_ID"

# 检查 manifest
MANIFEST="$SNAP_DIR/manifest.json"
if [[ ! -f "$MANIFEST" ]]; then
    echo "ERROR: manifest.json 不存在: $MANIFEST" >&2
    exit 1
fi

# 恢复前备份
BACKUP_DIR="$SNAPSHOT_DIR/pre-recovery-backup-$SNAP_ID"
mkdir -p "$BACKUP_DIR"
for f in "${RUNTIME_FILES[@]}"; do
    [[ -f "$AUTODEV/runtime/$f" ]] && cp "$AUTODEV/runtime/$f" "$BACKUP_DIR/"
done
echo "[recover] 备份已保存: $BACKUP_DIR"

# 执行恢复
RESTORED=0
FAILED=0
for f in "${RUNTIME_FILES[@]}"; do
    SRC="$SNAP_DIR/$f"
    DST="$AUTODEV/runtime/$f"
    if [[ -f "$SRC" ]]; then
        cp "$SRC" "$DST" && echo "[recover] 恢复: $f" || { echo "[recover] 失败: $f"; FAILED=$((FAILED+1)); }
        RESTORED=$((RESTORED+1))
    else
        echo "[recover] 跳过（快照中不存在）: $f"
    fi
done

# 生成恢复日志
cat > "$LOG_FILE" << LOGEOF
Recovery Execution Log
Timestamp: $TS
Snapshot: $SNAP_ID
Restored: $RESTORED
Failed: $FAILED
Files:
LOGEOF
for f in "${RUNTIME_FILES[@]}"; do
    echo "  $f" >> "$LOG_FILE"
done

echo "[recover] === 恢复完成: $RESTORED restored, $FAILED failed ==="
