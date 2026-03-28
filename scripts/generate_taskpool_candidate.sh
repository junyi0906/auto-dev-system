#!/usr/bin/env bash
# generate_taskpool_candidate.sh — 生成任务池候选
#
# 功能：为指定 feature 生成任务池候选（从最终方案派生）
# 用法：bash scripts/generate_taskpool_candidate.sh <feature_id>
#
# 门禁：
#   G10（主人已批准最终方案）
#   G25/G26（pending_owner_reviews 中 final_plan 必须为 approved）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[generate_taskpool_candidate] 为 $FEATURE_ID 生成任务池候选..."

# === 门禁检查 G26/G25 ===
PENDING_REVIEWS="$AUTODEV/runtime/pending_owner_reviews.json"
if [[ ! -f "$PENDING_REVIEWS" ]]; then
    echo "[generate_taskpool_candidate] ERROR: pending_owner_reviews.json 不存在（门禁 G25）" >&2
    exit 1
fi

python3 << 'GATE_CHECK'
import json

pending = json.load(open('$PENDING_REVIEWS'))
feature_id = '$FEATURE_ID'

matching = [r for r in pending.get('pending', [])
           if r.get('feature_id') == feature_id
           and r.get('target_type') == 'final_plan']

if not matching:
    print("ERROR: pending_owner_reviews.json 中无 final_plan 记录（门禁 G26）")
    print("请先运行: bash scripts/submit_final_plan_for_owner_review.sh $FEATURE_ID")
    exit(1)

record = matching[0]
if record.get('status') != 'approved':
    print(f"ERROR: final_plan pending 状态为 {record.get('status')}，必须为 approved（门禁 G26）")
    print("请先等待主人审批")
    exit(1)

if record.get('test_mode') == True:
    print("ERROR: test_mode=true 的审批不得用于真实流程（门禁 G27）")
    exit(1)

print(f"✅ final_plan pending 记录验证通过: status=approved")
GATE_CHECK

FINAL_PLAN="$FEATURE_DIR/final_plan.md"
if [[ ! -f "$FINAL_PLAN" ]]; then
    echo "[generate_taskpool_candidate] ERROR: final_plan.md 不存在" >&2
    exit 1
fi

# === 生成任务池候选 ===
TPL="$AUTODEV/templates/taskpool-candidate-template.md"
TARGET="$FEATURE_DIR/taskpool_candidate.md"
mkdir -p "$FEATURE_DIR/taskpool_rounds"
cp "$TPL" "$TARGET"

python3 << PYEOF
import json

target = '$TARGET'
feature_id = '$FEATURE_ID'
ts = '$TS'

with open(target) as f:
    content = f.read()

content = content.replace('| feature_id | |', f'| feature_id | {feature_id} |')
content = content.replace('| plan_version | |', f'| plan_version | 1.0.0-final |')
content = content.replace('| generated_at | |', f'| generated_at | {ts} |')

with open(target, 'w') as f:
    f.write(content)

print(f"taskpool_candidate.md 已生成")
PYEOF

# === 更新 feature_state ===
python3 << PYEOF
import json, os

fs_path = '$AUTODEV/runtime/feature_state.json'
ts = '$TS'

if os.path.exists(fs_path):
    with open(fs_path) as f:
        fs = json.load(f)
else:
    fs = {}
fs['feature_id'] = '$FEATURE_ID'
fs['status'] = 'taskpool_candidate_created'
fs['updated_at'] = ts

with open(fs_path, 'w') as f:
    json.dump(fs, f, indent=2)
PYEOF

echo "[generate_taskpool_candidate] ✅ 任务池候选已生成：$TARGET"
echo "[generate_taskpool_candidate] 💡 下一步：bash scripts/generate_taskpool_eval_spec.sh $FEATURE_ID"
