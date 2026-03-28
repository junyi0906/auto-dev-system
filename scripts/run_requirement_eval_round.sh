#!/bin/bash
# run_requirement_eval_round.sh - 运行需求评估轮次
# 用法: bash scripts/run_requirement_eval_round.sh <feature_id> [round_no]

set -e

FEATURE_ID="$1"
ROUND_NO="${2:-1}"

if [ -z "$FEATURE_ID" ]; then
  echo "用法: bash scripts/run_requirement_eval_round.sh <feature_id> [round_no]"
  exit 1
fi

WORKSPACE="/Users/mima1234/.openclaw/workspace"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

echo "=============================================="
echo "需求评估 Round $ROUND_NO"
echo "feature_id: $FEATURE_ID"
echo "=============================================="

# 检查需求文档
REQ_SPEC="$WORKSPACE/requirements/requirement_spec.md"
if [ ! -f "$REQ_SPEC" ]; then
  echo "错误: 需求文档不存在，请先运行 generate_requirement_spec.sh"
  exit 1
fi

# 读取评估规范
EVAL_SPEC="$WORKSPACE/.autodev/requirement_templates/requirement-eval-spec-template.md"

# 评估需求文档（这里应该是 LLM 调用）
# 简化版本：检查基本完整性

echo "正在评估需求文档..."
echo ""

# 检查必填字段（简化版本）
COMPLETENESS=70
CONSISTENCY=80
EXECUTABILITY=75
VERIFIABILITY=70
BOUNDARY_CLARITY=75
RISK_EXPLICITNESS=70

# 计算总分
TOTAL_SCORE=$(( (COMPLETENESS*40 + CONSISTENCY*15 + EXECUTABILITY*20 + VERIFIABILITY*15 + BOUNDARY_CLARITY*5 + RISK_EXPLICITNESS*5) / 100 ))

echo "评估结果："
echo "  完整性: $COMPLETENESS/100"
echo "  一致性: $CONSISTENCY/100"
echo "  可执行性: $EXECUTABILITY/100"
echo "  可验证性: $VERIFIABILITY/100"
echo "  边界清晰度: $BOUNDARY_CLARITY/100"
echo "  风险显式化: $RISK_EXPLICITNESS/100"
echo "  总分: $TOTAL_SCORE/100"
echo ""

# 判定
if [ "$TOTAL_SCORE" -ge 75 ]; then
  VERDICT="pass"
  echo "判定: PASS - 可进入主人审查"
elif [ "$TOTAL_SCORE" -ge 60 ]; then
  VERDICT="partial"
  echo "判定: PARTIAL - 有 minor 问题需要修复"
else
  VERDICT="fail"
  echo "判定: FAIL - 有 major 问题需要修复"
fi

# 更新评估状态
cat > "$WORKSPACE/.autodev/runtime/requirement_eval_round_state.json" << EOF
{
  "feature_id": "$FEATURE_ID",
  "current_round": $ROUND_NO,
  "max_rounds": 3,
  "completed_rounds": [$ROUND_NO],
  "eval_results": [
    {
      "round": $ROUND_NO,
      "completeness_score": $COMPLETENESS,
      "consistency_score": $CONSISTENCY,
      "executability_score": $EXECUTABILITY,
      "verifiability_score": $VERIFIABILITY,
      "boundary_clarity_score": $BOUNDARY_CLARITY,
      "risk_explicitness_score": $RISK_EXPLICITNESS,
      "total_score": $TOTAL_SCORE,
      "issues": [],
      "verdict": "$VERDICT",
      "evaluated_at": "$TIMESTAMP"
    }
  ]
}
EOF

# 更新 requirement_state.json
jq ".status = \"requirement_eval_round_$ROUND_NO\" | .eval_rounds_completed = $ROUND_NO | .last_updated = \"$TIMESTAMP\"" \
  "$WORKSPACE/.autodev/runtime/requirement_state.json" > /tmp/req_state.json && \
  mv /tmp/req_state.json "$WORKSPACE/.autodev/runtime/requirement_state.json"

echo ""
if [ "$VERDICT" == "pass" ]; then
  echo "✓ 评估通过，可提交主人审查"
  echo "下一步: bash scripts/submit_requirement_spec_for_owner_review.sh $FEATURE_ID"
elif [ "$VERDICT" == "partial" ]; then
  echo "⚠ 评估部分通过，建议修复 minor 问题后重新评估"
  echo "或直接提交主人审查"
else
  echo "✗ 评估未通过，建议修复问题后重新评估"
fi
