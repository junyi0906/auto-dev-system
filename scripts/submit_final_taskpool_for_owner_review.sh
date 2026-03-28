#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[submit_final_taskpool] === 提交最终任务池供主人确认 ==="

if [[ ! -f "$FEATURE_DIR/final_taskpool.md" ]]; then
    echo "ERROR: final_taskpool.md 不存在" >&2
    exit 1
fi

PENDING_REVIEWS="$AUTODEV/runtime/pending_owner_reviews.json"
REVIEW_ID="final_taskpool-$(date +%Y%m%d-%H%M%S)"
REVIEW_DIR="$FEATURE_DIR/owner_reviews/$REVIEW_ID"
mkdir -p "$REVIEW_DIR"

python3 "$SCRIPT_DIR/generate_review_package.py" \
    gen_final_taskpool "$AUTODEV" "$FEATURE_ID" "$TS" "$FEATURE_DIR"

echo ""
echo "Review Package: $REVIEW_DIR"
echo ""
echo "请主人审查后告知：approved / major / minor / rejected"
echo ""
echo "当前状态：waiting_owner_final_taskpool_review"
echo "系统已停机，等待主人确认"
