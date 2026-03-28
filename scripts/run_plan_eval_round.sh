#!/usr/bin/env bash
# run_plan_eval_round.sh — 运行方案评估轮次
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id> <round_no>}"
ROUND="${2:?用法：bash $0 <feature_id> <round_no>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[run_plan_eval_round] 开始方案第 $ROUND 轮评估（feature: $FEATURE_ID）..."

# === 门禁检查 ===
EVAL_SPEC="$FEATURE_DIR/plan_eval_spec.md"
if [[ ! -f "$EVAL_SPEC" ]]; then
    echo "ERROR: plan_eval_spec.md 不存在（G4 未通过）" >&2
    exit 1
fi

FROZEN=$(grep -c "frozen | true" "$EVAL_SPEC" 2>/dev/null || echo 0)
if [[ "$FROZEN" -eq 0 ]]; then
    echo "ERROR: 评估标准未冻结（门禁 G6 未通过）" >&2
    exit 1
fi

# Read plan and eval spec
PLAN_CONTENT=$(cat "$FEATURE_DIR/plan_candidate.md" 2>/dev/null || echo "(empty)")
EVAL_SPEC_CONTENT=$(cat "$EVAL_SPEC" 2>/dev/null || echo "(empty)")

# === 调用 LLM 执行评估 ===
echo "[run_plan_eval_round] 调用 AI 评估器..."

ROUND_REPORT="$FEATURE_DIR/plan_rounds/round-$(printf '%02d' $ROUND).md"
mkdir -p "$FEATURE_DIR/plan_rounds"

# Write Python script to temp file
TEMP_PY=$(mktemp /tmp/plan_eval_XXXXXX.py)
cat > "$TEMP_PY" << 'LLEOF'
import sys, os, json, base64
sys.path.insert(0, '/Users/mima1234/.openclaw/workspace/scripts')
from llm_call import llm_call

# Read fixed evaluator prompt from file (respects Rule-P1~P4)
import os
PROMPT_FILE = '/Users/mima1234/.openclaw/workspace/.autodev/plan_evaluator_prompt.md'
if os.path.exists(PROMPT_FILE):
    with open(PROMPT_FILE) as pf:
        system_prompt = pf.read().strip()
else:
    system_prompt = """你是 Plan Evaluator。
评估原则：(P1)必须检查外部实现工件；(P2)不得因代码未嵌入plan而fail；
(P3)区分脚本existence/interface/evidence/runtime；(P4)不得自行新增未冻结要求。
输出JSON: eval_result, issues, summary, evaluator_notes, hard_fail_triggered, evaluator_drift_detected。"""

# Read content from environment
PLAN_CONTENT = base64.b64decode(os.environ['PLAN_CONTENT_B64']).decode('utf-8')
EVAL_SPEC_CONTENT = base64.b64decode(os.environ['EVAL_SPEC_CONTENT_B64']).decode('utf-8')
ROUND = os.environ['ROUND']

user_prompt = """## 待评估的方案候选（第 %s 轮）

### 方案内容
%s

### 评估标准（已冻结）
%s

请严格按评估标准对方案进行评估，输出有效 JSON。""" % (
    ROUND,
    PLAN_CONTENT[:8000],
    EVAL_SPEC_CONTENT[:4000]
)

try:
    result = llm_call(system_prompt, user_prompt, max_tokens=4096)
    print(result)
except Exception as e:
    print(json.dumps({"error": str(e)}))
LLEOF

# Set env vars with base64-encoded content
PLAN_CONTENT_B64=$(echo -n "$PLAN_CONTENT" | base64)
EVAL_SPEC_CONTENT_B64=$(echo -n "$EVAL_SPEC_CONTENT" | base64)

export PLAN_CONTENT_B64 EVAL_SPEC_CONTENT_B64 ROUND FEATURE_ID TS
EVAL_RESULT=$(python3 "$TEMP_PY")
rm -f "$TEMP_PY"

echo "$EVAL_RESULT" > /tmp/plan_eval_result_${FEATURE_ID}_r${ROUND}.json

# === 解析评估结果 ===
echo "[run_plan_eval_round] 解析评估结果..."

export FEATURE_ID ROUND TS FEATURE_DIR WORKSPACE
PARSE_RESULT=$(python3 "$SCRIPT_DIR/plan_eval_parser.py" "$FEATURE_ID" "$ROUND" "$TS" "$FEATURE_DIR" "$WORKSPACE")
rm -f /tmp/plan_eval_result_${FEATURE_ID}_r${ROUND}.json

REPORT_PATH=$(echo "$PARSE_RESULT" | grep '^REPORT_PATH=' | cut -d= -f2)
EVAL_RESULT=$(echo "$PARSE_RESULT" | grep '^EVAL_RESULT=' | cut -d= -f2)
ISSUE_COUNT=$(echo "$PARSE_RESULT" | grep '^ISSUE_COUNT=' | cut -d= -f2)

echo ""
echo "评估报告已生成: $REPORT_PATH"
echo "评估结果: $EVAL_RESULT, 问题数: $ISSUE_COUNT"
echo ""
echo "runtime 状态已更新"
