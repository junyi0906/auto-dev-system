#!/usr/bin/env bash
# submit_final_plan_for_owner_review.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[submit_final_plan] === 提交最终方案供主人终审 ==="

if [[ ! -f "$FEATURE_DIR/final_plan.md" ]]; then
    echo "ERROR: final_plan.md 不存在" >&2; exit 1
fi

PENDING_REVIEWS="$AUTODEV/runtime/pending_owner_reviews.json"
[[ ! -f "$PENDING_REVIEWS" ]] && echo "ERROR: pending_owner_reviews.json 不存在" >&2 && exit 1

REVIEW_ID="final_plan-$(date +%Y%m%d-%H%M%S)"
REVIEW_DIR="$FEATURE_DIR/owner_reviews/$REVIEW_ID"
mkdir -p "$REVIEW_DIR"

# Generate review files via Python script
python3 "$SCRIPT_DIR/generate_review_package.py" \
    gen_final_plan "$AUTODEV" "$FEATURE_ID" "$FEATURE_DIR" "$TS" "$REVIEW_DIR"

echo ""
echo "=========================================="
echo "Review Package 已生成：$REVIEW_DIR"
echo "=========================================="
echo ""
echo "请主人审查："
echo "  1. $REVIEW_DIR/final_plan.md"
echo "  2. $REVIEW_DIR/review_summary.md"
echo ""
echo "告知助手：approved / major / minor / rejected"
echo ""

# Update state to waiting_owner_final_plan_review
python3 "$SCRIPT_DIR/generate_review_package.py" \
    update_waiting "$AUTODEV" "$FEATURE_ID" "$TS" "$REVIEW_ID" "$REVIEW_DIR" final_plan "$PENDING_REVIEWS"

echo ""
echo "当前状态：waiting_owner_final_plan_review"
echo "⚠️  系统已停机，等待主人确认"
