#!/usr/bin/env bash
# run_taskpool_eval_round.sh — 运行任务池评估轮次
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id> <round_no>}"
ROUND="${2:?用法：bash $0 <feature_id> <round_no>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[run_taskpool_eval_round] 开始任务池第 $ROUND 轮评估（feature: $FEATURE_ID）..."

# === 门禁检查 ===
EVAL_SPEC="$FEATURE_DIR/taskpool_eval_spec.md"
if [[ ! -f "$EVAL_SPEC" ]]; then
    echo "ERROR: taskpool_eval_spec.md 不存在" >&2
    exit 1
fi

FROZEN=$(grep -c "frozen | true" "$EVAL_SPEC" 2>/dev/null || echo 0)
if [[ "$FROZEN" -eq 0 ]]; then
    echo "ERROR: 评估标准未冻结" >&2
    exit 1
fi

# Read taskpool and eval spec
TASKPOOL_CONTENT=$(cat "$FEATURE_DIR/taskpool_candidate.md" 2>/dev/null || echo "(empty)")
EVAL_SPEC_CONTENT=$(cat "$EVAL_SPEC" 2>/dev/null || echo "(empty)")

# === 调用 LLM 执行评估 ===
echo "[run_taskpool_eval_round] 调用 AI 评估器..."

ROUND_REPORT="$FEATURE_DIR/taskpool_rounds/round-$(printf '%02d' $ROUND).md"
mkdir -p "$FEATURE_DIR/taskpool_rounds"

# Write Python script to temp file
TEMP_PY=$(mktemp /tmp/taskpool_eval_XXXXXX.py)
cat > "$TEMP_PY" << 'LLEOF'
import sys, os, json, base64
sys.path.insert(0, '/Users/mima1234/.openclaw/workspace/scripts')
from llm_call import llm_call

system_prompt = """你是 Task-Pool Evaluator，负责评估任务池候选的质量。
你的职责是严格按冻结后的 taskpool_eval_spec v2 进行评估。
输出必须是有效的 JSON 格式，包含：eval_result, issues, summary, evaluator_notes。"""

# Read content from environment
PLAN_CONTENT = base64.b64decode(os.environ['TASKPOOL_CONTENT_B64']).decode('utf-8')
EVAL_SPEC_CONTENT = base64.b64decode(os.environ['EVAL_SPEC_CONTENT_B64']).decode('utf-8')
ROUND = os.environ['ROUND']

user_prompt = """## 待评估的任务池候选（第 %s 轮）

### 任务池内容
%s

### 评估标准（已冻结，taskpool_eval_spec v2）
%s

请严格按评估标准对任务池进行评估，输出有效 JSON。""" % (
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
TASKPOOL_CONTENT_B64=$(echo -n "$TASKPOOL_CONTENT" | base64)
EVAL_SPEC_CONTENT_B64=$(echo -n "$EVAL_SPEC_CONTENT" | base64)

export TASKPOOL_CONTENT_B64 EVAL_SPEC_CONTENT_B64 ROUND FEATURE_ID TS
EVAL_RESULT=$(python3 "$TEMP_PY")
rm -f "$TEMP_PY"

echo "$EVAL_RESULT" > /tmp/taskpool_eval_result_${FEATURE_ID}_r${ROUND}.json

# === 解析评估结果 ===
echo "[run_taskpool_eval_round] 解析评估结果..."

export FEATURE_ID ROUND TS FEATURE_DIR WORKSPACE
PARSE_RESULT=$(python3 "$SCRIPT_DIR/taskpool_eval_parser.py" "$FEATURE_ID" "$ROUND" "$TS" "$FEATURE_DIR" "$WORKSPACE")
rm -f /tmp/taskpool_eval_result_${FEATURE_ID}_r${ROUND}.json

REPORT_PATH=$(echo "$PARSE_RESULT" | grep '^REPORT_PATH=' | cut -d= -f2)
EVAL_RESULT=$(echo "$PARSE_RESULT" | grep '^EVAL_RESULT=' | cut -d= -f2)
ISSUE_COUNT=$(echo "$PARSE_RESULT" | grep '^ISSUE_COUNT=' | cut -d= -f2)

echo ""
echo "评估报告已生成: $REPORT_PATH"
echo "评估结果: $EVAL_RESULT, 问题数: $ISSUE_COUNT"
echo ""
echo "runtime 状态已更新"
