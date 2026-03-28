# GATES_MASTER.md — 全系统门禁总表

> 版本：v2.1（统一编号）
> 本文件为全系统门禁规则的唯一权威来源。

---

## 一、门禁编号总览

| 编号 | 门禁 | 所属层 | 触发条件 | 阻塞动作 |
|------|------|--------|---------|---------|
| G1 | constitution_exists | 系统 | constitution.md 不存在 | 不得创建正式 spec |
| G2 | spec_checklist_passed | 系统 | spec 未通过 checklist | 不得进入规划 |
| G3 | plan_constitution_check | 方案层 | plan 未完成 constitution_check | 不得进入方案候选 |
| G4 | plan_eval_spec_generated | 方案层 | 方案评估标准未生成 | 不得进入方案评估 |
| G5 | plan_eval_spec_owner_reviewed | 方案层 | 方案评估标准未经主人确认 | 不得冻结评估标准 |
| G6 | plan_eval_spec_frozen | 方案层 | 方案评估标准未冻结 | 不得进入第1轮方案评估 |
| G7 | plan_round_not_skipped | 方案层 | 方案前8轮跳轮 | 不得进入下一轮或终审 |
| G8 | plan_rounds_1_8_complete | 方案层 | 方案前8轮未全部完成 | 不得进入第9轮终审 |
| G9 | plan_final_review_passed | 方案层 | 第9轮终审未通过 | 不得提交主人终审 |
| G10 | plan_owner_approved | 方案层 | 主人未批准最终方案 | 不得生成正式任务池 |
| G11 | taskpool_eval_spec_generated | 任务池层 | 任务池评估标准未生成 | 不得进入任务池评估 |
| G12 | taskpool_eval_spec_owner_reviewed | 任务池层 | 任务池评估标准未经主人确认 | 不得冻结评估标准 |
| G13 | taskpool_eval_spec_frozen | 任务池层 | 任务池评估标准未冻结 | 不得进入第1轮任务池评估 |
| G14 | taskpool_round_not_skipped | 任务池层 | 任务池前2轮跳轮 | 不得进入第3轮终审 |
| G15 | taskpool_rounds_1_2_complete | 任务池层 | 任务池前2轮未全部完成 | 不得进入第3轮终审 |
| G16 | taskpool_final_review_passed | 任务池层 | 第3轮终审未通过 | 不得提交主人确认 |
| G17 | taskpool_owner_approved | 任务池层 | 主人未批准最终任务池 | 不得进入执行 |
| G18 | verification_method_exists | 执行层 | 任务无 verification_method | 不得开始执行 |
| G19 | verify_passed | 执行层 | 验证未通过 | 不得标记 verified/done |
| G20 | no_phantom_detected | 执行层 | 发现伪完成 | 必须打回 failed |
| G21 | spec_changed_refresh_task_graph | 系统 | 规格变更后 | 必须 refresh_task_graph |
| G22 | failure_snapshot_first | 系统 | 任何失败 | 必须先 snapshot 再诊断 |
| G23 | interrupt_write_handoff | 系统 | 任何中断前 | 必须 write_handoff |
| G24 | raw_request_registered | 需求层 | raw_request 不存在 | 不得进入需求层 |
| G25 | interview_protocol_breach | 需求层 | 访谈违反单问题模式 | 不得继续访谈 |
| G26 | critical_gap_filled | 需求层 | 高优先级需求缺口未关闭 | 不得生成 requirement_spec |
| G27 | required_skill_invoked | 需求层 | 需要 skill 但未执行 | 不得冻结需求 |
| G28 | required_search_done | 需求层 | 需要搜索但未执行 | 不得冻结需求 |
| G29 | requirement_spec_generated | 需求层 | requirement_spec.md 不存在 | 不得提交主人审查 |
| G30 | requirement_eval_complete | 需求层 | 需求评估未完成 | 不得提交主人审查 |
| G31 | requirement_spec_owner_reviewed | 需求层 | 需求文档未经主人确认 | 不得冻结需求 |
| G32 | frozen_requirement_approved | 需求层 | 冻结需求未经主人批准 | 不得进入方案层 |
| G33 | frozen_requirement_valid | 需求→方案 | frozen_requirement_spec.md 不存在/未冻结/未获批 | 不得启动 Plan Generator |

---

## 二、门禁分层详情

### 系统级门禁（G1~G2）

| # | 门禁 | 触发条件 | 阻塞动作 | 放行动作 |
|---|------|---------|---------|---------|
| G1 | constitution_exists | constitution.md 不存在 | 不得创建正式 spec | 创建 constitution.md |
| G2 | spec_checklist_passed | spec 未通过 checklist | 不得进入规划 | 修改 spec 直至通过 |

### 需求层门禁（G24~G33）

| # | 门禁 | 触发条件 | 阻塞动作 | 放行动作 |
|---|------|---------|---------|---------|
| G24 | raw_request_registered | raw_request.json 不存在 | 不得进入需求层 | register_raw_request.sh |
| G25 | interview_protocol_breach | 访谈违反单问题模式 | 不得继续访谈 | 修正访谈记录 |
| G26 | critical_gap_filled | P1 字段缺口未关闭 | 不得生成 requirement_spec | 完成关键缺口访谈 |
| G27 | required_skill_invoked | 需要 skill 但未执行 | 不得冻结需求 | invoke_requirement_skill.sh |
| G28 | required_search_done | 需要搜索但未执行 | 不得冻结需求 | run_requirement_search.sh |
| G29 | requirement_spec_generated | requirement_spec.md 不存在 | 不得提交主人审查 | generate_requirement_spec.sh |
| G30 | requirement_eval_complete | 需求评估未完成 | 不得提交主人审查 | 完成需求评估 |
| G31 | requirement_spec_owner_reviewed | 需求文档未经主人确认 | 不得冻结需求 | 主人审查通过 |
| G32 | frozen_requirement_approved | 冻结需求未经主人批准 | 不得进入方案层 | 主人批准 |
| G33 | frozen_requirement_valid | frozen_requirement_spec 不存在/未冻结/未获批 | 不得启动 Plan Generator | 完成需求层闭环 |

### 方案层门禁（G3~G10）

| # | 门禁 | 触发条件 | 阻塞动作 | 放行动作 |
|---|------|---------|---------|---------|
| G3 | plan_constitution_check | plan 未完成 constitution_check | 不得进入方案候选 | 完成 constitution_check |
| G4 | plan_eval_spec_generated | 方案评估标准未生成 | 不得进入方案评估 | generate_plan_eval_spec.sh |
| G5 | plan_eval_spec_owner_reviewed | 方案评估标准未经主人确认 | 不得冻结评估标准 | 主人审查通过 |
| G6 | plan_eval_spec_frozen | 方案评估标准未冻结 | 不得进入第1轮方案评估 | freeze_plan_eval_spec.sh |
| G7 | plan_round_not_skipped | 方案前8轮跳轮 | 不得进入下一轮或终审 | 完成本轮 |
| G8 | plan_rounds_1_8_complete | 方案前8轮未全部完成 | 不得进入第9轮终审 | 完成第8轮 |
| G9 | plan_final_review_passed | 第9轮终审未通过 | 不得提交主人终审 | 终审通过 |
| G10 | plan_owner_approved | 主人未批准最终方案 | 不得生成正式任务池 | 主人批准 |

### 任务池层门禁（G11~G17）

| # | 门禁 | 触发条件 | 阻塞动作 | 放行动作 |
|---|------|---------|---------|---------|
| G11 | taskpool_eval_spec_generated | 任务池评估标准未生成 | 不得进入任务池评估 | generate_taskpool_eval_spec.sh |
| G12 | taskpool_eval_spec_owner_reviewed | 任务池评估标准未经主人确认 | 不得冻结评估标准 | 主人审查通过 |
| G13 | taskpool_eval_spec_frozen | 任务池评估标准未冻结 | 不得进入第1轮任务池评估 | freeze_taskpool_eval_spec.sh |
| G14 | taskpool_round_not_skipped | 任务池前2轮跳轮 | 不得进入第3轮终审 | 完成本轮 |
| G15 | taskpool_rounds_1_2_complete | 任务池前2轮未全部完成 | 不得进入第3轮终审 | 完成第2轮 |
| G16 | taskpool_final_review_passed | 第3轮终审未通过 | 不得提交主人确认 | 终审通过 |
| G17 | taskpool_owner_approved | 主人未批准最终任务池 | 不得进入执行 | 主人批准 |

### 执行层门禁（G18~G20）

| # | 门禁 | 触发条件 | 阻塞动作 | 放行动作 |
|---|------|---------|---------|---------|
| G18 | verification_method_exists | 任务无 verification_method | 不得开始执行 | 添加 verification_method |
| G19 | verify_passed | 验证未通过 | 不得标记 verified/done | 修改实现直至验证通过 |
| G20 | no_phantom_detected | 发现伪完成 | 必须打回 failed | 重新实现 |

### 基础设施门禁（G21~G23）

| # | 门禁 | 触发条件 | 阻塞动作 | 放行动作 |
|---|------|---------|---------|---------|
| G21 | spec_changed_refresh_task_graph | 规格变更后 | 必须 refresh_task_graph | 执行 refresh_task_graph.sh |
| G22 | failure_snapshot_first | 任何失败 | 必须先 snapshot 再诊断 | 执行 snapshot.sh |
| G23 | interrupt_write_handoff | 任何中断前 | 必须 write_handoff | 执行 write_handoff.sh |

---

## 三、门禁检查调用规范

每个脚本必须按以下格式检查门禁：

```bash
#!/bin/bash
source scripts/check_gate.sh

# 检查门禁
check_gate <feature_id> G<XX> || {
  echo "Gate G<XX> failed: <description>"
  exit 1
}
```

---

## 四、架构违规

### G33 违规（最严重）

当 Plan Generator 在没有有效 frozen_requirement_spec.md 的情况下启动：

1. **立即停止** Plan Generator
2. **记录** architecture_breach
3. **快照** 当前状态
4. **通知** 主人
5. **不得** 继续后续流程

---

*本文件为全系统门禁总表，每次执行关键脚本前必须检查相关门禁。*
