# Feature State Machine — 完整状态机定义

> 状态文件：`.autodev/runtime/feature_state.json`（字段：`status`）
> 状态机覆盖 Feature 从创建到归档的完整生命周期。

---

## 状态总览图

```
none
  ↓
draft
  ↓
clarified
  ↓
checked
  ↓
plan_candidate_created
  ↓
plan_eval_spec_generated
  ↓
waiting_owner_plan_evalspec_review
  ↓
plan_eval_spec_owner_review
  ↓
plan_eval_spec_frozen
  ↓
plan_eval_round_1
  ↓ plan_eval_round_2
  ↓ plan_eval_round_3
  ↓ plan_eval_round_4
  ↓ plan_eval_round_5
  ↓ plan_eval_round_6
  ↓ plan_eval_round_7
  ↓ plan_eval_round_8
  ↓
plan_final_review_round_9
  ↓
waiting_owner_final_plan_review
  ↓
plan_ready_for_owner
  ↓
plan_owner_review
  ↓ ↓
plan_owner_revise_requested  plan_owner_approved
  ↓ (major/minor 回流)          ↓
plan_eval_round_N             ↓
(重走部分闭环)                 ↓
  ↓                           ↓
plan_ready_for_owner          ↓
  ↓                           ↓
plan_owner_approved           ↓
  ↓                           ↓
taskpool_candidate_created    (进入任务池)
  ↓
taskpool_eval_spec_generated
  ↓
waiting_owner_taskpool_evalspec_review
  ↓
taskpool_eval_spec_owner_review
  ↓
taskpool_eval_spec_frozen
  ↓
taskpool_eval_round_1
  ↓
taskpool_eval_round_2
  ↓
taskpool_final_review_round_3
  ↓
waiting_owner_final_taskpool_review
  ↓
taskpool_ready_for_owner
  ↓
taskpool_owner_review
  ↓ ↓
taskpool_owner_revise_requested  taskpool_owner_approved
  ↓ (major/minor 回流)             ↓
taskpool_eval_round_N             ↓
(重走部分闭环)                     ↓
  ↓                               ↓
taskpool_ready_for_owner          ↓
  ↓                               ↓
taskpool_owner_approved           ↓
  ↓                               ↓
executing
  ↓
verified
  ↓
archived

--- 异常状态 ---
blocked
failed
superseded
```

---

## 状态详细说明

### 初始化阶段

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| none | 系统无活跃 feature | bootstrap / archive 后 | 创建新 feature |
| draft | feature 已创建，规格初稿 | create_feature_spec.sh | 开始澄清 |

### 澄清与检查阶段

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| clarified | 需求已澄清 | clarify_spec.sh | 通过 checklist 检查 |
| checked | 规格检查通过 | check_spec.sh | 进入规划 |

### 方案层闭环（9轮）

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| plan_candidate_created | 方案候选已生成 | generate_plan_candidate.sh | 开始生成评估标准 |
| plan_eval_spec_generated | 方案评估标准已生成 | generate_plan_eval_spec.sh | 提交主人审查 |
| waiting_owner_plan_evalspec_review | **强制停机等待主人确认** | submit_plan_eval_spec_for_owner_review.sh | **系统停机，不得自动推进** |
| plan_eval_spec_owner_review | 方案评估标准待主人审查 | submit_plan_eval_spec_for_owner_review.sh | 主人确认 |
| plan_eval_spec_frozen | 方案评估标准已冻结 | freeze_plan_eval_spec.sh | 开始第1轮评估 |
| plan_eval_round_1~8 | 方案第N轮评估中 | run_plan_eval_round.sh | 完成评估或重写 |
| plan_final_review_round_9 | 方案终审（第9轮） | run_plan_final_review.sh | 终审通过 |
| waiting_owner_final_plan_review | **强制停机等待主人确认** | submit_final_plan_for_owner_review.sh | **系统停机，不得自动推进** |
| plan_ready_for_owner | 方案终审通过，待主人最终审查 | — | 主人开始审查 |
| plan_owner_review | 主人审查最终方案中 | — | 主人做出决定 |
| plan_owner_revise_requested | 主人要求修改方案 | — | 重走部分闭环 |
| plan_owner_approved | 主人批准最终方案 | record_owner_review_decision.sh | 进入任务池 |

### 任务池层闭环（3轮）

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| taskpool_candidate_created | 任务池候选已生成 | generate_taskpool_candidate.sh | 开始生成评估标准 |
| taskpool_eval_spec_generated | 任务池评估标准已生成 | generate_taskpool_eval_spec.sh | 提交主人审查 |
| waiting_owner_taskpool_evalspec_review | **强制停机等待主人确认** | submit_taskpool_eval_spec_for_owner_review.sh | **系统停机，不得自动推进** |
| taskpool_eval_spec_owner_review | 任务池评估标准待主人审查 | submit_taskpool_eval_spec_for_owner_review.sh | 主人确认 |
| taskpool_eval_spec_frozen | 任务池评估标准已冻结 | freeze_taskpool_eval_spec.sh | 开始第1轮评估 |
| taskpool_eval_round_1~2 | 任务池第N轮评估中 | run_taskpool_eval_round.sh | 完成评估或重写 |
| taskpool_final_review_round_3 | 任务池终审（第3轮） | run_taskpool_final_review.sh | 终审通过 |
| waiting_owner_final_taskpool_review | **强制停机等待主人确认** | submit_final_taskpool_for_owner_review.sh | **系统停机，不得自动推进** |
| taskpool_ready_for_owner | 任务池终审通过，待主人最终审查 | — | 主人开始审查 |
| taskpool_owner_review | 主人审查最终任务池中 | — | 主人做出决定 |
| taskpool_owner_revise_requested | 主人要求修改任务池 | — | 重走部分闭环 |
| taskpool_owner_approved | 主人批准最终任务池 | record_owner_review_decision.sh | 进入执行 |

### 执行阶段

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| executing | 任务执行中 | pick_next_task + execute_one_task | 所有任务 done/verified |
| verified | 所有任务验证通过 | verify.sh | 归档 |
| archived | feature 归档 | — | — |

### 异常状态

| 状态 | 说明 | 触发条件 | 恢复方式 |
|------|------|---------|---------|
| blocked | 任务阻塞 | 依赖未满足 / 门禁未通过 | 解除阻塞条件 |
| failed | 任务失败 | 执行错误 / 验证失败 | snapshot + 诊断 |
| superseded | 任务被取代 | 规格变更后刷新 | 标记 superseded |

---

## Task 状态机

```
todo → ready → in_progress → blocked → failed → verified → done
                        ↓
              （不得从 in_progress 直接跳 done）
```

---

## 状态转换规则

1. **不得跳状态**：必须按顺序经历每个状态
2. **不得倒退**：已通过的状态不得退回（除 plan_owner_revise_requested / taskpool_owner_revise_requested）
3. **门禁保护**：每个出口必须满足对应门禁条件
4. **主人决定**：owner_approved 类状态只能由主人触发
5. **文件驱动**：所有状态转换必须写入 feature_state.json
