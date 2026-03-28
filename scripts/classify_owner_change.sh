#!/usr/bin/env bash
# classify_owner_change.sh — 判定主人修改类型（major/minor）
#
# 功能：分析主人的修改意见，判断是 major 还是 minor
# 用法：bash scripts/classify_owner_change.sh <feature_id> <target>
#
# 注意：这是系统辅助判断，最终由主人自行决定
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id> <target>}"
TARGET="${2:?用法：bash $0 <feature_id> <target>}"
DECISION_FILE="$AUTODEV/runtime/owner_review_decision.json"

echo "[classify_owner_change] 分析主人修改类型..."

if [[ ! -f "$DECISION_FILE" ]]; then
    echo "ERROR: 决策文件不存在" >&2; exit 1
fi

NOTES=$(python3 -c "import json; d=json.load(open('$DECISION_FILE')); print(d.get('notes',''))" 2>/dev/null || echo "")

if [[ -z "$NOTES" ]]; then
    echo "WARNING: 主人未提供具体意见，无法自动分类"
    echo "建议：请主人明确说明是 major 还是 minor"
    exit 0
fi

# === 简单启发式判断（实际应由 AI 判断）===
# major 关键词
MAJOR_KEYWORDS="重新设计|重写|推翻|架构|根本性|完整|全面|大幅"
# minor 关键词
MINOR_KEYWORDS="措辞|格式|顺序|小改动|微调|补充|澄清|文字|描述"

MAJOR_MATCH=$(echo "$NOTES" | grep -E "$MAJOR_KEYWORDS" | wc -l | tr -d ' ')
MINOR_MATCH=$(echo "$NOTES" | grep -E "$MINOR_KEYWORDS" | wc -l | tr -d ' ')

echo ""
echo "=== 主人意见 ==="
echo "$NOTES"
echo ""
echo "=== 自动分析 ==="
echo "major 关键词命中: $MAJOR_MATCH"
echo "minor 关键词命中: $MINOR_MATCH"
echo ""

if [[ "$MAJOR_MATCH" -gt "$MINOR_MATCH" ]]; then
    echo "初步判断：major（建议重走完整闭环）"
elif [[ "$MINOR_MATCH" -gt 0 ]]; then
    echo "初步判断：minor（只需最小复核）"
else
    echo "无法自动判断，建议主人明确选择 major/minor"
fi

echo ""
echo "⚠️  最终判定权归主人。此分析仅供参考。"
