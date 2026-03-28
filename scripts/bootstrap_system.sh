#!/usr/bin/env bash
# bootstrap_system.sh — 系统初始化脚本（幂等版）
#
# 功能：初始化 .autodev/ 目录结构和所有运行时文件
# 用法：bash scripts/bootstrap_system.sh
#
# 幂等规则：仅当文件不存在或为空时才创建，不覆盖已有状态
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[bootstrap] 开始初始化系统..."
echo "[bootstrap] 工作区：$WORKSPACE"

# 1. 创建目录结构
mkdir -p "$AUTODEV/runtime"
mkdir -p "$AUTODEV/templates"
mkdir -p "$AUTODEV/presets/default"
mkdir -p "$AUTODEV/specs"
mkdir -p "$AUTODEV/snapshots"
mkdir -p "$WORKSPACE/reports"
echo "[bootstrap] ✅ 目录结构已创建"

# 2. loop_state.json（幂等）
if [[ ! -f "$AUTODEV/runtime/loop_state.json" ]] || [[ ! -s "$AUTODEV/runtime/loop_state.json" ]]; then
    cat > "$AUTODEV/runtime/loop_state.json" << 'EOF'
{
  "loop_id": "loop-001",
  "status": "idle",
  "started_at": null,
  "last_task_id": null,
  "consecutive_failures": 0,
  "total_completed": 0,
  "total_failed": 0,
  "active_feature": null,
  "last_snapshot": null,
  "last_handoff": null,
  "bootstrap_done": true
}
EOF
    echo "[bootstrap] ✅ loop_state.json 初始化完成"
else
    echo "[bootstrap] ✅ loop_state.json 已存在，保留"
fi

# 3. active_feature.json（幂等）
if [[ ! -f "$AUTODEV/runtime/active_feature.json" ]] || [[ ! -s "$AUTODEV/runtime/active_feature.json" ]]; then
    cat > "$AUTODEV/runtime/active_feature.json" << 'EOF'
{
  "feature_id": null,
  "title": null,
  "spec_version": null,
  "status": "none",
  "ready_task_count": 0,
  "in_progress_task_count": 0,
  "verified_task_count": 0,
  "done_task_count": 0,
  "blocked_task_count": 0,
  "failed_task_count": 0,
  "next_ready_task": null
}
EOF
    echo "[bootstrap] ✅ active_feature.json 初始化完成"
else
    echo "[bootstrap] ✅ active_feature.json 已存在，保留"
fi

# 4. task_state.json（幂等）
if [[ ! -f "$AUTODEV/runtime/task_state.json" ]] || [[ ! -s "$AUTODEV/runtime/task_state.json" ]]; then
    cat > "$AUTODEV/runtime/task_state.json" << 'EOF'
{
  "tasks": [],
  "by_status": {
    "todo": [],
    "ready": [],
    "in_progress": [],
    "blocked": [],
    "failed": [],
    "verified": [],
    "done": []
  },
  "by_feature": {}
}
EOF
    echo "[bootstrap] ✅ task_state.json 初始化完成"
else
    echo "[bootstrap] ✅ task_state.json 已存在，保留"
fi

# 5. run_metrics.json（幂等）
if [[ ! -f "$AUTODEV/runtime/run_metrics.json" ]] || [[ ! -s "$AUTODEV/runtime/run_metrics.json" ]]; then
    cat > "$AUTODEV/runtime/run_metrics.json" << EOF
{
  "loops": 0,
  "tasks_completed": 0,
  "tasks_failed": 0,
  "tasks_blocked": 0,
  "phantom_detected": 0,
  "recoveries": 0,
  "snapshots": 0,
  "spec_changes": 0,
  "task_graph_refreshes": 0,
  "total_run_time_seconds": 0,
  "last_reset": "$TS"
}
EOF
    echo "[bootstrap] ✅ run_metrics.json 初始化完成"
else
    echo "[bootstrap] ✅ run_metrics.json 已存在，保留"
fi

# 6. handoff.md（幂等）
if [[ ! -f "$AUTODEV/runtime/handoff.md" ]] || [[ ! -s "$AUTODEV/runtime/handoff.md" ]]; then
    cat > "$AUTODEV/runtime/handoff.md" << EOF
# Handoff — 交接摘要

**轮次**：loop-001
**时间**：$TS
**active_feature**：系统已初始化

---

## 当前阶段

系统初始化完成，bootstrap 成功。

---

## 已完成事项

- bootstrap_system.sh 执行成功
- runtime/ 目录结构创建完成
- 所有 runtime JSON 文件初始化完成

---

## 恢复入口

\`\`\`bash
bash scripts/recover.sh
\`\`\`

---
EOF
    echo "[bootstrap] ✅ handoff.md 初始化完成"
else
    echo "[bootstrap] ✅ handoff.md 已存在，保留"
fi

# 7. progress.md（幂等）
if [[ ! -f "$AUTODEV/runtime/progress.md" ]] || [[ ! -s "$AUTODEV/runtime/progress.md" ]]; then
    cat > "$AUTODEV/runtime/progress.md" << 'EOF'
# Progress — 执行进度日志

## 轮次记录

（每次任务完成后追加一行）

| 轮次 | 时间 | 任务 | 结果 | 证据 |
|------|------|------|------|------|

EOF
    echo "[bootstrap] ✅ progress.md 初始化完成"
else
    echo "[bootstrap] ✅ progress.md 已存在，保留"
fi

# 8. failures.md（幂等）
if [[ ! -f "$AUTODEV/runtime/failures.md" ]] || [[ ! -s "$AUTODEV/runtime/failures.md" ]]; then
    cat > "$AUTODEV/runtime/failures.md" << 'EOF'
# Failures — 失败记录

## 失败条目

（每次失败后追加一条）

EOF
    echo "[bootstrap] ✅ failures.md 初始化完成"
else
    echo "[bootstrap] ✅ failures.md 已存在，保留"
fi

# 9. lessons.md（幂等）
if [[ ! -f "$AUTODEV/runtime/lessons.md" ]] || [[ ! -s "$AUTODEV/runtime/lessons.md" ]]; then
    cat > "$AUTODEV/runtime/lessons.md" << 'EOF'
# Lessons — 经验教训

## 提炼条目

（每次从失败或成功中提炼）

EOF
    echo "[bootstrap] ✅ lessons.md 初始化完成"
else
    echo "[bootstrap] ✅ lessons.md 已存在，保留"
fi

# 10. decisions.md（幂等）
if [[ ! -f "$AUTODEV/runtime/decisions.md" ]] || [[ ! -s "$AUTODEV/runtime/decisions.md" ]]; then
    cat > "$AUTODEV/runtime/decisions.md" << 'EOF'
# Decisions — 架构决策

## 高价值决策

（每次重要架构决策后追加一条）

EOF
    echo "[bootstrap] ✅ decisions.md 初始化完成"
else
    echo "[bootstrap] ✅ decisions.md 已存在，保留"
fi

# 11. last_stable_snapshot.json（幂等）
if [[ ! -f "$AUTODEV/runtime/last_stable_snapshot.json" ]] || [[ ! -s "$AUTODEV/runtime/last_stable_snapshot.json" ]]; then
    cat > "$AUTODEV/runtime/last_stable_snapshot.json" << 'EOF'
{
  "snapshot_id": null,
  "created_at": null,
  "loop_state": null,
  "active_feature": null,
  "task_state": null,
  "reason": null
}
EOF
    echo "[bootstrap] ✅ last_stable_snapshot.json 初始化完成"
else
    echo "[bootstrap] ✅ last_stable_snapshot.json 已存在，保留"
fi

# 12. global-intent.md（幂等）
if [[ ! -f "$AUTODEV/global-intent.md" ]] || [[ ! -s "$AUTODEV/global-intent.md" ]]; then
    cat > "$AUTODEV/global-intent.md" << 'EOF'
# Global Intent — 全局目标

> 系统级目标描述。所有 feature spec 的 goals 必须与此处一致或更具体。

## 使命

构建一个可持续运行、可验证、可从故障恢复的自动开发系统，使人类能够通过自然语言指令驱动持续的软件构建。

## 核心价值

1. **规格驱动**：所有行动从规格派生，禁止凭空生成
2. **证据即完成**：无证据的完成是谎言
3. **可验证**：每轮产出必须可独立验证
4. **可恢复**：任何状态可从快照恢复

## 长期目标

- 无人干预下持续构建真实可用的软件
- 每次迭代都能产生可运行的工件
- 故障自动恢复，不丢失进度
EOF
    echo "[bootstrap] ✅ global-intent.md 初始化完成"
else
    echo "[bootstrap] ✅ global-intent.md 已存在，保留"
fi

# 13. global-constraints.md（幂等）
if [[ ! -f "$AUTODEV/global-constraints.md" ]] || [[ ! -s "$AUTODEV/global-constraints.md" ]]; then
    cat > "$AUTODEV/global-constraints.md" << 'EOF'
# Global Constraints — 全局约束

> 系统级硬约束。所有 feature spec / plan 不得突破。

## 硬约束

1. **禁止跳过规格**：任何编码行为必须先有 spec
2. **禁止 phantom completion**：声称完成但无证据 → 系统失败
3. **禁止绕过验证**：验证失败必须打回，不得伪造通过
4. **禁止多主控并行**：单主控串行推进
5. **禁止绝对路径**：所有路径相对于仓库根
6. **禁止会话历史作为状态**：文件是唯一真相来源

## 运行时约束

- 每轮最多执行 1 个任务
- 每次中断必须写 handoff
- 每个 feature 必须有 spec + checklist + plan + tasks
EOF
    echo "[bootstrap] ✅ global-constraints.md 初始化完成"
else
    echo "[bootstrap] ✅ global-constraints.md 已存在，保留"
fi

# 14. success-criteria.md（幂等）
if [[ ! -f "$AUTODEV/success-criteria.md" ]] || [[ ! -s "$AUTODEV/success-criteria.md" ]]; then
    cat > "$AUTODEV/success-criteria.md" << 'EOF'
# Success Criteria — 成功标准

> 系统级成功指标。用于评估整体运行质量。

## 核心指标

| 指标 | 定义 | 阈值 |
|------|------|------|
| 完成率 | done / (todo + ready + in_progress) | 越高越好 |
| 伪完成率 | phantom / done | < 5% |
| 恢复成功率 | recover 成功 / recover 总次数 | > 95% |
| 规格通过率 | checklist 通过 / 总 feature | 100% |

## 通过条件

系统通过当且仅当：
1. recover.sh 可在任意快照后恢复
2. bootstrap_system.sh 可在干净目录重新初始化
3. 无 phantom completion
4. 所有 verified 任务有真实 evidence
EOF
    echo "[bootstrap] ✅ success-criteria.md 初始化完成"
else
    echo "[bootstrap] ✅ success-criteria.md 已存在，保留"
fi

# 15. templates/ 补全（幂等）
TPL_SPEC="$AUTODEV/templates/spec-template.md"
if [[ ! -f "$TPL_SPEC" ]] || [[ ! -s "$TPL_SPEC" ]]; then
cat > "$TPL_SPEC" << 'EOF'
# Spec Template

## 元信息

| 字段 | 值 |
|------|---|
| feature_id | |
| title | |
| version | 1.0.0 |
| status | draft |

## 用户问题
（描述目标用户遇到的具体问题）

## 目标
1.

## 非目标
1.

## 参与者
-

## 功能需求
-

## 验收标准
1. AC-1：（可验证的验收条件）
EOF
echo "[bootstrap] ✅ 创建模板：spec-template.md"
else
echo "[bootstrap] ✅ 模板已存在：spec-template.md"
fi

for tpl in checklist-template.md plan-template.md tasks-template.md contract-template.md quickstart-template.md; do
    tpl_path="$AUTODEV/templates/$tpl"
    if [[ ! -f "$tpl_path" ]] || [[ ! -s "$tpl_path" ]]; then
        echo "# $(basename "$tpl" .md | sed 's/-/ /g') — 模板" > "$tpl_path"
        echo "" >> "$tpl_path"
        echo "> 此文件由 bootstrap_system.sh 自动生成" >> "$tpl_path"
        echo "[bootstrap] ✅ 创建模板：$tpl"
    else
        echo "[bootstrap] ✅ 模板已存在：$tpl"
    fi
done

# 16. 验证
echo ""
echo "[bootstrap] 验证 runtime 文件..."
ALL_OK=true
for f in loop_state.json active_feature.json task_state.json run_metrics.json handoff.md progress.md failures.md lessons.md decisions.md last_stable_snapshot.json; do
    if [[ -f "$AUTODEV/runtime/$f" ]]; then
        echo "  ✅ $f"
    else
        echo "  ❌ $f（缺失）"
        ALL_OK=false
    fi
done
for f in global-intent.md global-constraints.md success-criteria.md; do
    if [[ -f "$AUTODEV/$f" ]]; then
        echo "  ✅ $f"
    else
        echo "  ❌ $f（缺失）"
        ALL_OK=false
    fi
done

if [[ "$ALL_OK" == "true" ]]; then
    echo ""
    echo "[bootstrap] ✅ 初始化完成（幂等）。"
    exit 0
fi

if [[ "$ALL_OK" != "true" ]]; then
    echo ""
    echo "[bootstrap] ❌ 初始化失败。"
    exit 1
fi
