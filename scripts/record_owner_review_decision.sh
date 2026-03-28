#!/usr/bin/env bash
# record_owner_review_decision.sh — 记录主人终审决定
#
# 用法：bash scripts/record_owner_review_decision.sh <feature_id> <target> <decision> [notes]
# target: plan_evalspec | final_plan | taskpool_evalspec | final_taskpool
# decision: approved | major_revision | minor_revision | rejected
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id> <target> <decision>}"
TARGET="${2:?用法：bash $0 <feature_id> <target> <decision>}"
DECISION="${3:?用法：bash $0 <feature_id> <target> <decision>}"
NOTES="$4"
REFLUX_NODE="$5"

echo "[record_owner_review_decision] 记录主人决定..."
echo "feature_id: $FEATURE_ID, target: $TARGET, decision: $DECISION"

# 调用 Python 辅助脚本
RESULT=$(python3 "$SCRIPT_DIR/owner_decision.py" \
    record "$FEATURE_ID" "$TARGET" "$DECISION" "$NOTES" "$REFLUX_NODE" 2>&1)

echo "$RESULT"

if [[ "$RESULT" == *"ERROR"* ]]; then
    echo "主人决策记录失败" >&2
    exit 1
fi

echo ""
echo "=== 主人决定汇总 ==="
echo "target: $TARGET"
echo "decision: $DECISION"
echo ""

if [[ "$DECISION" == "approved" ]]; then
    echo "✅ 已批准"
    if [[ "$TARGET" == "plan_evalspec" ]]; then
        echo "💡 下一步：bash scripts/freeze_plan_eval_spec.sh $FEATURE_ID"
    elif [[ "$TARGET" == "final_plan" ]]; then
        echo "💡 下一步：bash scripts/generate_taskpool_candidate.sh $FEATURE_ID"
    elif [[ "$TARGET" == "taskpool_evalspec" ]]; then
        echo "💡 下一步：bash scripts/freeze_taskpool_eval_spec.sh $FEATURE_ID"
    elif [[ "$TARGET" == "final_taskpool" ]]; then
        echo "💡 系统现在可以进入执行阶段"
    fi
elif [[ "$DECISION" == "major_revision" ]]; then
    echo "⚠️  major 回流：请告知助手要重走哪个闭环"
elif [[ "$DECISION" == "minor_revision" ]]; then
    echo "💡 minor 回流：请告知助手具体修改内容"
elif [[ "$DECISION" == "rejected" ]]; then
    echo "❌ 方案被拒绝"
fi
