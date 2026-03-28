#!/usr/bin/env bash
# generate_taskpool_eval_spec.sh — 生成任务池评估标准
#
# 功能：为指定 feature 生成任务池评估标准
# 用法：bash scripts/generate_taskpool_eval_spec.sh <feature_id>
#
# 门禁：G11（任务池候选存在）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[generate_taskpool_eval_spec] 为 $FEATURE_ID 生成任务池评估标准..."

# === 门禁检查（G11）===
if [[ ! -f "$FEATURE_DIR/taskpool_candidate.md" ]]; then
    echo "[generate_taskpool_eval_spec] ERROR: taskpool_candidate.md 不存在（门禁 G11 未通过）" >&2
    exit 1
fi

TPL="$AUTODEV/templates/taskpool-eval-spec-template.md"
TARGET="$FEATURE_DIR/taskpool_eval_spec.md"
cp "$TPL" "$TARGET"

python3 << PYEOF
import json

target = '$TARGET'
feature_id = '$FEATURE_ID'
ts = '$TS'

with open(target) as f:
    content = f.read()

content = content.replace('| feature_id | |', f'| feature_id | {feature_id} |')
content = content.replace('| version | |', f'| version | 1.0.0 |')
content = content.replace('| generated_at | |', f'| generated_at | {ts} |')

with open(target, 'w') as f:
    f.write(content)

print(f"taskpool_eval_spec.md 已生成")
PYEOF

# === 更新 runtime ===
python3 << PYEOF
import json, os

cfg_path = '$AUTODEV/runtime/taskpool_eval_config.json'
fs_path = '$AUTODEV/runtime/feature_state.json'
ts = '$TS'

cfg = {
    "feature_id": "$FEATURE_ID",
    "current_round": 0,
    "status": "eval_spec_generated",
    "eval_spec_path": "$FEATURE_DIR/taskpool_eval_spec.md",
    "eval_spec_frozen": False,
    "taskpool_candidate_path": "$FEATURE_DIR/taskpool_candidate.md",
    "final_taskpool_path": None,
    "round_history": [],
    "issue_ledger_path": "$AUTODEV/runtime/taskpool_issue_ledger.json",
    "change_log_path": "$FEATURE_DIR/taskpool_change_log.md",
    "owner_review_status": "pending",
    "owner_review_notes": None,
    "last_updated": ts
}

with open(cfg_path, 'w') as f:
    json.dump(cfg, f, indent=2)

if os.path.exists(fs_path):
    with open(fs_path) as f:
        fs = json.load(f)
else:
    fs = {}

fs['feature_id'] = '$FEATURE_ID'
fs['status'] = 'taskpool_eval_spec_generated'
fs['updated_at'] = ts

with open(fs_path, 'w') as f:
    json.dump(fs, f, indent=2)
PYEOF

echo "[generate_taskpool_eval_spec] ✅ 任务池评估标准已生成：$TARGET"
echo "[generate_taskpool_eval_spec] 💡 下一步：bash scripts/submit_taskpool_eval_spec_for_owner_review.sh $FEATURE_ID"
