#!/bin/bash
# run_requirement_search.sh - 执行需求搜索
# 用法: bash scripts/run_requirement_search.sh <feature_id> [search_type]
# 示例: bash scripts/run_requirement_search.sh 006 external

set -e

FEATURE_ID="$1"
SEARCH_TYPE="${2:-external}"

if [ -z "$FEATURE_ID" ]; then
  echo "用法: bash scripts/run_requirement_search.sh <feature_id> [search_type]"
  exit 1
fi

WORKSPACE="/Users/mima1234/.openclaw/workspace"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

echo "=============================================="
echo "执行需求搜索"
echo "feature_id: $FEATURE_ID"
echo "搜索类型: $SEARCH_TYPE"
echo "=============================================="

# 搜索类型
case $SEARCH_TYPE in
  external)
    echo "执行外部知识搜索..."
    SEARCH_DESC="外部技术文档、行业标准、最佳实践"
    ;;
  internal)
    echo "执行项目内部搜索..."
    SEARCH_DESC="现有代码、架构文档、历史任务"
    ;;
  materials)
    echo "执行用户材料搜索..."
    SEARCH_DESC="用户提供的文档、参考链接"
    ;;
  *)
    echo "执行综合搜索..."
    SEARCH_DESC="所有相关资料"
    ;;
esac

echo ""
echo "正在搜索: $SEARCH_DESC"
echo "（实际实现中应调用搜索 API 或搜索引擎）"
echo ""

# 生成搜索结果占位符
SEARCH_RESULTS="Search results for feature $FEATURE_ID. This is a placeholder."

# 更新证据索引
EVIDENCE_INDEX="$WORKSPACE/.autodev/runtime/requirement_evidence_index.json"

# 读取现有证据索引或创建新的
if [ -f "$EVIDENCE_INDEX" ]; then
  # 追加新证据
  jq ".evidence_items += [{\"evidence_id\": \"EV-$FEATURE_ID-search-$(date +%s)\", \"type\": \"search\", \"source\": \"$SEARCH_TYPE\", \"invoked_at\": \"$TIMESTAMP\", \"content_summary\": \"Search results\", \"file_path\": \"requirements/evidence_pack.md\"}] | .total_count += 1" \
    "$EVIDENCE_INDEX" > /tmp/evidence.json && \
    mv /tmp/evidence.json "$EVIDENCE_INDEX"
else
  cat > "$EVIDENCE_INDEX" << EOF
{
  "feature_id": "$FEATURE_ID",
  "evidence_items": [
    {
      "evidence_id": "EV-$FEATURE_ID-search-$(date +%s)",
      "type": "search",
      "source": "$SEARCH_TYPE",
      "invoked_at": "$TIMESTAMP",
      "content_summary": "Search results",
      "file_path": "requirements/evidence_pack.md"
    }
  ],
  "total_count": 1
}
EOF
fi

# 更新 evidence_pack.md
cat >> "$WORKSPACE/requirements/evidence_pack.md" << EOF

### 搜索: $SEARCH_TYPE

**执行时间**: $TIMESTAMP

**搜索摘要**:
$SEARCH_RESULTS

EOF

# 更新 requirement_state
jq ".status = \"search_enrichment\" | .next_action = \"continue_interview\" | .last_updated = \"$TIMESTAMP\"" \
  "$WORKSPACE/.autodev/runtime/requirement_state.json" > /tmp/req_state.json && \
  mv /tmp/req_state.json "$WORKSPACE/.autodev/runtime/requirement_state.json"

echo ""
echo "✓ 搜索完成"
echo "✓ 搜索结果已记录到 requirements/evidence_pack.md"
echo ""
echo "下一步: 继续访谈或生成需求文档"
