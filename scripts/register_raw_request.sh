#!/bin/bash
# register_raw_request.sh - 登记原始需求
# 用法: bash scripts/register_raw_request.sh <feature_id> <raw_request_text>
# 示例: bash scripts/register_raw_request.sh 006 "用户想要一个博客系统"

set -e

FEATURE_ID="$1"
RAW_REQUEST_TEXT="$2"

if [ -z "$FEATURE_ID" ] || [ -z "$RAW_REQUEST_TEXT" ]; then
  echo "用法: bash scripts/register_raw_request.sh <feature_id> <raw_request_text>"
  exit 1
fi

# 检查门禁 G-R1
WORKSPACE="/Users/mima1234/.openclaw/workspace"
source "$WORKSPACE/scripts/check_gate.sh" 2>/dev/null || true

# 检查是否已存在
if [ -f "$WORKSPACE/.autodev/runtime/raw_request.json" ]; then
  EXISTING_FEATURE=$(grep -o "\"feature_id\"[[:space:]]*:[[:space:]]*\"[^\"]*\"" "$WORKSPACE/.autodev/runtime/raw_request.json" | head -1 | grep -o "\"$FEATURE_ID\"")
  if [ "$EXISTING_FEATURE" == "\"$FEATURE_ID\"" ]; then
    echo "错误: feature $FEATURE_ID 的 raw_request 已存在"
    exit 1
  fi
fi

# 创建 requirements 目录
mkdir -p "$WORKSPACE/requirements"

# 写入 raw_request.json
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
cat > "$WORKSPACE/.autodev/runtime/raw_request.json" << EOF
{
  "feature_id": "$FEATURE_ID",
  "raw_request_text": "$RAW_REQUEST_TEXT",
  "submitted_at": "$TIMESTAMP",
  "submitted_by": "owner",
  "source": "conversation",
  "status": "registered"
}
EOF

# 写入 raw_request.md
cat > "$WORKSPACE/requirements/raw_request.md" << EOF
# 原始需求登记（Raw Request）

> feature_id: $FEATURE_ID
> 登记时间: $TIMESTAMP
> 提交人: owner

---

## 原始需求文本

$RAW_REQUEST_TEXT

---

## 来源信息

| 字段 | 值 |
|------|---|
| 来源类型 | 对话 |
| 原始格式 | 文本 |
| 附加材料 | 无 |

---

## 登记确认

已确认原始需求已登记为 feature $FEATURE_ID，进入需求层。
EOF

# 初始化 requirement_state.json
cat > "$WORKSPACE/.autodev/runtime/requirement_state.json" << EOF
{
  "feature_id": "$FEATURE_ID",
  "status": "raw_request_registered",
  "current_layer": "requirement",
  "current_round": 0,
  "interview_rounds_completed": 0,
  "eval_rounds_completed": 0,
  "last_updated": "$TIMESTAMP",
  "pending_owner_review": null,
  "next_action": "start_interview",
  "notes": ""
}
EOF

echo "✓ 原始需求已登记: feature_id=$FEATURE_ID"
echo "✓ 已生成 requirements/raw_request.md"
echo "✓ 已更新 runtime/raw_request.json"
echo "✓ 已更新 runtime/requirement_state.json"
echo ""
echo "下一步: 运行 'bash scripts/run_requirement_interview_round.sh $FEATURE_ID 1' 开始访谈"
