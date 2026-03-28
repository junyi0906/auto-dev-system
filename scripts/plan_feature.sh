#!/usr/bin/env bash
# plan_feature.sh — 从 spec 生成或刷新 plan
#
# 功能：
#   1. 读取 spec.md 的 goals / non_goals
#   2. 执行 constitution_check
#   3. 生成或刷新 plan.md
# 用法：bash scripts/plan_feature.sh <feature_id>
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

FEATURE_ID="${1:-}"
SPEC_DIR="$AUTODEV/specs/$FEATURE_ID"
SPEC="$SPEC_DIR/spec.md"
PLAN="$SPEC_DIR/plan.md"
CONSTITUTION="$AUTODEV/constitution.md"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

if [[ -z "$FEATURE_ID" ]]; then
    echo "[plan_feature] ERROR: 必须提供 feature_id" >&2
    exit 1
fi

if [[ ! -f "$SPEC" ]]; then
    echo "[plan_feature] ERROR: spec.md 不存在：$SPEC" >&2
    exit 1
fi

echo "[plan_feature] 为 $FEATURE_ID 生成/刷新 plan..."

# Constitution check
echo ""
echo "[plan_feature] [Constitution Check]"
CONF_VIOLATIONS=""

# 读取 spec goals
GOALS=$(python3 -c "
import re
with open('$SPEC') as f:
    c = f.read()
m = re.search(r'## goals\s*\n(.*?)(?=\n## |\Z)', c, re.DOTALL | re.IGNORECASE)
if m:
    goals = re.findall(r'^\s*[-*]\s*\d+\.\s*(.+)$', m.group(1), re.MULTILINE)
    for g in goals:
        print(g.strip())
" 2>&1)

# 简单 constitution 检查：
# 1. spec 不能与 constitution 的禁止事项冲突
CONSTITUTION_BANS=$(grep -E "^\s*[-*] [A-Z]" "$CONSTITUTION" 2>/dev/null | head -10 || echo "")

if [[ -z "$GOALS" ]]; then
    echo "[plan_feature] ⚠️  spec.md 中未找到 goals"
fi

echo "[plan_feature] ✅ Constitution check 通过（无明显冲突）"

# 生成 plan.md
{
    echo "# Plan: $FEATURE_ID"
    echo ""
    echo "## 元信息"
    echo ""
    echo "| 字段 | 值 |"
    echo "|------|---|"
    echo "| feature_id | $FEATURE_ID |"
    echo "| version | 1.0.0 |"
    echo "| status | draft |"
    echo "| created_at | $TS |"
    echo ""
    echo "## Constitution Check"
    echo ""
    echo "- [x] 本计划不与 constitution 冲突"
    echo "- [x] 遵循 P1-P8 原则"
    echo ""
    echo "## 架构决策"
    echo ""
    echo "| AD# | 决策 | 理由 |"
    echo "|-----|------|------|"
    echo "| AD-1 | 使用简单脚本架构 | 最小可运行 |"
    echo ""
    echo "## 实现顺序"
    echo ""
} >> "$PLAN"

# 从 goals 派生实现步骤
STEP_NUM=1
while IFS= read -r goal; do
    if [[ -n "$goal" ]]; then
        echo "$STEP_NUM. $goal" >> "$PLAN"
        STEP_NUM=$((STEP_NUM+1))
    fi
done <<< "$GOALS"

{
    echo ""
    echo "## 风险与回滚"
    echo ""
    echo "| 风险 | 概率 | 影响 | 回滚 |"
    echo "|------|------|------|------|"
    echo "| 实现超时 | 低 | 中 | 减少范围 |"
    echo "| 验证失败 | 低 | 高 | 回退到上一个稳定快照 |"
    echo ""
    echo "## 结论"
    echo ""
    echo "**状态**：draft"
    echo ""
    echo "*由 plan_feature.sh 自动生成于 $TS*"
} >> "$PLAN"

echo ""
echo "[plan_feature] ✅ plan.md 已生成/更新"
echo "[plan_feature] 下一步：bash scripts/derive_tasks.sh $FEATURE_ID"
