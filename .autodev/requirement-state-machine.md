# Requirement Layer State Machine — 需求层状态机

> 状态文件：`.autodev/runtime/requirement_state.json`（字段：`status`）
> 状态机覆盖 Requirement Layer 从 raw_request 到进入 Plan Layer 的完整生命周期。
> 版本：v2.1

---

## 一、需求层状态总览图

```
none
  ↓
raw_request_registered
  ↓
requirement_interview_round_1
  ↓
requirement_gap_analysis
  ↓
(skill_invocation / search_enrichment if needed)
  ↓
requirement_interview_round_2 (optional)
  ↓
requirement_interview_round_N (optional, until complete)
  ↓
requirement_draft_generated
  ↓
requirement_eval_round_1
  ↓
requirement_eval_round_2 (optional)
  ↓
requirement_final_validation
  ↓
waiting_owner_requirement_spec_review
  ↓
requirement_spec_owner_review
  ↓ ↓
requirement_spec_revise_requested  requirement_spec_approved
  ↓ (revision 回流)                  ↓
requirement_eval_round_N             ↓
(重走部分闭环)                      ↓
  ↓                                 ↓
requirement_spec_approved            ↓
  ↓                                 ↓
requirement_spec_frozen              ↓
  ↓                                 ↓
waiting_owner_frozen_requirement_approval
  ↓
frozen_requirement_owner_review
  ↓ ↓
frozen_requirement_revised  frozen_requirement_owner_approved
  ↓ (minor/major)                    ↓
requirement_spec_approved            ↓
(重走需求层)                        ↓
  ↓                                 ↓
plan_layer_enabled                   ↓
  ↓                                 ↓
(进入方案层)                        ↓
```

---

## 二、需求层状态详细说明

### 初始化阶段

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| none | 无活跃需求 | — | 收到原始需求 |
| raw_request_registered | 原始需求已登记 | register_raw_request.sh | 开始访谈 |

### 需求访谈阶段（单问题逐轮模式）

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| requirement_interview_round_1 | 第1轮访谈 | run_requirement_interview_round.sh | 第1轮完成 |
| requirement_gap_analysis | 缺口分析 | run_requirement_gap_analysis.sh | 分析完成 |
| requirement_interview_round_2 | 第2轮访谈（如需） | run_requirement_interview_round.sh | 第2轮完成 |
| requirement_interview_round_N | 第N轮访谈（直到完整） | run_requirement_interview_round.sh | 访谈完整 |

### 能力补充阶段

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| skill_invocation | Skill 调用 | invoke_requirement_skill.sh | Skill 执行完成 |
| search_enrichment | 搜索补充 | run_requirement_search.sh | 搜索完成 |

### 需求文档生成阶段

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| requirement_draft_generated | 需求草案已生成 | generate_requirement_spec.sh | 开始评估 |

### 需求评估阶段（2~3 轮）

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| requirement_eval_round_1 | 第1轮需求评估 | run_requirement_eval_round.sh | 评估完成 |
| requirement_eval_round_2 | 第2轮需求评估（如需） | run_requirement_eval_round.sh | 评估完成 |
| requirement_final_validation | 最终验证 | run_requirement_final_validation.sh | 验证通过 |

### 需求审查阶段

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| waiting_owner_requirement_spec_review | **强制停机等待主人审查** | submit_requirement_spec_for_owner_review.sh | **系统停机** |
| requirement_spec_owner_review | 需求文档主人审查中 | — | 主人做出决定 |
| requirement_spec_revise_requested | 主人要求修改需求 | — | 重走部分闭环 |
| requirement_spec_approved | 主人批准需求文档 | — | 冻结需求 |

### 需求冻结阶段

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| requirement_spec_frozen | 需求文档已冻结 | freeze_requirement_spec.sh | 等待最终批准 |
| waiting_owner_frozen_requirement_approval | **强制停机等待主人批准** | submit_frozen_requirement_for_owner_review.sh | **系统停机** |
| frozen_requirement_owner_review | 冻结需求主人审查中 | — | 主人做出决定 |
| frozen_requirement_revised | 主人要求修改冻结需求 | — | 重走需求层 |
| frozen_requirement_owner_approved | 主人批准冻结需求 | record_owner_decision.sh | 进入方案层 |

### 进入下一层

| 状态 | 说明 | 入口动作 | 出口条件 |
|------|------|---------|---------|
| plan_layer_enabled | 方案层已启动 | — | Plan Generator 启动 |

---

## 三、单问题访谈状态子流程

```
requirement_interview_round_N_started
  ↓
single_question_generated
  ↓
await_answer
  ↓
answer_recorded
  ↓
answer_structured
  ↓
gap_recomputed
  ↓
(next_action_decision)
  ├── skill_needed → skill_invocation
  ├── search_needed → search_enrichment
  └── next_question_ready → requirement_interview_round_N+1
```

---

## 四、需求评估状态子流程

```
requirement_eval_round_N_started
  ↓
eval_executed
  ↓
issues_identified
  ├── issues_exist → requirement_spec_revise_requested
  └── no_issues → requirement_eval_round_N+1_or_final_validation
```

---

## 五、主人决策与回流

### 需求文档审查（requirement_spec_owner_review）

| 决策 | 含义 | 回流目标 |
|------|------|---------|
| approved | 需求文档通过 | 进入冻结 |
| revision | 需要修改 | 重跑指定轮次 |

### 冻结需求批准（frozen_requirement_owner_approved）

| 决策 | 含义 | 回流目标 |
|------|------|---------|
| approved | 冻结需求通过 | 进入方案层 |
| minor | 小幅修改 | 解冻 → 修改 → 重新冻结 |
| major | 重大修改 | 回到需求访谈阶段 |

---

## 六、非法状态转换（必须阻塞）

以下转换是**非法**的，系统必须阻止：

1. `none` → `requirement_interview_round_*`（未登记 raw_request）
2. `requirement_interview_round_*` → `requirement_draft_generated`（未完成缺口分析）
3. `requirement_draft_generated` → `requirement_spec_frozen`（未经过评估和主人审查）
4. `requirement_spec_frozen` → `plan_layer_enabled`（未经过主人最终批准）
5. 任何状态 → `plan_layer_enabled`（跳过需求层）
6. `requirement_spec_*` → `plan_layer_enabled`（跳过冻结阶段）

---

## 七、状态转换规则

1. **不得跳状态**：必须按顺序经历每个状态
2. **不得倒退**：已通过的状态不得退回（除 revision 相关状态）
3. **门禁保护**：每个出口必须满足对应门禁条件
4. **主人决定**：owner_approved 类状态只能由主人触发
5. **文件驱动**：所有状态转换必须写入 requirement_state.json

---

## 八、与 Feature State 的对应关系

Requirement Layer 状态更新时，同步更新 feature_state.json：

| Requirement Layer 状态 | Feature State |
|----------------------|---------------|
| raw_request_registered | requirement_registered |
| requirement_interview_round_* | requirement_interviewing |
| requirement_draft_generated | requirement_drafting |
| requirement_eval_round_* | requirement_evaluating |
| waiting_owner_requirement_spec_review | waiting_owner_requirement_spec_review |
| requirement_spec_frozen | requirement_frozen |
| frozen_requirement_owner_approved | requirement_approved |
| plan_layer_enabled | plan_candidate_created |

---

*本文件为需求层状态机，每次需求层状态转换前必须读取。*
