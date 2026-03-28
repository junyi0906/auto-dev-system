# AGENTS.md — 无限自动开发系统运行手册

> 本文件是系统的唯一权威操作说明。每次执行关键动作前必须读取。
> 版本：v2.1（需求层正式加入，形成三段闭环前置治理 + 单主控执行）

---

## 一、系统架构总览

### 1.1 四层架构

系统分为四个独立的单元层：

```
┌─────────────────────────────────────────────┐
│              主人终审层                      │
│  （主人拥有最终裁决权：批准/ major/ minor）   │
├─────────────────────────────────────────────┤
│  需求层（3~5轮闭环）│  方案层（9轮闭环）  │
│  Requirement Interviewer │  Plan Generator   │
│  Skill Router            │  Plan Eval-Spec  │
│  Auto Searcher          │  Plan Evaluator   │
│  Requirement Synthesizer│                   │
│  Requirement Evaluator  │                   │
├─────────────────────────────────────────────┤
│  任务池层（3轮闭环）│  执行层（单主控串行） │
│  Task-Pool Generator   │  pick_next_task   │
│  Task-Pool Eval-Spec   │  execute_one_task │
│  TP Evaluator          │  verify            │
└─────────────────────────────────────────────┘
```

### 1.2 三段闭环前置治理

**需求层闭环（3~5轮）：**
```
raw_request_registered
    ↓
requirement_interview_round_1（单问题访谈）
    ↓
requirement_gap_analysis
    ↓
(skill_invocation / search_enrichment if needed)
    ↓
requirement_draft_generated
    ↓
requirement_eval_round_1（需求评估）
    ↓
requirement_eval_round_2（需求评估）
    ↓
requirement_spec_owner_review（主人审查需求文档）
    ↓
requirement_spec_frozen（冻结需求文档）
    ↓
frozen_requirement_owner_approved（主人批准冻结需求）
    ↓
plan_layer_enabled → 进入方案层
```

### 1.3 双闭环概览

**方案层闭环（9轮）：**
```
plan_eval_spec_generated
    ↓
plan_eval_spec_owner_review（主人确认）
    ↓
plan_eval_spec_frozen（冻结）
    ↓
plan_eval_round_1 ～ plan_eval_round_8（评估→重写×8）
    ↓
plan_final_review_round_9（终审）
    ↓
plan_owner_review（主人终审）
    ↓
plan_owner_approved → 进入任务池层
```

**任务池层闭环（3轮）：**
```
taskpool_eval_spec_generated
    ↓
taskpool_eval_spec_owner_review（主人确认）
    ↓
taskpool_eval_spec_frozen（冻结）
    ↓
taskpool_eval_round_1 ～ taskpool_eval_round_2（评估→重写×2）
    ↓
taskpool_final_review_round_3（终审）
    ↓
taskpool_owner_review（主人终审）
    ↓
taskpool_owner_approved → 进入执行层
```

---

## 二、治理层读取顺序（每次必读）

> 核心规则文件优先于记忆型文件。状态文件优先于历史记录。

### 第一梯队：治理层（每次必读）

| 优先级 | 文件 | 职责 |
|--------|------|------|
| P1 | `.autodev/constitution.md` | 系统不可变原则（12条核心原则 + 15条禁止事项） |
| P1 | `.autodev/gates-master.md` | 门禁规则（G1-G33，v2.1 统一编号） |
| P1 | `.autodev/global-intent.md` | 全局目标（三段闭环前置治理架构） |
| P1 | `.autodev/global-constraints.md` | 全局约束（11条硬约束） |
| P1 | `.autodev/success-criteria.md` | 成功标准 |
| P1 | `.autodev/state-machine.md` | 完整状态机定义（v2.1 含需求层） |

### 第二梯队：需求层运行时状态（v2.1 新增）

| 优先级 | 文件 | 职责 |
|--------|------|------|
| P2 | `.autodev/runtime/raw_request.json` | 原始需求状态 |
| P2 | `.autodev/runtime/requirement_state.json` | 需求层状态 |
| P2 | `.autodev/runtime/requirement_interview_state.json` | 访谈状态 |
| P2 | `.autodev/runtime/requirement_evidence_index.json` | 证据索引 |
| P2 | `.autodev/runtime/requirement_assumptions.json` | 假设记录 |
| P2 | `.autodev/runtime/requirement_open_questions.json` | 开放问题 |
| P2 | `.autodev/runtime/requirement_eval_round_state.json` | 需求评估状态 |
| P2 | `.autodev/runtime/requirement_freeze_state.json` | 冻结状态 |
| P2 | `.autodev/runtime/owner_requirement_review.json` | 主人需求审查 |

### 第三梯队：方案层/任务池层运行时状态

| 优先级 | 文件 | 职责 |
|--------|------|------|
| P2 | `.autodev/runtime/feature_state.json` | 当前 feature 所处阶段 |
| P2 | `.autodev/runtime/plan_eval_config.json` | 方案层评估配置 |
| P2 | `.autodev/runtime/taskpool_eval_config.json` | 任务池层评估配置 |
| P2 | `.autodev/runtime/loop_state.json` | 当前循环状态 |
| P2 | `.autodev/runtime/task_state.json` | 任务队列（单一事实源） |
| P2 | `.autodev/runtime/handoff.md` | 上次交接摘要 |

### 第四梯队：活跃 Feature 规格

| 优先级 | 文件 | 职责 |
|--------|------|------|
| P3 | `requirements/frozen_requirement_spec.md` | 冻结需求文档（方案层唯一正式输入） |
| P3 | `specs/<feature_id>/spec.md` | 功能规格 |
| P3 | `specs/<feature_id>/plan_eval_spec.md` | 方案评估标准（冻结版） |
| P3 | `specs/<feature_id>/final_plan.md` | 最终方案（主人已批准） |
| P3 | `specs/<feature_id>/taskpool_eval_spec.md` | 任务池评估标准（冻结版） |
| P3 | `specs/<feature_id>/final_taskpool.md` | 最终任务池（主人已批准） |
| P3 | `specs/<feature_id>/tasks.md` | 任务定义 |

---

## 三、门禁规则速查（G1-G33）

### 系统级门禁

| 门禁 | 条件 | 阻塞动作 |
|------|------|---------|
| G1 | constitution 不存在 | 不得创建正式 spec |
| G2 | spec 未通过 checklist | 不得进入规划 |

### 需求层门禁（v2.1 新增）

| 门禁 | 条件 | 阻塞动作 |
|------|------|---------|
| G24 | raw_request 不存在 | 不得进入需求层 |
| G25 | 访谈违反单问题模式 | 不得继续访谈 |
| G26 | P1 字段缺口未关闭 | 不得生成 requirement_spec |
| G27 | 需要 skill 但未执行 | 不得冻结需求 |
| G28 | 需要搜索但未执行 | 不得冻结需求 |
| G29 | requirement_spec.md 不存在 | 不得提交主人审查 |
| G30 | 需求评估未完成 | 不得提交主人审查 |
| G31 | 需求文档未经主人确认 | 不得冻结需求 |
| G32 | 冻结需求未经主人批准 | 不得进入方案层 |
| G33 | frozen_requirement_spec 不存在/未冻结/未获批 | 不得启动 Plan Generator |

### 方案层门禁

| 门禁 | 条件 | 阻塞动作 |
|------|------|---------|
| G3 | plan 未完成 constitution_check | 不得进入方案候选 |
| G4 | 方案评估标准未生成 | 不得进入方案评估 |
| G5 | 方案评估标准未经主人确认 | 不得冻结 |
| G6 | 方案评估标准未冻结 | 不得进入第1轮评估 |
| G7 | 方案前8轮跳轮 | 不得进入下一轮 |
| G8 | 方案前8轮未全部完成 | 不得进入第9轮终审 |
| G9 | 方案第9轮未通过 | 不得提交主人终审 |
| G10 | 主人未批准最终方案 | 不得生成任务池 |

### 任务池层门禁

| 门禁 | 条件 | 阻塞动作 |
|------|------|---------|
| G11 | 任务池评估标准未生成 | 不得进入任务池评估 |
| G12 | 任务池评估标准未经主人确认 | 不得冻结 |
| G13 | 任务池评估标准未冻结 | 不得进入第1轮评估 |
| G14 | 任务池前2轮跳轮 | 不得进入第3轮终审 |
| G15 | 任务池前2轮未全部完成 | 不得进入第3轮终审 |
| G16 | 任务池第3轮未通过 | 不得提交主人确认 |
| G17 | 主人未批准最终任务池 | 不得进入执行 |

### 执行层/基础设施门禁

| 门禁 | 条件 | 阻塞动作 |
|------|------|---------|
| G18 | 任务无 verification_method | 不得开始执行 |
| G19 | 验证未通过 | 不得标记 verified/done |
| G20 | 发现伪完成 | 必须打回 failed |
| G21 | 规格变更后 | 必须 refresh_task_graph |
| G22 | 任何失败 | 必须先 snapshot 再诊断 |
| G23 | 任何中断前 | 必须 write_handoff |

---

## 四、完整脚本入口清单

### A. 需求层脚本（v2.1 新增，共11个）

| 场景 | 命令 |
|------|------|
| 登记原始需求 | `bash scripts/register_raw_request.sh <feature_id> <raw_request_text>` |
| 执行单问题访谈 | `bash scripts/run_requirement_interview_round.sh <feature_id> [round_no]` |
| 运行缺口分析 | `bash scripts/run_requirement_gap_analysis.sh <feature_id>` |
| 调用 skill | `bash scripts/invoke_requirement_skill.sh <feature_id> [skill_name]` |
| 执行搜索 | `bash scripts/run_requirement_search.sh <feature_id> [search_type]` |
| 生成需求文档 | `bash scripts/generate_requirement_spec.sh <feature_id>` |
| 运行需求评估 | `bash scripts/run_requirement_eval_round.sh <feature_id> [round_no]` |
| **最终验证** | `bash scripts/run_requirement_final_validation.sh <feature_id>` |
| 提交需求文档审查 | `bash scripts/submit_requirement_spec_for_owner_review.sh <feature_id>` |
| 冻结需求文档 | `bash scripts/freeze_requirement_spec.sh <feature_id>` |
| 提交冻结批准 | `bash scripts/submit_frozen_requirement_for_owner_review.sh <feature_id>` |

### B. 方案层脚本

| 场景 | 命令 |
|------|------|
| 生成方案候选 | `bash scripts/generate_plan_candidate.sh <feature_id>` |
| 生成方案评估标准 | `bash scripts/generate_plan_eval_spec.sh <feature_id>` |
| 提交方案评估标准审查 | `bash scripts/submit_plan_eval_spec_for_owner_review.sh <feature_id>` |
| 冻结方案评估标准 | `bash scripts/freeze_plan_eval_spec.sh <feature_id>` |
| 运行方案评估轮次 | `bash scripts/run_plan_eval_round.sh <feature_id> <round_no>` |
| 运行方案终审（第9轮） | `bash scripts/run_plan_final_review.sh <feature_id>` |
| 提交最终方案终审 | `bash scripts/submit_final_plan_for_owner_review.sh <feature_id>` |

### C. 任务池层脚本

| 场景 | 命令 |
|------|------|
| 生成任务池候选 | `bash scripts/generate_taskpool_candidate.sh <feature_id>` |
| 生成任务池评估标准 | `bash scripts/generate_taskpool_eval_spec.sh <feature_id>` |
| 提交任务池评估标准审查 | `bash scripts/submit_taskpool_eval_spec_for_owner_review.sh <feature_id>` |
| 冻结任务池评估标准 | `bash scripts/freeze_taskpool_eval_spec.sh <feature_id>` |
| 运行任务池评估轮次 | `bash scripts/run_taskpool_eval_round.sh <feature_id> <round_no>` |
| 运行任务池终审（第3轮） | `bash scripts/run_taskpool_final_review.sh <feature_id>` |
| 提交最终任务池确认 | `bash scripts/submit_final_taskpool_for_owner_review.sh <feature_id>` |

### D. 执行层脚本

| 场景 | 命令 |
|------|------|
| 选择下一个任务 | `bash scripts/pick_next_task.sh` |
| 执行一个任务 | `bash scripts/execute_one_task.sh <task_id>` |
| 验证任务 | `bash scripts/verify.sh <task_id>` |
| 伪完成审计 | `bash scripts/audit_task_completion.sh` |
| 快照 | `bash scripts/snapshot.sh` |
| 恢复 | `bash scripts/recover.sh [snapshot_id]` |
| 交接摘要 | `bash scripts/write_handoff.sh` |
| 创建 feature 规格 | `bash scripts/create_feature_spec.sh <feature_id> <title>` |
| 规格检查 | `bash scripts/check_spec.sh <feature_id>` |
| 派生任务 | `bash scripts/derive_tasks.sh <feature_id>` |
| 刷新任务图 | `bash scripts/refresh_task_graph.sh <feature_id>` |

### E. 主人终审与回流

| 场景 | 命令 |
|------|------|
| 记录主人终审决定 | `bash scripts/record_owner_review_decision.sh <feature_id> <target>` |
| 主人反馈后重新进入闭环 | `bash scripts/reenter_after_owner_feedback.sh <feature_id> <target> <type>` |
| 判定主人修改类型 | `bash scripts/classify_owner_change.sh <feature_id> <target>` |

| 场景 | 命令 |
|------|------|
| 系统初始化 | `bash scripts/bootstrap_system.sh` |
| 选择下一个任务 | `bash scripts/pick_next_task.sh` |
| 执行一个任务 | `bash scripts/execute_one_task.sh <task_id>` |
| 验证 | `bash scripts/verify.sh <task_id>` |
| 伪完成审计 | `bash scripts/audit_task_completion.sh` |
| 快照 | `bash scripts/snapshot.sh` |
| 恢复（10文件覆盖） | `bash scripts/recover.sh [snapshot_id]` |
| 交接摘要 | `bash scripts/write_handoff.sh` |
| 创建 feature 规格 | `bash scripts/create_feature_spec.sh <feature_id> <title>` |
| 规格检查 | `bash scripts/check_spec.sh <feature_id>` |
| 派生任务 | `bash scripts/derive_tasks.sh <feature_id>` |
| 刷新任务图 | `bash scripts/refresh_task_graph.sh <feature_id>` |

### B. 方案层新增脚本

| 场景 | 命令 |
|------|------|
| 生成方案候选 | `bash scripts/generate_plan_candidate.sh <feature_id>` |
| 生成方案评估标准 | `bash scripts/generate_plan_eval_spec.sh <feature_id>` |
| 提交方案评估标准供主人审查 | `bash scripts/submit_plan_eval_spec_for_owner_review.sh <feature_id>` |
| 冻结方案评估标准 | `bash scripts/freeze_plan_eval_spec.sh <feature_id>` |
| 运行方案评估轮次 | `bash scripts/run_plan_eval_round.sh <feature_id> <round_no>` |
| 运行方案终审（第9轮） | `bash scripts/run_plan_final_review.sh <feature_id>` |
| 提交最终方案供主人终审 | `bash scripts/submit_final_plan_for_owner_review.sh <feature_id>` |

### C. 任务池层新增脚本

| 场景 | 命令 |
|------|------|
| 生成任务池候选 | `bash scripts/generate_taskpool_candidate.sh <feature_id>` |
| 生成任务池评估标准 | `bash scripts/generate_taskpool_eval_spec.sh <feature_id>` |
| 提交任务池评估标准供主人审查 | `bash scripts/submit_taskpool_eval_spec_for_owner_review.sh <feature_id>` |
| 冻结任务池评估标准 | `bash scripts/freeze_taskpool_eval_spec.sh <feature_id>` |
| 运行任务池评估轮次 | `bash scripts/run_taskpool_eval_round.sh <feature_id> <round_no>` |
| 运行任务池终审（第3轮） | `bash scripts/run_taskpool_final_review.sh <feature_id>` |
| 提交最终任务池供主人确认 | `bash scripts/submit_final_taskpool_for_owner_review.sh <feature_id>` |

### D. 主人终审与回流

| 场景 | 命令 |
|------|------|
| 记录主人终审决定 | `bash scripts/record_owner_review_decision.sh <feature_id> <target>` |
| 主人反馈后重新进入闭环 | `bash scripts/reenter_after_owner_feedback.sh <feature_id> <target> <type>` |
| 判定主人修改类型 | `bash scripts/classify_owner_change.sh <feature_id> <target>` |

---

## 五、方案层 9 轮闭环（Plan Layer）

方案层固定 9 轮，前 8 轮为"评估→生成器重写"闭环，第 9 轮为终审封版：

```
plan_eval_spec_frozen
    ↓
plan_eval_round_1（评估 → 问题清单 → 生成器重写）
    ↓
plan_eval_round_2（评估 → 问题清单 → 生成器重写）
    ↓
...（重复 1-8 轮）
    ↓
plan_eval_round_8（评估 → 问题清单 → 生成器重写）
    ↓
plan_final_review_round_9（终审，不再重写）
    ↓
plan_ready_for_owner
    ↓
plan_owner_review（主人终审）
    ↓
plan_owner_approved → 进入任务池层
```

**轮次规则：**
- 每轮评估必须输出问题清单
- 评估结果为 partial/fail 时，生成器必须重写
- 评估结果为 pass 时可直接进入下一轮
- 第 9 轮终审通过后不得再修改方案

---

## 六、任务池层 3 轮闭环（Task-Pool Layer）

任务池层固定 3 轮，前 2 轮为"评估→生成器重写"闭环，第 3 轮为终审封版：

```
taskpool_eval_spec_frozen
    ↓
taskpool_eval_round_1（评估 → 问题清单 → 生成器重写）
    ↓
taskpool_eval_round_2（评估 → 问题清单 → 生成器重写）
    ↓
taskpool_final_review_round_3（终审，不再重写）
    ↓
taskpool_ready_for_owner
    ↓
taskpool_owner_review（主人终审）
    ↓
taskpool_owner_approved → 进入执行层
```

---

## 七、动态评估标准与冻结机制

**生成阶段：**
- Plan Eval-Spec Generator 为方案层生成评估标准
- Task-Pool Eval-Spec Generator 为任务池层生成评估标准
- 评估标准生成后必须提交主人审查

**冻结阶段：**
- 主人确认评估标准后，执行 freeze 脚本
- 冻结后的评估标准在本轮闭环中不得修改
- 评估器必须严格按冻结后的标准评估

**评估器记忆：**
- 评估器可读取前几轮评估记录、修改记录
- 评估器可追踪已发现问题、未解决问题
- 评估器可识别疑似回归问题

---

## 八、主人确认节点

主人必须在以下节点进行确认：

| 节点 | 文件 | 主人操作 |
|------|------|---------|
| plan_eval_spec_owner_review | plan_eval_spec.md | 批准/要求修改 |
| plan_owner_review | final_plan.md | 批准/major/minor |
| taskpool_eval_spec_owner_review | taskpool_eval_spec.md | 批准/要求修改 |
| taskpool_owner_review | final_taskpool.md | 批准/major/minor |

**主人决定格式：**
- `approved` → 进入下一阶段
- `major_revision` → 重走完整闭环
- `minor_revision` → 最小复核
- `rejected` → 废弃

---

## 九、回流机制（Major/Minor）

**Major 回流（重走完整闭环）：**
- 主人判定为 major 修改时触发
- 方案层 major：重走完整 9 轮闭环
- 任务池层 major：重走完整 3 轮闭环
- 执行 reenter_after_owner_feedback.sh 选择重走范围

**Minor 回流（最小复核）：**
- 主人判定为 minor 修改时触发
- 仅对修改点进行最小必要复核
- 不重新走完整评估闭环
- 系统记录主人意见，生成器响应后进入下一阶段

---

## 十、执行循环（Execution Loop）

执行循环仅在方案层和任务池层全部通过后生效：

```
pick_next_task
    ↓
execute_one_task <task_id>
    ↓
verify <task_id>
    ↓
audit_task_completion
    ↓
snapshot（失败时必须）
    ↓
write_handoff
    ↓
pick_next_task（继续循环）
```

**执行铁律：**
- 每轮只推进一个任务
- 必须先 pick_next_task 才能 execute
- 必须有 verification_method 才能执行
- 必须验证才能标记 done
- 失败必须先快照再诊断
- 中断必须写 handoff

---

## 十一、快照与恢复

**快照时机：**
- 任何失败之前必须先 snapshot
- 定期（建议每小时）创建快照
- 关键节点（进入新阶段）前创建快照

**恢复流程：**
```bash
bash scripts/recover.sh
# 或指定快照
bash scripts/recover.sh <snapshot_id>
```

**恢复文件覆盖（10个运行时JSON）：**
- loop_state.json
- task_state.json
- active_feature.json
- plan_issue_ledger.json
- taskpool_issue_ledger.json
- plan_eval_round_state.json
- taskpool_eval_round_state.json
- plan_eval_config.json
- taskpool_eval_config.json
- owner_review_decision.json

> 恢复前自动备份，执行 `bash scripts/recover.sh [snapshot_id]`

---

## 十二、中断与 Handoff

**必须写 handoff 的时机：**
- 每次任务执行完毕（无论成功/失败）
- 每次评估轮次完成
- 每次主人终审节点
- 主动中断前
- 系统异常时

**handoff 内容：**
- 当前 feature 和状态
- 已完成/未完成任务
- 当前轮次和问题
- 下一步动作
- 恢复入口

---

## 十三、失败与伪完成审计

**伪完成审计（每轮必跑）：**
```bash
bash scripts/audit_task_completion.sh
```

**审计检查项：**
- done 任务的 target_files 是否真实修改
- done 任务的 evidence_path 是否存在
- 有无 phantom completion（声称完成但无实现）

**伪完成处理：**
1. 打回 failed
2. 写入 failures.md
3. 记录问题描述和修复建议
4. 不得在下一轮继续执行该任务

---

## 十四、主人终审节点

主人必须在以下节点进行终审：

| 节点 | 文件 | 主人操作 |
|------|------|---------|
| plan_eval_spec_owner_review | plan_eval_spec.md | 批准/要求修改 |
| plan_owner_review | final_plan.md | 批准/major/minor |
| taskpool_eval_spec_owner_review | taskpool_eval_spec.md | 批准/要求修改 |
| taskpool_owner_review | final_taskpool.md | 批准/major/minor |

**主人决定格式：**
- `approved` → 进入下一阶段
- `major_revision` → 重走完整闭环
- `minor_revision` → 最小复核
- `rejected` → 废弃

---

## 十五、新增运行时文件清单

| 文件 | 职责 |
|------|------|
| `runtime/feature_state.json` | Feature 全局状态（单一事实源） |
| `runtime/plan_eval_config.json` | 方案层评估配置 |
| `runtime/taskpool_eval_config.json` | 任务池层评估配置 |
| `runtime/owner_review_decision.json` | 主人终审决定记录 |
| `runtime/owner_plan_evalspec_review.json` | 主人方案评估标准终审 |
| `runtime/owner_taskpool_evalspec_review.json` | 主人任务池评估标准终审 |
| `runtime/plan_issue_ledger.json` | 方案层问题分类账 |
| `runtime/taskpool_issue_ledger.json` | 任务池层问题分类账 |
| `runtime/plan_eval_round_state.json` | 方案层轮次状态 |
| `runtime/taskpool_eval_round_state.json` | 任务池层轮次状态 |

---

## 十六、禁止事项

- ❌ 不读 AGENTS.md / constitution.md / gates.md 直接执行
- ❌ 跳过 pick_next_task 直接编码
- ❌ 没有 verification_method 就执行
- ❌ 没有 evidence 就标记 done
- ❌ 不写 handoff 就中断
- ❌ 规格变更后继续执行旧任务队列
- ❌ placeholder / 空目录 / 伪测试 / 伪造通过
- ❌ 多主控并行推进（单主控）
- ❌ 评估器修改方案或任务池
- ❌ 评估标准在冻结后漂移
- ❌ 跳过主人终审进入下一阶段
- ❌ 方案层跳轮（绕过 1-8 轮直接终审）
- ❌ 任务池层跳轮（绕过 1-2 轮直接终审）

---

*本文件为 agent 操作手册，每次执行关键动作前必须读取。*
