#!/usr/bin/env bash
# freeze_taskpool_eval_spec.sh — 冻结任务池评估标准
#
# 功能：在主人确认任务池评估标准后正式冻结
# 用法：bash scripts/freeze_taskpool_eval_spec.sh <feature_id>
#
# 门禁：G12/G26/G27
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ")

echo "[freeze_taskpool_eval_spec] 冻结任务池评估标准..."

PENDING_REVIEWS="$AUTODEV/runtime/pending_owner_reviews.json"

# G26 检查
python3 << 'GATE'
import json, sys

pending = json.load(open('$PENDING_REVIEWS'))
feature_id = '$FEATURE_ID'

matching = [r for r in pending.get('pending', [])
           if r.get('feature_id') == feature_id
           and r.get('target_type') == 'taskpool_evalspec']

if not matching:
    print("ERROR: pending_owner_reviews.json 中无 taskpool_evalspec 记录（G26）")
    sys.exit(1)

rec = matching[0]
if rec.get('status') != 'approved':
    print(f"ERROR: pending status={rec.get('status')}，必须为 approved（G26）")
    sys.exit(1)
if rec.get('test_mode') == True:
    print("ERROR: test_mode=true 不得用于真实冻结（G27）")
    sys.exit(1)
print("✅ pending 记录验证通过")
GATE

REVIEW_RECORD="$AUTODEV/runtime/owner_taskpool_evalspec_review.json"
if [[ -f "$REVIEW_RECORD" ]]; then
    APPROVED=$(python3 -c "import json; d=json.load(open('$REVIEW_RECORD')); print(d.get('decision',''))" 2>/dev/null)
    if [[ "$APPROVED" != "approved" ]]; then
        echo "ERROR: 主人尚未批准（门禁 G12）" >&2; exit 1
    fi
else
    echo "ERROR: owner_taskpool_evalspec_review.json 不存在" >&2; exit 1
fi

python3 << PYEOF
import json, os

fp = '$FEATURE_DIR/taskpool_eval_spec.md'
ts = '$TS'
if os.path.exists(fp):
    with open(fp) as f: c = f.read()
    c = c.replace('| frozen | false |', '| frozen | true |')
    c = c.replace('| frozen_at | （确认后填写） |', f'| frozen_at | {ts} |')
    with open(fp, 'w') as f: f.write(c)

fs_path = '$AUTODEV/runtime/feature_state.json'
cfg_path = '$AUTODEV/runtime/taskpool_eval_config.json'

if os.path.exists(fs_path):
    with open(fs_path) as f: fs = json.load(f)
else: fs = {}
fs['status'] = 'taskpool_eval_spec_frozen'
fs['owner_taskpool_evalspec_approved'] = True
fs['updated_at'] = ts
with open(fs_path, 'w') as f: json.dump(fs, f, indent=2)

if os.path.exists(cfg_path):
    with open(cfg_path) as f: cfg = json.load(f)
else: cfg = {}
cfg['status'] = 'eval_spec_frozen'
cfg['eval_spec_frozen_at'] = ts
cfg['eval_spec_frozen_by'] = 'owner'
cfg['current_round'] = 1
with open(cfg_path, 'w') as f: json.dump(cfg, f, indent=2)

# 更新 pending
pending = json.load(open('$PENDING_REVIEWS'))
for rec in pending.get('pending', []):
    if rec.get('feature_id') == '$FEATURE_ID' and rec.get('target_type') == 'taskpool_evalspec':
        rec['status'] = 'approved'
        rec['resolved_at'] = ts
with open('$PENDING_REVIEWS', 'w') as f: json.dump(pending, f, indent=2)

print("✅ 任务池评估标准已冻结")
PYEOF

echo "💡 下一步：bash scripts/run_taskpool_eval_round.sh $FEATURE_ID 1"
