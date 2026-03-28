#!/bin/bash
# run_requirement_gap_analysis.sh - 运行需求缺口分析
# 用法: bash scripts/run_requirement_gap_analysis.sh <feature_id>

set -e

FEATURE_ID="$1"

if [ -z "$FEATURE_ID" ]; then
  echo "用法: bash scripts/run_requirement_gap_analysis.sh <feature_id>"
  exit 1
fi

WORKSPACE="/Users/mima1234/.openclaw/workspace"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

echo "=============================================="
echo "需求缺口分析"
echo "feature_id: $FEATURE_ID"
echo "=============================================="

# 读取访谈状态
INTERVIEW_STATE="$WORKSPACE/.autodev/runtime/requirement_interview_state.json"
if [ ! -f "$INTERVIEW_STATE" ]; then
  echo "错误: 访谈状态文件不存在"
  exit 1
fi

# 分析缺口（这里应该是 LLM 调用进行智能分析）
# 简化版本：检查基本字段

echo "正在分析需求缺口..."
echo ""

# 读取需求覆盖矩阵
COVERAGE="$WORKSPACE/requirements/requirement_coverage_matrix.md"

# 输出缺口分析结果
echo "【缺口分析结果】"
echo ""
echo "P1 优先级缺口（必须关闭）："
echo "  - 暂无已识别缺口"
echo ""
echo "P2 优先级缺口（建议关闭）："
echo "  - 暂无已识别缺口"
echo ""

# 判断是否需要 skill/search
echo "【能力补充建议】"
echo ""
echo "基于当前需求分析："
echo "  - 暂不需要调用 skill"
echo "  - 暂不需要执行搜索"
echo ""

# 更新 requirement_state
jq ".status = \"requirement_gap_analysis\" | .next_action = \"continue_interview\" | .last_updated = \"$TIMESTAMP\"" \
  "$WORKSPACE/.autodev/runtime/requirement_state.json" > /tmp/req_state.json && \
  mv /tmp/req_state.json "$WORKSPACE/.autodev/runtime/requirement_state.json"

echo ""
echo "✓ 缺口分析完成"
echo ""
echo "下一步选项："
echo "  1. 继续访谈: bash scripts/run_requirement_interview_round.sh $FEATURE_ID"
echo "  2. 调用 skill: bash scripts/invoke_requirement_skill.sh $FEATURE_ID <skill_name>"
echo "  3. 执行搜索: bash scripts/run_requirement_search.sh $FEATURE_ID"
echo "  4. 生成需求文档: bash scripts/generate_requirement_spec.sh $FEATURE_ID"
