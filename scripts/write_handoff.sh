#!/usr/bin/env bash
# write_handoff.sh — 写交接摘要
#
# 功能：生成当前状态的 handoff.md
# 用法：bash scripts/write_handoff.sh
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

LOOP_STATE="$AUTODEV/runtime/loop_state.json"
TASK_STATE="$AUTODEV/runtime/task_state.json"
ACTIVE_FEATURE="$AUTODEV/runtime/active_feature.json"
HANDOFF="$AUTODEV/runtime/handoff.md"
PROGRESS="$AUTODEV/runtime/progress.md"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

# 读取当前状态（带容错）
LOOP_ID=$(python3 -c "
import json, os
if os.path.exists('$LOOP_STATE'):
    print(json.load(open('$LOOP_STATE')).get('loop_id','loop-?'))
else:
    print('loop-?')
" 2>&1)

ACTIVE_FEATURE_ID=$(python3 -c "
import json, os
if os.path.exists('$ACTIVE_FEATURE'):
    print(json.load(open('$ACTIVE_FEATURE')).get('feature_id','none'))
else:
    print('none')
" 2>&1)

LAST_TASK=$(python3 -c "
import json, os
if os.path.exists('$LOOP_STATE'):
    print(json.load(open('$LOOP_STATE')).get('last_task_id','—'))
else:
    print('—')
" 2>&1)

CONSECUTIVE_FAILURES=$(python3 -c "
import json, os
if os.path.exists('$LOOP_STATE'):
    print(json.load(open('$LOOP_STATE')).get('consecutive_failures',0))
else:
    print(0)
" 2>&1)

TOTAL_COMPLETED=$(python3 -c "
import json, os
if os.path.exists('$LOOP_STATE'):
    print(json.load(open('$LOOP_STATE')).get('total_completed',0))
else:
    print(0)
" 2>&1)

STATUS=$(python3 -c "
import json, os
if os.path.exists('$LOOP_STATE'):
    print(json.load(open('$LOOP_STATE')).get('status','unknown'))
else:
    print('unknown')
" 2>&1)

# 读取 ready 任务
NEXT_TASK=$(python3 -c "
import json, os
if not os.path.exists('$TASK_STATE'):
    print('task_state.json 不存在')
else:
    with open('$TASK_STATE') as f:
        state = json.load(f)
    ready = state.get('by_status', {}).get('ready', [])
    if ready:
        print(ready[0])
    else:
        print('无 ready 任务')
" 2>&1)

# 读取 done/verified 任务
DONE_TASKS=$(python3 -c "
import json, os
if not os.path.exists('$TASK_STATE'):
    print('无')
else:
    with open('$TASK_STATE') as f:
        state = json.load(f)
    done = state.get('by_status', {}).get('done', [])
    verified = state.get('by_status', {}).get('verified', [])
    all_done = done + verified
    print(', '.join(all_done) if all_done else '无')
" 2>&1)

# 读取 progress 最近 3 条
RECENT_PROGRESS=$(python3 -c "
import os
if not os.path.exists('$PROGRESS'):
    print('')
else:
    lines = open('$PROGRESS').readlines()
    # 取最后 10 行
    recent = lines[-10:] if len(lines) > 10 else lines
    print(''.join(recent))
" 2>&1)

# 生成 handoff.md
cat > "$HANDOFF" << EOF
# Handoff — 交接摘要

**轮次**：$LOOP_ID
**时间**：$TS
**active_feature**：$ACTIVE_FEATURE_ID

---

## 当前阶段

- 系统状态：$STATUS
- 最后执行任务：$LAST_TASK
- 连续失败：$CONSECUTIVE_FAILURES 次
- 总完成任务：$TOTAL_COMPLETED 个

---

## 已完成事项（verified/done）

$DONE_TASKS

---

## 未完成但 ready 的下一个任务

$NEXT_TASK

---

## 最近进度记录

$RECENT_PROGRESS

---

## 恢复入口

\`\`\`bash
bash scripts/recover.sh
\`\`\`

---

## 禁止重复踩坑点

（见 lessons.md）

---
EOF

echo "[write_handoff] ✅ handoff.md 已更新"
echo "[write_handoff] 💡 轮次：$LOOP_ID | 最后任务：$LAST_TASK | 下个任务：$NEXT_TASK"
