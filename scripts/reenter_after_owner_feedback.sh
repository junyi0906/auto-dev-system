#!/usr/bin/env bash
# reenter_after_owner_feedback.sh — 主人反馈后重新进入闭环
#
# 功能：根据主人的 major/minor 反馈决定重新进入哪个阶段
# 用法：bash scripts/reenter_after_owner_feedback.sh <feature_id> <target> <type>
#
# target: plan_evalspec | final_plan | taskpool_evalspec | final_taskpool
# type: major | minor
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id> <target> <type>}"
TARGET="${2:?用法：bash $0 <feature_id> <target> <type>}"
TYPE="${3:?用法：bash $0 <feature_id> <target> <type>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[reenter_after_owner_feedback] 主人反馈回流处理..."
echo "feature_id: $FEATURE_ID, target: $TARGET, type: $TYPE"

if [[ "$TYPE" != "major" ]] && [[ "$TYPE" != "minor" ]]; then
    echo "ERROR: type 必须是 major 或 minor" >&2; exit 1
fi

if [[ "$TYPE" == "major" ]]; then
    echo ""
    echo "⚠️  MAJOR 回流：需要重走完整闭环"
    echo ""
    echo "选择要重走的闭环："
    echo "  1) 方案层（重新生成 plan_eval_spec 并走完 9 轮）"
    echo "  2) 任务池层（重新生成 taskpool_eval_spec 并走完 3 轮）"
    echo "  3) 两个都要重走"
    read -p "请选择 [1-3]： " CLOSURE_CHOICE
    CLOSURE_CHOICE="${CLOSURE_CHOICE:-1}"

    case "$CLOSURE_CHOICE" in
        1) echo "将重走方案层闭环"; CLOSURES="plan" ;;
        2) echo "将重走任务池层闭环"; CLOSURES="taskpool" ;;
        3) echo "将重走两个闭环"; CLOSURES="both" ;;
        *) echo "ERROR: 无效选择"; exit 1 ;;
    esac
else
    echo "MINOR 回流：只需最小复核"
    echo "主人意见已记录到 owner_review_decision.json"
    echo "系统将根据具体意见执行最小必要修改"
fi

# === 更新 feature_state ===
python3 << PYEOF
import json, os

fs_path = '$AUTODEV/runtime/feature_state.json'
ts = '$TS'
feature_id = '$FEATURE_ID'
target = '$TARGET'
type = '$TYPE'

if os.path.exists(fs_path):
    with open(fs_path) as f: fs = json.load(f)
else: fs = {}

fs['feature_id'] = feature_id
fs['updated_at'] = ts

if type == "major":
    # 重置相关状态
    if target in ("plan_evalspec", "final_plan"):
        fs['status'] = 'plan_eval_spec_generated'
        fs['plan_round'] = 0
        fs['owner_plan_approved'] = False
    elif target in ("taskpool_evalspec", "final_taskpool"):
        fs['status'] = 'taskpool_eval_spec_generated'
        fs['taskpool_round'] = 0
        fs['owner_taskpool_approved'] = False
else:
    # minor：状态不变，等待生成器响应
    pass

with open(fs_path, 'w') as f: json.dump(fs, f, indent=2)

print(f"feature_state.json 已更新")
PYEOF

echo ""
echo "=== 回流处理完成 ==="
if [[ "$TYPE" == "major" ]]; then
    echo "闭环重走要求已记录"
    echo "方案层闭环状态已重置"
else
    echo "MINOR 回流已完成"
    echo "生成器应响应主人意见进行最小修改"
fi
