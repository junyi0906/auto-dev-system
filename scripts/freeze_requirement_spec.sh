#!/bin/bash
# freeze_requirement_spec.sh - 冻结需求文档
# 用法: bash scripts/freeze_requirement_spec.sh <feature_id>

set -e

FEATURE_ID="$1"

if [ -z "$FEATURE_ID" ]; then
  echo "用法: bash scripts/freeze_requirement_spec.sh <feature_id>"
  exit 1
fi

WORKSPACE="/Users/mima1234/.openclaw/workspace"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

echo "=============================================="
echo "冻结需求文档"
echo "feature_id: $FEATURE_ID"
echo "=============================================="

# 检查门禁 G-R8
OWNER_REVIEW="$WORKSPACE/.autodev/runtime/owner_requirement_review.json"
if [ -f "$OWNER_REVIEW" ]; then
  SPEC_STATUS=$(grep -o '"status"[[:space:]]*:[[:space:]]*"[^"]*"' "$OWNER_REVIEW" | head -1 | grep -o '"[^"]*"$' | tr -d '"')
  if [ "$SPEC_STATUS" != "approved" ]; then
    echo "错误: G-R8 门禁失败 - 主人尚未批准 requirement_spec"
    echo "当前状态: $SPEC_STATUS"
    exit 1
  fi
else
  echo "错误: 主人审查记录不存在"
  exit 1
fi

# 读取需求文档
REQ_SPEC="$WORKSPACE/requirements/requirement_spec.md"
if [ ! -f "$REQ_SPEC" ]; then
  echo "错误: 需求文档不存在"
  exit 1
fi

# 生成文档 hash
DOC_HASH=$(shasum -a 256 "$REQ_SPEC" | awk '{print $1}')

# 生成版本号
VERSION="1.0.0-frozen-$TIMESTAMP"

# 复制为冻结版本
cp "$REQ_SPEC" "$WORKSPACE/requirements/frozen_requirement_spec.md"

# 在冻结文档开头添加冻结标记
cat > /tmp/frozen_header.md << EOF
# 冻结需求文档（Frozen Requirement Spec）

> ⚠️ 此文档已冻结，任何修改必须经过正式变更流程
> feature_id: $FEATURE_ID
> 版本: $VERSION
> 冻结时间: $TIMESTAMP

---
EOF

# 在文件开头插入冻结标记
cat /tmp/frozen_header.md "$WORKSPACE/requirements/frozen_requirement_spec.md" > /tmp/frozen.md
mv /tmp/frozen.md "$WORKSPACE/requirements/frozen_requirement_spec.md"

# 更新 freeze_state.json
cat > "$WORKSPACE/.autodev/runtime/requirement_freeze_state.json" << EOF
{
  "feature_id": "$FEATURE_ID",
  "freeze_status": "frozen",
  "frozen_at": "$TIMESTAMP",
  "frozen_by": "owner",
  "requirement_version": "$VERSION",
  "hash": "$DOC_HASH",
  "unfrozen_reason": "",
  "unfrozen_at": ""
}
EOF

# 更新 requirement_state.json
jq ".status = \"requirement_spec_frozen\" | .last_updated = \"$TIMESTAMP\"" \
  "$WORKSPACE/.autodev/runtime/requirement_state.json" > /tmp/req_state.json && \
  mv /tmp/req_state.json "$WORKSPACE/.autodev/runtime/requirement_state.json"

echo ""
echo "✓ 需求文档已冻结"
echo "✓ 冻结版本: requirements/frozen_requirement_spec.md"
echo "✓ Hash: $DOC_HASH"
echo "✓ 版本: $VERSION"
echo ""
echo "下一步: 运行 'bash scripts/submit_frozen_requirement_for_owner_review.sh $FEATURE_ID' 提交主人最终批准"
