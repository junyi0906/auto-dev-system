#!/bin/bash
# run_requirement_final_validation.sh - 最终验证
# 用法: bash scripts/run_requirement_final_validation.sh <feature_id>

set -e

FEATURE_ID="$1"

if [ -z "$FEATURE_ID" ]; then
  echo "用法: bash scripts/run_requirement_final_validation.sh <feature_id>"
  exit 1
fi

WORKSPACE="/Users/mima1234/.openclaw/workspace"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

echo "=============================================="
echo "需求最终验证"
echo "feature_id: $FEATURE_ID"
echo "=============================================="

# 检查需求文档
REQ_SPEC="$WORKSPACE/requirements/requirement_spec.md"
if [ ! -f "$REQ_SPEC" ]; then
  echo "错误: 需求文档不存在"
  exit 1
fi

# 检查评估状态
EVAL_STATE="$WORKSPACE/.autodev/runtime/requirement_eval_round_state.json"
if [ ! -f "$EVAL_STATE" ]; then
  echo "错误: 需求评估状态文件不存在"
  exit 1
fi

echo "正在执行最终验证..."
echo ""

# 验证清单
VALIDATION_ITEMS=()

# 1. 检查必填字段
echo "【1. 完整性检查】"
P1_FIELDS=("business_goal" "real_objective" "success_criteria" "primary_users" "in_scope" "out_of_scope" "core_capabilities" "acceptance_tests")
P1_MISSING=0
for field in "${P1_FIELDS[@]}"; do
  if ! grep -q "$field" "$REQ_SPEC" 2>/dev/null; then
    echo "  ✗ 缺少: $field"
    P1_MISSING=$((P1_MISSING + 1))
  else
    echo "  ✓ $field"
  fi
done
if [ $P1_MISSING -gt 0 ]; then
  VALIDATION_ITEMS+=("完整性: FAIL - $P1_MISSING 个 P1 字段缺失")
else
  VALIDATION_ITEMS+=("完整性: PASS")
fi

# 2. 检查一致性
echo ""
echo "【2. 一致性检查】"
CONSISTENCY_CHECK="PASS"
# 检查目标和约束是否矛盾（简化版）
if grep -q "目标.*但.*约束" "$REQ_SPEC" 2>/dev/null; then
  echo "  ⚠ 可能存在目标-约束矛盾"
  CONSISTENCY_CHECK="WARN"
fi
echo "  ✓ 一致性: $CONSISTENCY_CHECK"
VALIDATION_ITEMS+=("一致性: $CONSISTENCY_CHECK")

# 3. 检查可执行性
echo ""
echo "【3. 可执行性检查】"
EXEC_CHECK="PASS"
if ! grep -q "core_capabilities" "$REQ_SPEC" 2>/dev/null; then
  EXEC_CHECK="FAIL"
fi
echo "  ✓ 可执行性: $EXEC_CHECK"
VALIDATION_ITEMS+=("可执行性: $EXEC_CHECK")

# 4. 检查可验证性
echo ""
echo "【4. 可验证性检查】"
VERIF_CHECK="PASS"
if ! grep -q "acceptance_tests" "$REQ_SPEC" 2>/dev/null; then
  echo "  ⚠ 验收标准不明确"
  VERIF_CHECK="WARN"
fi
echo "  ✓ 可验证性: $VERIF_CHECK"
VALIDATION_ITEMS+=("可验证性: $VERIF_CHECK")

# 5. 检查证据
echo ""
echo "【5. 证据完整性检查】"
EVIDENCE="$WORKSPACE/.autodev/runtime/requirement_evidence_index.json"
EVIDENCE_COUNT=0
if [ -f "$EVIDENCE" ]; then
  EVIDENCE_COUNT=$(grep -o '"evidence_id"' "$EVIDENCE" 2>/dev/null | wc -l || echo "0")
fi
echo "  证据条目: $EVIDENCE_COUNT"
if [ $EVIDENCE_COUNT -eq 0 ]; then
  echo "  ⚠ 警告: 无证据记录"
fi
VALIDATION_ITEMS+=("证据条目: $EVIDENCE_COUNT")

# 6. 检查主人审查
echo ""
echo "【6. 主人审查状态检查】"
OWNER_REVIEW="$WORKSPACE/.autodev/runtime/owner_requirement_review.json"
SPEC_STATUS="pending"
if [ -f "$OWNER_REVIEW" ]; then
  SPEC_STATUS=$(grep -o '"status"[[:space:]]*:[[:space:]]*"[^"]*"' "$OWNER_REVIEW" 2>/dev/null | head -1 | grep -o '"[^"]*"$' | tr -d '"' || echo "pending")
fi
echo "  需求文档审查状态: $SPEC_STATUS"
VALIDATION_ITEMS+=("主人审查状态: $SPEC_STATUS")

# 总结
echo ""
echo "=============================================="
echo "验证结果汇总"
echo "=============================================="
for item in "${VALIDATION_ITEMS[@]}"; do
  echo "  $item"
done

# 判定
OVERALL="PASS"
if [ $P1_MISSING -gt 0 ]; then
  OVERALL="FAIL"
elif [ "$EXEC_CHECK" == "FAIL" ]; then
  OVERALL="FAIL"
elif [ "$SPEC_STATUS" != "approved" ]; then
  OVERALL="PENDING_REVIEW"
fi

echo ""
echo "总体判定: $OVERALL"

# 更新状态
jq ".status = \"requirement_final_validation\" | .validation_result = \"$OVERALL\" | .last_updated = \"$TIMESTAMP\"" \
  "$WORKSPACE/.autodev/runtime/requirement_state.json" > /tmp/req_state.json && \
  mv /tmp/req_state.json "$WORKSPACE/.autodev/runtime/requirement_state.json"

echo ""
if [ "$OVERALL" == "PASS" ]; then
  echo "✓ 最终验证通过"
  echo "下一步: bash scripts/submit_requirement_spec_for_owner_review.sh $FEATURE_ID"
elif [ "$OVERALL" == "PENDING_REVIEW" ]; then
  echo "⚠ 验证通过，待主人审查"
else
  echo "✗ 验证未通过，请修复问题后重新验证"
fi
