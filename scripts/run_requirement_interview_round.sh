#!/bin/bash
# run_requirement_interview_round.sh - 执行单问题访谈轮次
# 用法: bash scripts/run_requirement_interview_round.sh <feature_id> [round_no]
# 示例: bash scripts/run_requirement_interview_round.sh 006 1

set -e

FEATURE_ID="$1"
ROUND_NO="${2:-1}"

WORKSPACE="/Users/mima1234/.openclaw/workspace"

# 检查门禁
if [ ! -f "$WORKSPACE/.autodev/runtime/raw_request.json" ]; then
  echo "错误: G-R1 门禁失败 - raw_request 未登记"
  exit 1
fi

# 检查是否违反单问题模式（通过检查上次访谈是否已记录回答）
LAST_STATE="$WORKSPACE/.autodev/runtime/requirement_interview_state.json"
if [ -f "$LAST_STATE" ]; then
  LAST_ANSWERED=$(grep -o '"answered"[[:space:]]*:[[:space:]]*[^,}]*' "$LAST_STATE" | head -1 | grep -o 'true\|false' || echo "true")
  LAST_RECORDED=$(grep -o '"answer_recorded"[[:space:]]*:[[:space:]]*[^,}]*' "$LAST_STATE" | head -1 | grep -o 'true\|false' || echo "true")
  
  if [ "$LAST_ANSWERED" == "false" ] || [ "$LAST_RECORDED" == "false" ]; then
    echo "警告: 检测到可能的访谈协议违规 - 上轮回答未记录"
    echo "请确保上一轮问题已得到有效回答并已记录"
  fi
fi

# 读取 Requirement Information Model 填充状态
echo "=============================================="
echo "需求访谈 Round $ROUND_NO"
echo "feature_id: $FEATURE_ID"
echo "=============================================="
echo ""

# 基于原始需求和访谈状态决定下一个唯一问题
# 这里应该调用 LLM 来决定下一个问题，但为了简化，我们使用规则
RAW_REQUEST=$(cat "$WORKSPACE/requirements/raw_request.md" 2>/dev/null | head -20)

echo "【系统提问】"
echo ""

# 生成唯一问题（这里应该基于 LLM，实际实现中应该调用 LLM）
# 规则：每次只问一个最高优先级问题
if [ "$ROUND_NO" == "1" ]; then
  echo "请问您的核心业务目标是什么？即这个系统最需要解决的根本问题是什么？"
  QUESTION="business_goal"
elif [ "$ROUND_NO" == "2" ]; then
  echo "您的真实目标与表层诉求有什么区别？有哪些是您真正想要达到的，而不是表面看起来想要的？"
  QUESTION="real_objective"
elif [ "$ROUND_NO" == "3" ]; then
  echo "成功的标准是什么？您如何判断这个项目已经成功完成了？"
  QUESTION="success_criteria"
elif [ "$ROUND_NO" == "4" ]; then
  echo "谁是这个系统的主要用户？他们有什么特点？"
  QUESTION="primary_users"
elif [ "$ROUND_NO" == "5" ]; then
  echo "这个系统的范围边界是什么？哪些是一定要做的，哪些是明确不做的？"
  QUESTION="scope_boundary"
else
  echo "在进入方案层之前，您还有什么重要的补充或特殊要求吗？"
  QUESTION="additional"
fi

# 更新访谈状态
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
cat > "$WORKSPACE/.autodev/runtime/requirement_interview_state.json" << EOF
{
  "feature_id": "$FEATURE_ID",
  "current_round": $ROUND_NO,
  "total_rounds_completed": 0,
  "current_question": "$QUESTION",
  "question_priority": "P1",
  "awaiting_answer": true,
  "answered": false,
  "answer_recorded": false,
  "last_question_id": "Q-$FEATURE_ID-$ROUND_NO",
  "gaps": [],
  "next_action": "await_answer",
  "last_updated": "$TIMESTAMP"
}
EOF

echo ""
echo "【等待回答】请在飞书回复您的问题答案"
echo "【重要】每次只回答当前一个问题，不要一次回答多个问题"
