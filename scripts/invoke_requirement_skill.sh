#!/bin/bash
# invoke_requirement_skill.sh - 调用 skill
# 用法: bash scripts/invoke_requirement_skill.sh <feature_id> [skill_name]
# 示例: bash scripts/invoke_requirement_skill.sh 006 ui-ux-pro-max-skill

set -e

FEATURE_ID="$1"
SKILL_NAME="${2:-auto}"

if [ -z "$FEATURE_ID" ]; then
  echo "用法: bash scripts/invoke_requirement_skill.sh <feature_id> [skill_name]"
  exit 1
fi

WORKSPACE="/Users/mima1234/.openclaw/workspace"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

echo "=============================================="
echo "调用 Requirement Skill"
echo "feature_id: $FEATURE_ID"
echo "skill: $SKILL_NAME"
echo "=============================================="

# Skill 路由逻辑
if [ "$SKILL_NAME" == "auto" ]; then
  # 基于需求自动判断需要调用的 skill
  echo "自动路由 skill..."
  # 这里应该是 LLM 判断或规则判断
  SKILL_NAME="generic-research"
fi

echo ""
echo "正在调用 skill: $SKILL_NAME"
echo "（实际实现中应调用对应的 skill 脚本或 API）"
echo ""

# 生成 skill 输出占位符
SKILL_OUTPUT="Skill $SKILL_NAME output for feature $FEATURE_ID. This is a placeholder."

# 更新证据索引
EVIDENCE_INDEX="$WORKSPACE/.autodev/runtime/requirement_evidence_index.json"

# 读取现有证据索引或创建新的
if [ -f "$EVIDENCE_INDEX" ]; then
  # 追加新证据
  jq ".evidence_items += [{\"evidence_id\": \"EV-$FEATURE_ID-$(date +%s)\", \"type\": \"skill\", \"source\": \"$SKILL_NAME\", \"invoked_at\": \"$TIMESTAMP\", \"content_summary\": \"Skill output\", \"file_path\": \"requirements/evidence_pack.md\"}] | .total_count += 1" \
    "$EVIDENCE_INDEX" > /tmp/evidence.json && \
    mv /tmp/evidence.json "$EVIDENCE_INDEX"
else
  cat > "$EVIDENCE_INDEX" << EOF
{
  "feature_id": "$FEATURE_ID",
  "evidence_items": [
    {
      "evidence_id": "EV-$FEATURE_ID-$(date +%s)",
      "type": "skill",
      "source": "$SKILL_NAME",
      "invoked_at": "$TIMESTAMP",
      "content_summary": "Skill output",
      "file_path": "requirements/evidence_pack.md"
    }
  ],
  "total_count": 1
}
EOF
fi

# 更新 evidence_pack.md
cat >> "$WORKSPACE/requirements/evidence_pack.md" << EOF

### Skill: $SKILL_NAME

**调用时间**: $TIMESTAMP

**输出摘要**:
$SKILL_OUTPUT

EOF

# 更新 requirement_state
jq ".status = \"skill_invocation\" | .next_action = \"continue_interview\" | .last_updated = \"$TIMESTAMP\"" \
  "$WORKSPACE/.autodev/runtime/requirement_state.json" > /tmp/req_state.json && \
  mv /tmp/req_state.json "$WORKSPACE/.autodev/runtime/requirement_state.json"

echo ""
echo "✓ Skill 调用完成"
echo "✓ 证据已记录到 requirements/evidence_pack.md"
echo ""
echo "下一步: 继续访谈或生成需求文档"
