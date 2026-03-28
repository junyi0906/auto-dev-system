#!/usr/bin/env bash
# freeze_plan_eval_spec.sh — 冻结方案评估标准
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[freeze_plan_eval_spec] 冻结方案评估标准..."

# G5 check: owner_plan_evalspec_review.json
REVIEW_RECORD="$AUTODEV/runtime/owner_plan_evalspec_review.json"
if [[ ! -f "$REVIEW_RECORD" ]]; then
    echo "ERROR: owner_plan_evalspec_review.json 不存在（门禁 G5 未通过）" >&2
    echo "必须先有主人对 plan_eval_spec 的批准记录" >&2
    exit 1
fi

DECISION=$(python3 -c "import json; d=json.load(open('$REVIEW_RECORD')); print(d.get('decision',''))" 2>/dev/null)
if [[ "$DECISION" != "approved" ]]; then
    echo "ERROR: owner decision=$DECISION，必须为 approved（门禁 G5 未通过）" >&2
    exit 1
fi

# G26 check: pending record must exist and be pending
RESULT=$(python3 "$SCRIPT_DIR/owner_decision.py" check "$FEATURE_ID" plan_evalspec 2>&1)
if echo "$RESULT" | grep -q "ERROR\|❌"; then
    echo "ERROR: pending 记录检查失败（G26）" >&2
    echo "$RESULT" >&2
    exit 1
fi
echo "✅ G26 检查通过"

# Freeze the eval spec
TARGET="$FEATURE_DIR/plan_eval_spec.md"
python3 - "$TARGET" "$TS" << 'PYEOF'
import sys
target, ts = sys.argv[1], sys.argv[2]
with open(target) as f: content = f.read()
content = content.replace('| frozen | false |', '| frozen | true |')
content = content.replace('| frozen_at | （确认后填写） |', f'| frozen_at | {ts} |')
if '## 冻结记录' not in content:
    content += f"\n\n---\n\n## 冻结记录\n\n| 字段 | 值 |\n|------|---|\n| frozen | true |\n| frozen_at | {ts} |\n| frozen_by | owner |\n"
with open(target, 'w') as f: f.write(content)
print(f"已冻结: {target}")
PYEOF

echo "✅ 方案评估标准已冻结"
echo "💡 下一步：bash scripts/run_plan_eval_round.sh $FEATURE_ID 1"
