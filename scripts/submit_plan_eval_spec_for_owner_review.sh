#!/usr/bin/env bash
# submit_plan_eval_spec_for_owner_review.sh — 提交方案评估标准供主人审查
#
# 功能：生成 review package，更新状态为 waiting_owner，写入待确认清单，然后停机
# 用法：bash scripts/submit_plan_eval_spec_for_owner_review.sh <feature_id>
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[submit_plan_eval_spec] === 提交方案评估标准供主人审查 ==="

# G4 check
if [[ ! -f "$FEATURE_DIR/plan_eval_spec.md" ]]; then
    echo "ERROR: plan_eval_spec.md 不存在（G4 未通过）" >&2; exit 1
fi

# G25 check
PENDING_REVIEWS="$AUTODEV/runtime/pending_owner_reviews.json"
if [[ ! -f "$PENDING_REVIEWS" ]]; then
    echo "ERROR: pending_owner_reviews.json 不存在（G25 未通过）" >&2; exit 1
fi

# Generate review package
RESULT=$(python3 "$SCRIPT_DIR/generate_review_package.py" \
    gen_plan_evalspec "$AUTODEV" "$FEATURE_ID" "$TS" 2>&1)

REVIEW_ID=$(echo "$RESULT" | grep '^REVIEW_ID=' | cut -d= -f2)
REVIEW_DIR=$(echo "$RESULT" | grep '^REVIEW_DIR=' | cut -d= -f2)

echo ""
echo "=========================================="
echo "Review Package 已生成：$REVIEW_DIR"
echo "=========================================="
echo ""
echo "请主人审查以下文件："
echo ""
echo "  1. $REVIEW_DIR/plan_eval_spec.md"
echo "     （评估标准原文）"
echo ""
echo "  2. $REVIEW_DIR/review_summary.md"
echo "     （审查摘要）"
echo ""
echo "  3. $REVIEW_DIR/key_risks.md"
echo "     （关键风险）"
echo ""
echo "做出决定后，告知助手："
echo "  bash scripts/record_owner_review_decision.sh $FEATURE_ID plan_evalspec approved"
echo ""
echo "或回复：approved / revise / rejected"
echo ""
echo "当前状态：waiting_owner_plan_evalspec_review"
echo "⚠️  系统已停机，等待主人确认"
