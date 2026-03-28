#!/bin/bash
# generate_requirement_spec.sh - 生成需求文档
# 用法: bash scripts/generate_requirement_spec.sh <feature_id>

set -e

FEATURE_ID="$1"

if [ -z "$FEATURE_ID" ]; then
  echo "用法: bash scripts/generate_requirement_spec.sh <feature_id>"
  exit 1
fi

WORKSPACE="/Users/mima1234/.openclaw/workspace"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

echo "=============================================="
echo "生成需求规格文档"
echo "feature_id: $FEATURE_ID"
echo "=============================================="

# 检查门禁 G-R3, G-R4, G-R5
# 确认关键缺口已关闭
# 确认 skill/search 已执行（如需要）

# 读取访谈状态
INTERVIEW_STATE="$WORKSPACE/.autodev/runtime/requirement_interview_state.json"
if [ ! -f "$INTERVIEW_STATE" ]; then
  echo "错误: 访谈状态文件不存在"
  exit 1
fi

# 读取原始需求
RAW_REQUEST="$WORKSPACE/requirements/raw_request.md"
if [ ! -f "$RAW_REQUEST" ]; then
  echo "错误: 原始需求文件不存在"
  exit 1
fi

# 读取访谈记录
INTERVIEW_LOG="$WORKSPACE/requirements/interview_log.md"

# 生成需求规格文档
cat > "$WORKSPACE/requirements/requirement_spec.md" << EOF
# 需求规格文档（Requirement Spec）

> feature_id: $FEATURE_ID
> 版本: 1.0.0
> 状态: draft（可编辑）
> 生成时间: $TIMESTAMP

---

## 元信息

| 字段 | 值 |
|------|---|
| feature_id | $FEATURE_ID |
| version | 1.0.0 |
| status | draft |
| generated_at | $TIMESTAMP |

---

## 1. 需求背景

（基于原始需求描述背景）

$（cat "$RAW_REQUEST" 2>/dev/null | tail -n +10 | head -20 || echo "待补充")

---

## 2. 业务目标（Business Goal）

（待访谈结果填充）

---

## 3. 真实目标（Real Objective）

（待访谈结果填充）

---

## 4. 成功标准（Success Criteria）

1. （待补充）

---

## 5. 主要用户 / 次要用户

### 主要用户（Primary Users）

-

### 次要用户（Secondary Users）

-

---

## 6. 范围内事项（In Scope）

-

---

## 7. 范围外事项（Out of Scope）

-

---

## 8. 核心能力要求（Core Capabilities）

-

---

## 9. 关键业务流程（Workflows）

-

---

## 10. 输入 / 输出定义

### 输入

-

### 输出

-

---

## 11. 约束条件（Constraints）

-

---

## 12. 集成需求（Integrations）

-

---

## 13. 数据要求（Data Requirements）

-

---

## 14. 部署要求（Deployment Constraints）

-

---

## 15. 合规 / 安全 / 性能 / 运维要求

### 合规要求（Compliance Requirements）

-

### 安全要求（Security Requirements）

-

### 性能要求（Performance Requirements）

-

### 运维要求（Operational Requirements）

-

---

## 16. 主人控制点（Owner Control Points）

-

---

## 17. 验收标准 / 验收测试口径（Acceptance Tests）

-

---

## 18. 明确假设（Assumptions）

（待补充）

---

## 19. 已关闭问题摘要

| 问题 | 关闭方式 | 关闭时间 |
|------|---------|---------|
|  |  |  |

---

## 20. 尚未关闭但已被接受的问题

| 问题 | 状态 | 说明 |
|------|------|------|
|  |  |  |

---

## 21. Skill 调用摘要

| Skill 名称 | 调用目的 | 调用时间 | 结果摘要 |
|-----------|---------|---------|---------|
|  |  |  |  |

---

## 22. 自动搜索与外部证据摘要

| 搜索类型 | 搜索目的 | 执行时间 | 结果摘要 |
|---------|---------|---------|---------|
|  |  |  |  |

---

## 23. 可复用资产摘要

-

---

## 24. 风险摘要

-

---

## 变更历史

| 版本 | 日期 | 变更内容 | 变更原因 |
|------|------|---------|---------|
| 1.0.0 | $TIMESTAMP | 初始版本 | 系统生成 |
EOF

# 更新 requirement_state.json
jq ".status = \"requirement_draft_generated\" | .last_updated = \"$TIMESTAMP\"" \
  "$WORKSPACE/.autodev/runtime/requirement_state.json" > /tmp/req_state.json && \
  mv /tmp/req_state.json "$WORKSPACE/.autodev/runtime/requirement_state.json"

# 更新 freeze_state.json
cat > "$WORKSPACE/.autodev/runtime/requirement_freeze_state.json" << EOF
{
  "feature_id": "$FEATURE_ID",
  "freeze_status": "draft",
  "frozen_at": "",
  "frozen_by": "",
  "requirement_version": "1.0.0",
  "hash": "",
  "unfrozen_reason": "",
  "unfrozen_at": ""
}
EOF

echo ""
echo "✓ 需求规格文档已生成: requirements/requirement_spec.md"
echo "✓ 状态已更新: requirement_draft_generated"
echo ""
echo "下一步: 运行 'bash scripts/submit_requirement_spec_for_owner_review.sh $FEATURE_ID' 提交主人审查"
