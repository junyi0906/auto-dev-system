#!/usr/bin/env bash
# generate_plan_eval_spec.sh — 生成方案评估标准
#
# 功能：为指定 feature 生成方案评估标准（plan_eval_spec.md）
# 用法：bash scripts/generate_plan_eval_spec.sh <feature_id>
#
# 门禁：G4（方案候选存在后才能生成评估标准）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[generate_plan_eval_spec] 为 $FEATURE_ID 生成方案评估标准..."

# === 门禁检查（G4）===
if [[ ! -f "$FEATURE_DIR/plan_candidate.md" ]]; then
    echo "[generate_plan_eval_spec] ERROR: plan_candidate.md 不存在（门禁 G4 未通过）" >&2
    echo "[generate_plan_eval_spec] 请先运行：bash scripts/generate_plan_candidate.sh $FEATURE_ID" >&2
    exit 1
fi

# === 生成评估标准 ===
TPL="$AUTODEV/templates/plan-eval-spec-template.md"
TARGET="$FEATURE_DIR/plan_eval_spec.md"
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

print(f"已生成: {target}")
PYEOF

# === 更新 runtime/plan_eval_config.json ===
python3 << PYEOF
import json, os

cfg_path = '$AUTODEV/runtime/plan_eval_config.json'
ts = '$TS'

cfg = {
    "feature_id": "$FEATURE_ID",
    "current_round": 0,
    "status": "eval_spec_generated",
    "eval_spec_path": "$FEATURE_DIR/plan_eval_spec.md",
    "eval_spec_frozen": False,
    "plan_candidate_path": "$FEATURE_DIR/plan_candidate.md",
    "final_plan_path": None,
    "round_history": [],
    "issue_ledger_path": "$AUTODEV/runtime/plan_issue_ledger.json",
    "change_log_path": "$FEATURE_DIR/plan_change_log.md",
    "owner_review_status": "pending",
    "owner_review_notes": None,
    "last_updated": ts
}

with open(cfg_path, 'w') as f:
    json.dump(cfg, f, indent=2)

print(f"plan_eval_config.json 已更新")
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
fs['status'] = 'plan_eval_spec_generated'
fs['updated_at'] = ts

with open(fs_path, 'w') as f:
    json.dump(fs, f, indent=2)

print(f"feature_state.json 已更新: status=plan_eval_spec_generated")
PYEOF

echo "[generate_plan_eval_spec] ✅ 方案评估标准已生成：$TARGET"
echo "[generate_plan_eval_spec] 💡 下一步：bash scripts/submit_plan_eval_spec_for_owner_review.sh $FEATURE_ID"
