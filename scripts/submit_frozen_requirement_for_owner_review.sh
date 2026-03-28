#!/bin/bash
# submit_frozen_requirement_for_owner_review.sh - 提交冻结需求供主人最终批准
# 用法: bash scripts/submit_frozen_requirement_for_owner_review.sh <feature_id>

set -e

FEATURE_ID="$1"

if [ -z "$FEATURE_ID" ]; then
  echo "用法: bash scripts/submit_frozen_requirement_for_owner_review.sh <feature_id>"
  exit 1
fi

WORKSPACE="/Users/mima1234/.openclaw/workspace"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

echo "=============================================="
echo "提交冻结需求供主人最终批准"
echo "feature_id: $FEATURE_ID"
echo "=============================================="

# 检查门禁 G-R9
FROZEN_SPEC="$WORKSPACE/requirements/frozen_requirement_spec.md"
if [ ! -f "$FROZEN_SPEC" ]; then
  echo "错误: G-R9 门禁失败 - 冻结需求文档不存在"
  exit 1
fi

FREEZE_STATE="$WORKSPACE/.autodev/runtime/requirement_freeze_state.json"
if [ -f "$FREEZE_STATE" ]; then
  FREEZE_STATUS=$(grep -o '"freeze_status"[[:space:]]*:[[:space:]]*"[^"]*"' "$FREEZE_STATE" | grep -o '"frozen"' || echo "")
  if [ "$FREEZE_STATUS" != '"frozen"' ]; then
    echo "错误: G-R9 门禁失败 - 需求文档尚未冻结"
    exit 1
  fi
fi

# 更新状态为等待主人最终批准
jq ".status = \"waiting_owner_frozen_requirement_approval\" | .pending_owner_review = \"frozen_requirement\" | .last_updated = \"$TIMESTAMP\"" \
  "$WORKSPACE/.autodev/runtime/requirement_state.json" > /tmp/req_state.json && \
  mv /tmp/req_state.json "$WORKSPACE/.autodev/runtime/requirement_state.json"

# 更新 owner_requirement_review.json
if [ -f "$WORKSPACE/.autodev/runtime/owner_requirement_review.json" ]; then
  jq ".freeze_review.status = \"pending\" | .freeze_review.reviewed_at = \"\"" \
    "$WORKSPACE/.autodev/runtime/owner_requirement_review.json" > /tmp/owner_review.json && \
    mv /tmp/owner_review.json "$WORKSPACE/.autodev/runtime/owner_requirement_review.json"
fi

echo ""
echo "✓ 状态已更新: waiting_owner_frozen_requirement_approval"
echo ""
echo "【通知主人】"
echo "=============================================="
echo "需求文档已冻结，请主人最终批准。"
echo ""
echo "文件: requirements/frozen_requirement_spec.md"
echo "feature_id: $FEATURE_ID"
echo ""
echo "主人请回复以下选项之一："
echo "  - approved: 批准冻结需求，进入方案层"
echo "  - minor: 需要小幅修改，请说明"
echo "  - major: 需要重大修改，请说明"
echo "=============================================="
