#!/usr/bin/env bash
# verify.sh — 验证任务结果
#
# 功能：分层验证任务完成状态
# 用法：bash scripts/verify.sh <task_id>
#
# 验证阶段（全部必须通过）：
#   STAGE 1: syntax precheck   — bash -n 语法检查（仅 precheck）
#   STAGE 2: target existence  — target_files 是否存在
#   STAGE 3: runtime execution — verification_method 是否执行成功
#   STAGE 4: evidence exist    — evidence_path 是否存在且有内容
#   STAGE 5: state writeback   — task_state 是否正确回写
#
# 不再把 bash -n 当最终通过条件
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

TASK_ID="${1:-}"
TASK_STATE="$AUTODEV/runtime/task_state.json"
LOOP_STATE="$AUTODEV/runtime/loop_state.json"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

if [[ -z "$TASK_ID" ]]; then
    echo "[verify] ERROR: 必须提供 task_id" >&2
    exit 1
fi

echo "[verify] ============================================="
echo "[verify] 验证任务：$TASK_ID"
echo "[verify] 时间：$TS"
echo "[verify] ============================================="

# ===== 读取任务信息 =====
TASK_JSON=$(python3 -c "
import json, sys
with open('$TASK_STATE') as f:
    state = json.load(f)
for t in state.get('tasks', []):
    if t.get('task_id') == '$TASK_ID':
        print(json.dumps(t))
        sys.exit(0)
print('NOT_FOUND')
" 2>&1 || echo "NOT_FOUND")

if [[ "$TASK_JSON" == "NOT_FOUND" ]]; then
    echo "[verify] ERROR: 任务 $TASK_ID 不存在于 task_state.json" >&2
    exit 1
fi

FEATURE_ID=$(echo "$TASK_JSON" | python3 -c "import json,sys; print(json.load(sys.stdin).get('feature_id',''))")
TARGET_FILES_STR=$(echo "$TASK_JSON" | python3 -c "import json,sys; print('|'.join(json.load(sys.stdin).get('target_files',[])))")
VERIFICATION_METHOD=$(echo "$TASK_JSON" | python3 -c "import json,sys; print(json.load(sys.stdin).get('verification_method',''))")
EVIDENCE_PATH=$(echo "$TASK_JSON" | python3 -c "import json,sys; print(json.load(sys.stdin).get('evidence_path',''))")
CURRENT_STATUS=$(echo "$TASK_JSON" | python3 -c "import json,sys; print(json.load(sys.stdin).get('status',''))")

IFS='|' read -ra TARGET_FILES <<< "$TARGET_FILES_STR"

echo "[verify] Feature：$FEATURE_ID"
echo "[verify] 当前状态：$CURRENT_STATUS"
echo ""

# ===== STAGE 1: syntax precheck =====
echo "[verify] [STAGE 1] 语法预检..."
STAGE1_PASS=true

for tf in "${TARGET_FILES[@]}"; do
    # 对脚本文件做 bash -n，对目录和其他文件跳过
    if [[ "$tf" == *.sh ]] && [[ -f "$WORKSPACE/$tf" ]]; then
        if bash -n "$WORKSPACE/$tf" 2>/dev/null; then
            echo "[verify]   ✅ bash -n $tf"
        else
            echo "[verify]   ❌ bash -n $tf（语法错误）"
            STAGE1_PASS=false
        fi
    elif [[ -d "$WORKSPACE/$tf" ]]; then
        echo "[verify]   ⚠️  $tf 是目录，跳过语法检查"
    elif [[ -f "$WORKSPACE/$tf" ]]; then
        echo "[verify]   ⚠️  $tf 非脚本，跳过语法检查"
    else
        echo "[verify]   ⚠️  $tf 不存在（将在 STAGE 2 检测）"
    fi
done

if [[ "$STAGE1_PASS" != "true" ]]; then
    echo "[verify] ❌ STAGE 1 失败：语法错误"
    exit 1
fi
echo "[verify] ✅ STAGE 1 通过"
echo ""

# ===== STAGE 2: target existence =====
echo "[verify] [STAGE 2] 目标文件存在性检查..."
STAGE2_PASS=true

if [[ ${#TARGET_FILES[@]} -eq 0 ]] || [[ -z "${TARGET_FILES[0]}" ]]; then
    echo "[verify]   ⚠️  无 target_files，跳过"
else
    for tf in "${TARGET_FILES[@]}"; do
        if [[ -f "$WORKSPACE/$tf" ]] || [[ -d "$WORKSPACE/$tf" ]]; then
            echo "[verify]   ✅ $tf 存在"
        else
            echo "[verify]   ❌ $tf 不存在"
            STAGE2_PASS=false
        fi
    done
fi

if [[ "$STAGE2_PASS" != "true" ]]; then
    echo "[verify] ❌ STAGE 2 失败：目标文件缺失"
    exit 1
fi
echo "[verify] ✅ STAGE 2 通过"
echo ""

# ===== STAGE 3: runtime execution =====
echo "[verify] [STAGE 3] 运行时执行验证..."
STAGE3_PASS=true

if [[ -z "$VERIFICATION_METHOD" ]]; then
    echo "[verify]   ⚠️  无 verification_method，跳过"
else
    echo "[verify]   执行：$VERIFICATION_METHOD"
    set +e
    eval "$VERIFICATION_METHOD" >> /tmp/verify_output_$$.txt 2>&1
    RESULT=$?
    set -e

    if [[ $RESULT -eq 0 ]]; then
        echo "[verify]   ✅ verification_method 执行成功（退出码 0）"
    else
        echo "[verify]   ❌ verification_method 执行失败（退出码 $RESULT）"
        STAGE3_PASS=false
    fi
fi

if [[ "$STAGE3_PASS" != "true" ]]; then
    echo "[verify] ❌ STAGE 3 失败"
    exit 1
fi
echo "[verify] ✅ STAGE 3 通过"
echo ""

# ===== STAGE 4: evidence existence =====
echo "[verify] [STAGE 4] 证据存在性验证..."
STAGE4_PASS=true

if [[ -z "$EVIDENCE_PATH" ]]; then
    echo "[verify]   ⚠️  无 evidence_path，跳过"
else
    FULL_EVIDENCE="$WORKSPACE/$EVIDENCE_PATH"
    if [[ -f "$FULL_EVIDENCE" ]] && [[ -s "$FULL_EVIDENCE" ]]; then
        echo "[verify]   ✅ evidence 存在：$EVIDENCE_PATH"
    else
        echo "[verify]   ❌ evidence 不存在或为空：$EVIDENCE_PATH"
        STAGE4_PASS=false
    fi
fi

if [[ "$STAGE4_PASS" != "true" ]]; then
    echo "[verify] ❌ STAGE 4 失败"
    exit 1
fi
echo "[verify] ✅ STAGE 4 通过"
echo ""

# ===== STAGE 5: state writeback =====
echo "[verify] [STAGE 5] 状态回写..."

# 确认任务存在于 tasks 数组
TASK_EXISTS=$(python3 -c "
import json
with open('$TASK_STATE') as f:
    state = json.load(f)
for t in state.get('tasks', []):
    if t.get('task_id') == '$TASK_ID':
        print('EXISTS')
        break
else:
    print('NOT_FOUND')
" 2>&1)

if [[ "$TASK_EXISTS" != "EXISTS" ]]; then
    echo "[verify] ❌ STAGE 5 失败：任务不在 tasks 数组中"
    exit 1
fi

# 更新状态为 verified
python3 << PYEOF
import json

with open('$TASK_STATE') as f:
    state = json.load(f)

# 确保任务在 tasks 数组中
task_found = False
for t in state.get('tasks', []):
    if t.get('task_id') == '$TASK_ID':
        t['status'] = 'verified'
        task_found = True
        break

if not task_found:
    print("ERROR: task not found in tasks array")
    exit(1)

# 从所有状态列表移除
for s in state.get('by_status', {}):
    if '$TASK_ID' in state['by_status'][s]:
        state['by_status'][s].remove('$TASK_ID')

# 加入 verified 列表
state['by_status'].setdefault('verified', []).append('$TASK_ID')

with open('$TASK_STATE', 'w') as f:
    json.dump(state, f, indent=2, ensure_ascii=False)

print("task_state.json 回写完成")
PYEOF

# 更新 loop_state
python3 << PYEOF
import json

with open('$LOOP_STATE') as f:
    loop = json.load(f)

loop['status'] = 'idle'
loop['last_task_id'] = '$TASK_ID'
loop['consecutive_failures'] = 0

with open('$LOOP_STATE', 'w') as f:
    json.dump(loop, f, indent=2)
PYEOF

echo "[verify] ✅ STAGE 5 通过（verified）"
echo ""

# ===== 全部通过 =====
echo "[verify] ============================================="
echo "[verify] ✅ 任务 $TASK_ID 全部验证通过"
echo "[verify] 下一状态：verified"
echo "[verify] 下一步：标记 done → bash scripts/mark_done.sh $TASK_ID"
echo "[verify] ============================================="

# 清理临时文件
rm -f /tmp/verify_output_$$.txt

exit 0
