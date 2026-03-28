#!/usr/bin/env bash
# audit_task_completion.sh — 伪完成审计器
#
# 功能：扫描所有 done/verified 任务，检查是否有 phantom completion
# 用法：bash scripts/audit_task_completion.sh
#
# Phantom Detection 逻辑：
#   1. target_files 全部不存在 → phantom
#   2. evidence_path 不存在或为空 → phantom
#   3. verification_method 执行失败 → phantom
#   4. 任务在 tasks[] 但不在任何 by_status 列表 → phantom（ dangling）
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

TASK_STATE="$AUTODEV/runtime/task_state.json"
FAILURES="$AUTODEV/runtime/failures.md"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[audit] ============================================="
echo "[audit] 开始伪完成审计..."
echo "[audit] 时间：$TS"
echo "[audit] ============================================="

if [[ ! -f "$TASK_STATE" ]]; then
    echo "[audit] ERROR: task_state.json 不存在" >&2
    exit 1
fi

# 运行 phantom 检测
AUDIT_RESULT=$(python3 << 'PYEOF'
import os, json, sys, subprocess

WORKSPACE = os.environ.get('WORKSPACE', '/Users/mima1234/.openclaw/workspace')
task_state = os.environ.get('TASK_STATE', '/Users/mima1234/.openclaw/workspace/.autodev/runtime/task_state.json')
failures_path = os.environ.get('FAILURES', '/Users/mima1234/.openclaw/workspace/.autodev/runtime/failures.md')
ts = os.environ.get('TS', '')

phantom_entries = []
dangling_entries = []

try:
    with open(task_state) as f:
        state = json.load(f)
except Exception as e:
    print(f"ERROR:{e}")
    sys.exit(0)

# 所有已完成的候选（done + verified + in_progress）
# 支持两种数据模型：by_status（旧） 或 tasks[] 内嵌 status（新）
if 'by_status' in state:
    completed = set(state.get('by_status', {}).get('done', []))
    completed |= set(state.get('by_status', {}).get('verified', []))
    completed |= set(state.get('by_status', {}).get('in_progress', []))
    all_in_list = set()
    for s, lst in state.get('by_status', {}).items():
        all_in_list.update(lst)
    all_task_ids = {t['task_id'] for t in state.get('tasks', [])}
    for tid in all_task_ids:
        if tid not in all_in_list:
            dangling_entries.append(tid)
            print(f"DANGLING: {tid}", file=sys.stderr)
else:
    # 新数据模型：直接从 tasks[] 读取 status
    completed = set()
    for t in state.get('tasks', []):
        if t.get('status') in ('done', 'verified', 'in_progress'):
            completed.add(t['task_id'])

# phantom：已完成但无 evidence 或 target_files
for tid in completed:
    for t in state.get('tasks', []):
        if t.get('task_id') == tid:
            # 检查 evidence_path
            ep = t.get('evidence_path', '')
            if ep:
                full_evidence = os.path.join(WORKSPACE, ep.lstrip('/'))
                if not os.path.exists(full_evidence) or os.path.getsize(full_evidence) == 0:
                    phantom_entries.append(f"{tid}: evidence 不存在或为空 ({ep})")
                    print(f"PHANTOM: {tid} - evidence 不存在或为空", file=sys.stderr)
                    continue

            # 检查 target_files（至少有一个存在）
            tfs = t.get('target_files', [])
            if tfs:
                all_missing = True
                for tf in tfs:
                    full_path = os.path.join(WORKSPACE, tf.lstrip('/'))
                    if os.path.exists(full_path):
                        all_missing = False
                        break
                if all_missing:
                    phantom_entries.append(f"{tid}: 所有 target_files 都不存在")
                    print(f"PHANTOM: {tid} - 所有 target_files 都不存在", file=sys.stderr)
                    continue

            # 检查 verification_method（如果存在且非空）
            vm = t.get('verification_method', '').strip()
            if vm and vm not in ['bash -n', '', 'N/A', 'none']:
                # 尝试执行（只对非 bash -n 的做真实执行）
                if not vm.startswith('bash -n'):
                    result = subprocess.run(vm, shell=True, capture_output=True, timeout=10, cwd=WORKSPACE)
                    if result.returncode != 0:
                        phantom_entries.append(f"{tid}: verification_method 执行失败（{vm[:50]}...）")
                        print(f"PHANTOM: {tid} - vm 执行失败", file=sys.stderr)

            break

# 写 failures.md
if phantom_entries or dangling_entries:
    with open(failures_path, 'a') as f:
        f.write(f"\n### [PHANTOM-AUDIT] 时间：{ts}\n")
        f.write(f"\n- **类型**：phantom completion / dangling task\n")
        f.write(f"- **检测数量**：phantom={len(phantom_entries)}, dangling={len(dangling_entries)}\n")
        if phantom_entries:
            f.write(f"- **phantom 任务**：\n")
            for e in phantom_entries:
                f.write(f"  - {e}\n")
        if dangling_entries:
            f.write(f"- **dangling 任务**：\n")
            for e in dangling_entries:
                f.write(f"  - {e}\n")
        f.write(f"- **处理方式**：已从 by_status 移除，保留在 tasks[] 供人工检查\n")
        f.write(f"\n")

print(f"PHANTOM_COUNT:{len(phantom_entries)}")
print(f"DANGLING_COUNT:{len(dangling_entries)}")
PYEOF
)

PHANTOM_COUNT=$(echo "$AUDIT_RESULT" | grep "PHANTOM_COUNT:" | cut -d: -f2 | tr -d ' ')
DANGLING_COUNT=$(echo "$AUDIT_RESULT" | grep "DANGLING_COUNT:" | cut -d: -f2 | tr -d ' ')
AUDIT_ERROR=$(echo "$AUDIT_RESULT" | grep "^ERROR:" | cut -d: -f2- || echo "")

if [[ -n "$AUDIT_ERROR" ]]; then
    echo "[audit] ERROR: $AUDIT_ERROR" >&2
    exit 1
fi

echo ""
echo "[audit] 检测结果："
echo "[audit]   phantom completion：${PHANTOM_COUNT:-0} 个"
echo "[audit]   dangling task：${DANGLING_COUNT:-0} 个"

# 清理 dangling 任务（只从 by_status 移除，不删除任务本身）
if [[ "${DANGLING_COUNT:-0}" -gt 0 && -n "$(python3 -c "import json; d=json.load(open('$TASK_STATE')); print('has_by_status' if 'by_status' in d else '')")" ]]; then
    python3 << PYEOF
import json

with open('$TASK_STATE') as f:
    state = json.load(f)

all_in_list = set()
for lst in state.get('by_status', {}).values():
    all_in_list.update(lst)

all_task_ids = {t['task_id'] for t in state.get('tasks', [])}
dangling = [tid for tid in all_task_ids if tid not in all_in_list]

if dangling:
    print(f"[audit] 清理 {len(dangling)} 个 dangling 任务（仅移除状态引用，保留任务对象）")
    # 把 dangling 放回 todo
    for tid in dangling:
        state['by_status'].setdefault('todo', []).append(tid)
        for t in state.get('tasks', []):
            if t['task_id'] == tid:
                t['status'] = 'todo'
                break

    with open('$TASK_STATE', 'w') as f:
        json.dump(state, f, indent=2)
    print("[audit] dangling 任务已放回 todo")
PYEOF
fi

if [[ "${PHANTOM_COUNT:-0}" -gt 0 ]]; then
    echo ""
    echo "[audit] ❌ 发现 phantom completion，需要人工介入"
    echo "[audit] 请检查 failures.md"
    echo "[audit] 可选操作："
    echo "   - 修复 evidence 后重新 verify"
    echo "   - 删除 phantom 任务：python3 -c \"...\""
    exit 2
else
    echo ""
    echo "[audit] ✅ 无 phantom completion，审计通过"
    exit 0
fi
