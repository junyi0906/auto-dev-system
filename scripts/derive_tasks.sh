#!/usr/bin/env bash
# derive_tasks.sh — 从 plan 派生任务图
#
# 功能：从 feature 的 plan.md 读取实现顺序，生成 tasks.md 和更新 task_state.json
# 用法：bash scripts/derive_tasks.sh <feature_id>
#
# 注意：只派生新任务，不覆盖已有任务的状态
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

FEATURE_ID="${1:-}"
SPEC_DIR="$AUTODEV/specs/$FEATURE_ID"
TASK_STATE="$AUTODEV/runtime/task_state.json"
EVIDENCE_DIR="$SPEC_DIR/evidence"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

if [[ -z "$FEATURE_ID" ]]; then
    echo "[derive_tasks] ERROR: 必须提供 feature_id" >&2
    exit 1
fi

if [[ ! -f "$SPEC_DIR/plan.md" ]]; then
    echo "[derive_tasks] ERROR: plan.md 不存在：$SPEC_DIR/plan.md" >&2
    exit 1
fi

# 创建 evidence 目录
mkdir -p "$EVIDENCE_DIR"

echo "[derive_tasks] 从 plan 派生任务：$FEATURE_ID"

# 解析 plan.md 中的实现步骤（格式：1. xxx 或 ## 1. xxx）
STEPS=$(grep -E "^\d+\." "$SPEC_DIR/plan.md" 2>/dev/null | sed 's/^[0-9]*\. //' | grep -v "^\s*$" || echo "")

if [[ -z "$STEPS" ]]; then
    echo "[derive_tasks] ERROR: plan.md 中未找到 'N. ' 格式的实现步骤" >&2
    exit 1
fi

STEP_COUNT=$(echo "$STEPS" | wc -l | tr -d ' ')

# 构建 tasks.md
{
    echo "# Tasks: $FEATURE_ID"
    echo ""
    echo "## 任务图"
    echo ""
    echo "| task_id | title | depends_on | parallelizable | status |"
    echo "|---------|-------|------------|---------------|--------|"
} > "$SPEC_DIR/tasks.md"

# 更新 task_state.json
python3 << PYEOF
import json, os

TASK_STATE = '$TASK_STATE'
FEATURE_ID = '$FEATURE_ID'
STEPS = """$STEPS""".strip().split('\n')
EVIDENCE_DIR = '$EVIDENCE_DIR'
WORKSPACE = '$WORKSPACE'

# 读取或初始化 state
if os.path.exists(TASK_STATE):
    with open(TASK_STATE) as f:
        state = json.load(f)
else:
    state = {"tasks": [], "by_status": {"todo": [], "ready": [], "in_progress": [], "blocked": [], "failed": [], "verified": [], "done": []}, "by_feature": {}}

# 初始化 by_feature
if FEATURE_ID not in state.get('by_feature', {}):
    state['by_feature'][FEATURE_ID] = []

existing_ids = {t['task_id'] for t in state.get('tasks', [])}
new_count = 0

for i, step in enumerate(STEPS):
    step = step.strip()
    if not step:
        continue

    task_id = f"{FEATURE_ID}-{(i+1):03d}"
    evidence_path = f"specs/{FEATURE_ID}/evidence/{task_id}.sh"

    # tasks.md 表行
    tasks_md_line = f"| {task_id} | {step[:40]} | — | false | todo |"
    print(f"TASKS_MD_LINE:{tasks_md_line}")

    if task_id in existing_ids:
        # 已有任务：保留状态，只更新 title 等
        for t in state['tasks']:
            if t['task_id'] == task_id:
                t['title'] = step
                t['purpose'] = step
                t['evidence_path'] = evidence_path
                break
        print(f"  更新已有任务：{task_id}")
    else:
        # 新任务
        task = {
            "task_id": task_id,
            "feature_id": FEATURE_ID,
            "title": step,
            "purpose": step,
            "depends_on": [],
            "parallelizable": False,
            "target_files": [],
            "expected_output": "",
            "verification_method": "",
            "evidence_path": evidence_path,
            "status": "todo",
            "retry_count": 0,
            "blocked_reason": "",
            "rollback_hint": ""
        }
        state['tasks'].append(task)
        state['by_status']['todo'].append(task_id)
        state['by_feature'].setdefault(FEATURE_ID, []).append(task_id)
        new_count += 1
        print(f"  新增任务：{task_id}")

with open(TASK_STATE, 'w') as f:
    json.dump(state, f, indent=2, ensure_ascii=False)

print(f"NEW_COUNT:{new_count}")
PYEOF

# 追加 tasks.md 内容
{
    echo ""
    echo "## 任务详情"
    echo ""
    echo "（见上方任务图）"
    echo ""
    echo "**生成时间**：$TS"
    echo "**说明**：由 derive_tasks.sh 从 plan.md 自动派生"
} >> "$SPEC_DIR/tasks.md"

echo ""
echo "[derive_tasks] ✅ 派生完成"
echo "[derive_tasks] 💡 tasks.md 已更新，task_state.json 已同步"
echo "[derive_tasks] 下一步："
echo "  1. 编辑 tasks.md 补充 target_files / verification_method"
echo "  2. 创建 evidence 文件：mkdir -p specs/$FEATURE_ID/evidence/"
echo "  3. 将 todo 任务转为 ready：手动或通过 check_spec.sh"
