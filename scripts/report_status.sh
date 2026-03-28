#!/usr/bin/env bash
# report_status.sh — 系统状态汇总报告
#
# 功能：汇总 feature 状态、任务状态、验证结果、失败项、恢复入口
# 用法：bash scripts/report_status.sh
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

TASK_STATE="$AUTODEV/runtime/task_state.json"
LOOP_STATE="$AUTODEV/runtime/loop_state.json"
ACTIVE_FEATURE="$AUTODEV/runtime/active_feature.json"
RUN_METRICS="$AUTODEV/runtime/run_metrics.json"
LAST_SNAPSHOT="$AUTODEV/runtime/last_stable_snapshot.json"
FAILURES="$AUTODEV/runtime/failures.md"
PROGRESS="$AUTODEV/runtime/progress.md"
HANDOFF="$AUTODEV/runtime/handoff.md"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "============================================="
echo " 无限自动开发系统 — 状态报告"
echo " 时间：$TS"
echo "============================================="

# --- 循环状态 ---
echo ""
echo "【循环状态】"
python3 << 'PYEOF'
import json, os

workspace = os.environ.get('WORKSPACE', '/Users/mima1234/.openclaw/workspace')
autodev = os.path.join(workspace, '.autodev')

loop_path = os.path.join(autodev, 'runtime/loop_state.json')
if os.path.exists(loop_path):
    with open(loop_path) as f:
        loop = json.load(f)
    print(f"  loop_id      : {loop.get('loop_id','?')}")
    print(f"  status       : {loop.get('status','?')}")
    print(f"  total_done   : {loop.get('total_completed',0)}")
    print(f"  total_failed : {loop.get('total_failed',0)}")
    print(f"  consecutive  : {loop.get('consecutive_failures',0)}")
    print(f"  last_task    : {loop.get('last_task_id','—')}")
    print(f"  active_feat  : {loop.get('active_feature','—')}")
    print(f"  last_snapshot: {loop.get('last_snapshot','—')}")
else:
    print("  loop_state.json 不存在")
PYEOF

# --- 任务状态汇总 ---
echo ""
echo "【任务状态汇总】"
python3 << 'PYEOF'
import json, os

workspace = os.environ.get('WORKSPACE', '/Users/mima1234/.openclaw/workspace')
autodev = os.path.join(workspace, '.autodev')
ts_path = os.path.join(autodev, 'runtime/task_state.json')

if os.path.exists(ts_path):
    with open(ts_path) as f:
        state = json.load(f)

    by_status = state.get('by_status', {})
    total_tasks = len(state.get('tasks', []))

    print(f"  总任务数   : {total_tasks}")
    for s in ['todo', 'ready', 'in_progress', 'blocked', 'failed', 'verified', 'done']:
        cnt = len(by_status.get(s, []))
        if cnt > 0:
            tasks = ', '.join(by_status[s][:5])
            if len(by_status[s]) > 5:
                tasks += f" ... (+{len(by_status[s])-5})"
            print(f"  {s:15}: {cnt} ({tasks})")
        else:
            print(f"  {s:15}: 0")
else:
    print("  task_state.json 不存在")
PYEOF

# --- 活跃 Feature ---
echo ""
echo "【活跃 Feature】"
python3 << 'PYEOF'
import json, os

workspace = os.environ.get('WORKSPACE', '/Users/mima1234/.openclaw/workspace')
autodev = os.path.join(workspace, '.autodev')
af_path = os.path.join(autodev, 'runtime/active_feature.json')

if os.path.exists(af_path):
    with open(af_path) as f:
        af = json.load(f)
    fid = af.get('feature_id', '—')
    print(f"  feature_id   : {fid}")
    print(f"  title        : {af.get('title','—')}")
    print(f"  status       : {af.get('status','?')}")
    print(f"  done_tasks   : {af.get('done_task_count',0)}")
    print(f"  next_ready   : {af.get('next_ready_task','—')}")
else:
    print("  active_feature.json 不存在")
PYEOF

# --- 运行指标 ---
echo ""
echo "【运行指标】"
python3 << 'PYEOF'
import json, os

workspace = os.environ.get('WORKSPACE', '/Users/mima1234/.openclaw/workspace')
autodev = os.path.join(workspace, '.autodev')
rm_path = os.path.join(autodev, 'runtime/run_metrics.json')

if os.path.exists(rm_path):
    with open(rm_path) as f:
        m = json.load(f)
    print(f"  loops             : {m.get('loops',0)}")
    print(f"  tasks_completed   : {m.get('tasks_completed',0)}")
    print(f"  tasks_failed      : {m.get('tasks_failed',0)}")
    print(f"  phantom_detected  : {m.get('phantom_detected',0)}")
    print(f"  recoveries        : {m.get('recoveries',0)}")
    print(f"  snapshots         : {m.get('snapshots',0)}")
    print(f"  spec_changes      : {m.get('spec_changes',0)}")
else:
    print("  run_metrics.json 不存在")
PYEOF

# --- 最近快照 ---
echo ""
echo "【最近快照】"
python3 << 'PYEOF'
import json, os

workspace = os.environ.get('WORKSPACE', '/Users/mima1234/.openclaw/workspace')
autodev = os.path.join(workspace, '.autodev')
ls_path = os.path.join(autodev, 'runtime/last_stable_snapshot.json')

if os.path.exists(ls_path):
    with open(ls_path) as f:
        ls = json.load(f)
    print(f"  snapshot_id : {ls.get('snapshot_id','—')}")
    print(f"  created_at  : {ls.get('created_at','—')}")
    print(f"  reason      : {ls.get('reason','—')}")
else:
    print("  无快照记录")
PYEOF

# --- 最近失败（最多 3 条）---
echo ""
echo "【最近失败（最多 3 条）】"
if [[ -f "$FAILURES" ]]; then
    grep "^### " "$FAILURES" | tail -3
else
    echo "  无失败记录"
fi

# --- 恢复入口 ---
echo ""
echo "【恢复入口】"
LATEST_SNAP=$(python3 -c "
import json, os
ls = '$AUTODEV/runtime/last_stable_snapshot.json'
if os.path.exists(ls):
    with open(ls) as f:
        d = json.load(f)
    print(d.get('snapshot_id','—'))
else:
    print('—')
" 2>&1)
echo "  bash scripts/recover.sh $LATEST_SNAP"
echo "  bash scripts/recover.sh <snapshot_id>  # 指定快照"

echo ""
echo "============================================="
echo "报告生成完毕：$(date +%Y-%m-%d\ %H:%M:%S)"
echo "============================================="
