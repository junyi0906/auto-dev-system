#!/usr/bin/env bash
# submit_taskpool_eval_spec_for_owner_review.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[submit_taskpool_eval_spec] === 提交任务池评估标准供主人审查 ==="

if [[ ! -f "$FEATURE_DIR/taskpool_eval_spec.md" ]]; then
    echo "ERROR: taskpool_eval_spec.md 不存在" >&2
    exit 1
fi

PENDING_REVIEWS="$AUTODEV/runtime/pending_owner_reviews.json"
[[ ! -f "$PENDING_REVIEWS" ]] && echo "ERROR: pending_owner_reviews.json 不存在（G25 未通过）" >&2 && exit 1

REVIEW_ID="taskpool_evalspec-$(date +%Y%m%d-%H%M%S)"
REVIEW_DIR="$FEATURE_DIR/owner_reviews/$REVIEW_ID"
mkdir -p "$REVIEW_DIR"

python3 "$SCRIPT_DIR/generate_review_package.py" \
    gen_taskpool_evalspec "$AUTODEV" "$FEATURE_ID" "$TS"

echo ""
echo "Review Package: $REVIEW_DIR"
echo ""
echo "请主人审查以下文件："
echo ""
echo "  1. $REVIEW_DIR/taskpool_eval_spec.md"
echo "  2. $REVIEW_DIR/review_summary.md"
echo "  3. $REVIEW_DIR/key_risks.md"
echo ""
echo "做出决定后，告知助手："
echo "  bash scripts/record_owner_review_decision.sh $FEATURE_ID taskpool_evalspec approved"
echo ""
echo "当前状态：waiting_owner_taskpool_evalspec_review"
echo "⚠️  系统已停机，等待主人确认"
