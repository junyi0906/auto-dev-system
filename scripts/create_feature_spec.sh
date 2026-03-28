#!/usr/bin/env bash
# create_feature_spec.sh — 创建新 feature 规格
#
# 功能：基于模板创建新 feature 的规格资产
# 用法：bash scripts/create_feature_spec.sh <feature_id> <title>
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

FEATURE_ID="${1:-}"
TITLE="${2:-}"
SPEC_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%d)

if [[ -z "$FEATURE_ID" ]] || [[ -z "$TITLE" ]]; then
    echo "[create_feature_spec] ERROR: 必须提供 feature_id 和 title" >&2
    echo "用法：bash scripts/create_feature_spec.sh <feature_id> <title>" >&2
    exit 1
fi

if [[ -d "$SPEC_DIR" ]]; then
    echo "[create_feature_spec] ERROR: feature $FEATURE_ID 已存在" >&2
    exit 1
fi

echo "[create_feature_spec] 创建 feature：$FEATURE_ID"
echo "[create_feature_spec] 标题：$TITLE"

# 创建目录
mkdir -p "$SPEC_DIR/contracts"
mkdir -p "$SPEC_DIR/evidence"

# 创建 spec.md
cat > "$SPEC_DIR/spec.md" << EOF
# Spec: $FEATURE_ID

## 元信息

| 字段 | 值 |
|------|---|
| feature_id | $FEATURE_ID |
| title | $TITLE |
| version | 1.0.0 |
| status | draft |
| created_at | $TS |

## user_problem

（描述用户遇到的具体问题）

## goals

- [Goal 1]
- [Goal 2]

## non_goals

- [Non-goal 1]
- [Non-goal 2]

## functional_requirements

- [FR-1]: [描述]

## non_functional_requirements

- [NFR-1]: [描述]

## constraints

- [Constraint 1]

## acceptance_criteria

- [AC-1]: [描述]

## success_metrics

- [Metric-1]: [衡量方式]

## edge_cases

- [Edge case 1]

## open_questions

- [ ] [Open question 1]

## contracts

- [Contract 1]: [描述]
EOF

# 创建 checklist.md
cat > "$SPEC_DIR/checklist.md" << EOF
# Checklist: $FEATURE_ID

## 检查项

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|

## 通过条件

- [ ] 所有检查项通过
- [ ] constitution 无冲突
- [ ] open_questions 已清零

## 结论

**状态**：draft
EOF

# 创建 plan.md
cat > "$SPEC_DIR/plan.md" << EOF
# Plan: $FEATURE_ID

## Constitution Check

- [ ] 本计划不与 constitution 冲突

## 架构决策

- [AD-1]: [描述]

## 实现顺序

1. [步骤 1]
2. [步骤 2]
3. [步骤 3]

## 风险与回滚

| 风险 | 概率 | 影响 | 回滚 |
|------|------|------|------|

## 结论

**状态**：draft
EOF

# 创建 tasks.md
cat > "$SPEC_DIR/tasks.md" << EOF
# Tasks: $FEATURE_ID

## 任务图

（从 plan 派生后填写）

## 任务详情

（从 plan 派生后填写）
EOF

# 创建 quickstart.md
cat > "$SPEC_DIR/quickstart.md" << EOF
# Quickstart: $FEATURE_ID

## 快速开始

1. [步骤 1]
2. [步骤 2]

## 验证

\`\`\`bash
bash scripts/verify.sh <task_id>
\`\`\`
EOF

echo "[create_feature_spec] ✅ feature $FEATURE_ID 规格资产已创建"
echo "[create_feature_spec] 📁 位置：$SPEC_DIR/"
echo "[create_feature_spec] 💡 下一步："
echo "  1. 编辑 $SPEC_DIR/spec.md 完善规格"
echo "  2. bash scripts/check_spec.sh $FEATURE_ID"
echo "  3. bash scripts/plan_feature.sh $FEATURE_ID"
echo "  4. bash scripts/derive_tasks.sh $FEATURE_ID"
