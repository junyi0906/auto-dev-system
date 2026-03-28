#!/usr/bin/env bash
# check_spec.sh — 检查 spec 是否通过 checklist
#
# 功能：检查 feature spec 是否满足所有清单项
# 用法：bash scripts/check_spec.sh <feature_id>
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

FEATURE_ID="${1:-}"
SPEC_DIR="$AUTODEV/specs/$FEATURE_ID"

if [[ -z "$FEATURE_ID" ]]; then
    echo "[check_spec] ERROR: 必须提供 feature_id" >&2
    exit 1
fi

if [[ ! -d "$SPEC_DIR" ]]; then
    echo "[check_spec] ERROR: feature $FEATURE_ID 不存在" >&2
    exit 1
fi

echo "[check_spec] 检查 feature：$FEATURE_ID"
echo ""

ALL_PASS=true

# 【必填文件检查】
echo "【必填文件检查】"
REQUIRED_FILES=("spec.md" "checklist.md" "plan.md" "tasks.md")
for f in "${REQUIRED_FILES[@]}"; do
    if [[ -f "$SPEC_DIR/$f" ]]; then
        echo "  ✅ $f"
    else
        echo "  ❌ $f（缺失）"
        ALL_PASS=false
    fi
done

# 【spec.md 必填字段检查】
echo ""
echo "【spec.md 字段检查】"
SPEC="$SPEC_DIR/spec.md"
if [[ -f "$SPEC" ]]; then
    # 兼容中文和英文字段名
    for field in "feature_id" "title" "user_problem" "goals" "acceptance_criteria"; do
        if grep -qi "$field" "$SPEC" 2>/dev/null; then
            echo "  ✅ $field"
        else
            # 尝试中文别名
            CHINESE_ALIASES="feature_id:id|title:标题|user_problem:用户问题|goals:目标|acceptance_criteria:验收标准"
            FOUND=false
            while IFS='|' read -r en cn; do
                if [[ "$field" == "$en" ]]; then
                    if grep -qi "$cn" "$SPEC" 2>/dev/null; then
                        echo "  ✅ $field ($cn)"
                        FOUND=true
                    fi
                fi
            done <<< "$CHINESE_ALIASES"
            if [[ "$FOUND" != "true" ]]; then
                echo "  ❌ $field（缺失）"
                ALL_PASS=false
            fi
        fi
    done
fi

# 【evidence 目录检查】
echo ""
echo "【evidence 目录检查】"
EVIDENCE="$SPEC_DIR/evidence"
if [[ -d "$EVIDENCE" ]]; then
    COUNT=$(ls "$EVIDENCE" 2>/dev/null | wc -l | tr -d ' ')
    echo "  ✅ evidence/ 存在（$COUNT 个文件）"
    if [[ "$COUNT" -eq 0 ]]; then
        echo "  ⚠️  evidence/ 为空"
    fi
else
    echo "  ❌ evidence/ 不存在"
    ALL_PASS=false
fi

# 【contracts 目录检查】
echo ""
echo "【contracts 目录检查】"
CONTRACTS="$SPEC_DIR/contracts"
if [[ -d "$CONTRACTS" ]]; then
    COUNT=$(ls "$CONTRACTS" 2>/dev/null | wc -l | tr -d ' ')
    echo "  ✅ contracts/ 存在（$COUNT 个文件）"
else
    echo "  ⚠️  contracts/ 不存在（可选项）"
fi

# 结论
echo ""
if [[ "$ALL_PASS" == "true" ]]; then
    echo "[check_spec] ✅ 所有检查项通过"
    echo "[check_spec] 💡 下一步：bash scripts/derive_tasks.sh $FEATURE_ID"
    exit 0
else
    echo "[check_spec] ❌ 部分检查项失败，请修复后重试"
    exit 1
fi
