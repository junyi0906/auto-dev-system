#!/usr/bin/env bash
# run_taskpool_final_review.sh — 任务池第3轮终审
#
# 功能：执行任务池终审（第3轮），调用 AI 评估器
# 用法：bash scripts/run_taskpool_final_review.sh <feature_id>
#
# 门禁：G15（前2轮全部完成），G16（第3轮未通过不得提交主人确认）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ")

echo "[run_taskpool_final_review] 开始任务池终审（第3轮）..."

# === 门禁检查（G15）===
CFG="$AUTODEV/runtime/taskpool_eval_config.json"
if [[ -f "$CFG" ]]; then
    COMPLETED=$(python3 -c "import json; cfg=json.load(open('$CFG')); rounds=[r for r in cfg.get('round_history',[]) if r.get('approved') or r.get('eval_result')=='pass']; print(len(rounds))" 2>/dev/null || echo 0)
    if [[ "$COMPLETED" -lt 2 ]]; then
        echo "[run_taskpool_final_review] ERROR: 前2轮尚未全部完成（已完成=$COMPLETED/2，门禁 G15 未通过）" >&2
        exit 1
    fi
fi

# === 读取内容 ===
EVAL_SPEC_CONTENT=$(cat "$FEATURE_DIR/taskpool_eval_spec.md")
TASKPOOL_CONTENT=$(cat "$FEATURE_DIR/taskpool_candidate.md")

# === 调用 AI 终审 ===
echo "[run_taskpool_final_review] 🔍 调用 AI 终审评估器..."

ROUND_REPORT="$FEATURE_DIR/taskpool_rounds/round-03.md"

FINAL_RESULT=$(python3 << LLMEOF
import sys, os, json, re
sys.path.insert(0, '/Users/mima1234/.openclaw/workspace/scripts')
from llm_call import llm_call

os.environ['MINIMAX_API_KEY'] = 'sk-cp-NMZM9fhUm_uOX1xMsfumykrIfXY_9HJeenCWnMvqqaQfmLa51iXA_2eZLAlNBPMNY6656CZjxkKm6ze8tbX-fCcJFw9UjHPmJ8ts8-1m4_bHN-TR7wOOBFQ'

system_prompt = """你是 Task-Pool Evaluator，负责执行任务池终审（第3轮）。
终审规则：
1. 所有 critical 问题必须已解决，否则 FAIL
2. major 问题不超过 1 个，否则 FAIL
3. 只有所有 critical 已解决且 major<=1 时才可通过终审
输出 JSON 格式：{"final_verdict": "PASS | FAIL", "reasons": "理由", "remaining_issues": []}"""

user_prompt = f"""## 任务池终审（第3轮）

### 任务池内容
{TASKPOOL_CONTENT[:6000]}

### 评估标准（已冻结）
{EVAL_SPEC_CONTENT[:4000]}

请执行终审，输出有效 JSON。"""

try:
    result = llm_call(system_prompt, user_prompt, max_tokens=2048)
    print(result)
except Exception as e:
    print(f'{{"final_verdict": "FAIL", "reasons": "LLM调用异常: {e}", "remaining_issues": []}}')
LLMEOF
)

echo "$FINAL_RESULT" > /tmp/taskpool_final_result_${FEATURE_ID}.json

# === 生成终审报告 ===
python3 << PYEOF
import json, os, re

result_file = '/tmp/taskpool_final_result_${FEATURE_ID}.json'
feature_id = '$FEATURE_ID'
ts = '$TS'
feature_dir = '$FEATURE_DIR'
workspace = '/Users/mima1234/.openclaw/workspace'

with open(result_file) as f:
    raw = f.read().strip()
try:
    if '```json' in raw:
        raw = re.split(r'```json', raw)[1]
        raw = re.split(r'```', raw)[0]
    verdict_data = json.loads(raw)
except:
    verdict_data = {"final_verdict": "FAIL", "reasons": "解析异常", "remaining_issues": []}

verdict = verdict_data.get('final_verdict', 'FAIL')
reasons = verdict_data.get('reasons', '')
remaining = verdict_data.get('remaining_issues', [])

report_path = f'{feature_dir}/taskpool_rounds/round-03.md'
report = f"""# 任务池终审记录（第3轮）

**feature_id**：{feature_id}
**评估时间**：{ts}
**评估者**：Task-Pool Evaluator（MiniMax-M2.7-Highspeed AI）
**轮次类型**：终审轮 3

---

## 终审结论

### 最终裁决

**{verdict}**

### 理由

{reasons}

---

## 遗留问题

"""
if remaining:
    for issue in remaining:
        report += f"- **[{issue.get('id','?')}]** [{issue.get('severity','?')}] {issue.get('description','')}\n"
else:
    report += "无遗留问题。\n"

report += f"""

---

## 下一步

"""
if verdict == 'PASS':
    report += "- ✅ 终审通过：bash scripts/submit_final_taskpool_for_owner_review.sh {feature_id}\n"
    next_status = 'taskpool_ready_for_owner'
else:
    report += "- ❌ 终审未通过：分析问题\n"
    next_status = 'failed'

with open(report_path, 'w') as f:
    f.write(report)

print(f"终审报告已生成: {report_path}")
print(f"终审结果: {verdict}")

# === 更新 runtime ===
fs_path = workspace + '/.autodev/runtime/feature_state.json'
cfg_path = workspace + '/.autodev/runtime/taskpool_eval_config.json'

def update_json(path, updater):
    if os.path.exists(path):
        with open(path) as f:
            data = json.load(f)
    else:
        data = {}
    updater(data)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

update_json(fs_path, lambda d: d.update({
    'feature_id': feature_id,
    'status': next_status,
    'taskpool_round': 3,
    'updated_at': ts
}))

update_json(cfg_path, lambda d: d.update({
    'current_round': 3,
    'status': 'final_review_completed',
    'final_verdict': verdict,
    'last_updated': ts
}))

print("runtime 已更新")
PYEOF

echo "[run_taskpool_final_review] ✅ 终审完成"
echo "[run_taskpool_final_review] 💡 若 PASS：bash scripts/submit_final_taskpool_for_owner_review.sh $FEATURE_ID"
