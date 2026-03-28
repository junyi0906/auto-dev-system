#!/bin/bash
# submit_requirement_spec_for_owner_review.sh - 提交需求文档供主人审查
# 用法: bash scripts/submit_requirement_spec_for_owner_review.sh <feature_id>

set -e

FEATURE_ID="$1"

if [ -z "$FEATURE_ID" ]; then
  echo "用法: bash scripts/submit_requirement_spec_for_owner_review.sh <feature_id>"
  exit 1
fi

WORKSPACE="/Users/mima1234/.openclaw/workspace"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

echo "=============================================="
echo "提交需求文档供主人审查"
echo "feature_id: $FEATURE_ID"
echo "=============================================="

# 检查门禁 G-R7
EVAL_STATE="$WORKSPACE/.autodev/runtime/requirement_eval_round_state.json"
if [ -f "$EVAL_STATE" ]; then
  CURRENT_ROUND=$(grep -o '"current_round"[[:space:]]*:[[:space:]]*[0-9]*' "$EVAL_STATE" | grep -o '[0-9]*' || echo "0")
  if [ "$CURRENT_ROUND" -lt 1 ]; then
    echo "错误: G-R7 门禁失败 - 需求评估尚未完成"
    exit 1
  fi
fi

# 检查需求文档
REQ_SPEC="$WORKSPACE/requirements/requirement_spec.md"
if [ ! -f "$REQ_SPEC" ]; then
  echo "错误: G-R6 门禁失败 - 需求文档不存在"
  exit 1
fi

# 更新状态为等待主人审查
jq ".status = \"waiting_owner_requirement_spec_review\" | .pending_owner_review = \"requirement_spec\" | .last_updated = \"$TIMESTAMP\"" \
  "$WORKSPACE/.autodev/runtime/requirement_state.json" > /tmp/req_state.json && \
  mv /tmp/req_state.json "$WORKSPACE/.autodev/runtime/requirement_state.json"

# 初始化 owner_requirement_review.json
cat > "$WORKSPACE/.autodev/runtime/owner_requirement_review.json" << EOF
{
  "feature_id": "$FEATURE_ID",
  "spec_review": {
    "status": "pending",
    "reviewed_at": "",
    "decision": "",
    "feedback": ""
  },
  "freeze_review": {
    "status": "pending",
    "reviewed_at": "",
    "decision": "",
    "feedback": ""
  }
}
EOF

echo ""
echo "✓ 状态已更新: waiting_owner_requirement_spec_review"
echo ""
echo "【通知主人】"
echo "=============================================="
echo "需求文档已生成，请主人审查。"
echo ""
echo "文件: requirements/requirement_spec.md"
echo "feature_id: $FEATURE_ID"
echo ""
echo "主人请回复以下选项之一："
echo "  - approved: 需求文档通过，可冻结"
echo "  - revision: 需要修改，请说明"
echo "  - need_more_clarification: 需要更多澄清"
echo "=============================================="
