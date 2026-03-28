# Gates.md — 门禁规则（23条）

> 所有门禁为刚性约束，违反即阻塞。系统不得绕过任何门禁。

---

## 治理门禁（系统级）

| # | 门禁 | 触发条件 | 阻塞动作 |
|---|------|---------|---------|
| G1 | constitution_check | 无 constitution.md | 不得创建正式 spec |
| G2 | spec_checklist | spec 未通过 checklist | 不得进入规划（plan） |
| G3 | constitution_plan_check | plan 未完成 constitution_check | 不得进入方案候选（plan_candidate） |

---

## 方案层门禁（Plan Layer）

| # | 门禁 | 触发条件 | 阻塞动作 |
|---|------|---------|---------|
| G4 | plan_eval_spec_missing | 方案评估标准未生成 | 不得进入方案评估（plan_eval_round_*） |
| G5 | plan_eval_spec_not_reviewed | 方案评估标准未经主人确认 | 不得冻结评估标准 |
| G6 | plan_eval_spec_not_frozen | 方案评估标准未冻结 | 不得进入第 1 轮方案评估 |
| G7 | plan_round_skip | 方案前 8 轮跳轮 | 不得进入下一轮或终审 |
| G8 | plan_round_9_incomplete | 方案前 8 轮未全部完成 | 不得进入第 9 轮终审 |
| G9 | plan_final_fail | 第 9 轮终审未通过 | 不得提交主人终审 |
| G10 | plan_not_approved | 主人未批准最终方案 | 不得生成正式任务池 |

---

## 任务池层门禁（Task-Pool Layer）

| # | 门禁 | 触发条件 | 阻塞动作 |
|---|------|---------|---------|
| G11 | taskpool_eval_spec_missing | 任务池评估标准未生成 | 不得进入任务池评估 |
| G12 | taskpool_eval_spec_not_reviewed | 任务池评估标准未经主人确认 | 不得冻结评估标准 |
| G13 | taskpool_eval_spec_not_frozen | 任务池评估标准未冻结 | 不得进入第 1 轮任务池评估 |
| G14 | taskpool_round_skip | 任务池前 2 轮跳轮 | 不得进入第 3 轮终审 |
| G15 | taskpool_round_3_incomplete | 任务池前 2 轮未全部完成 | 不得进入第 3 轮终审 |
| G16 | taskpool_final_fail | 第 3 轮终审未通过 | 不得提交主人确认 |
| G17 | taskpool_not_approved | 主人未批准最终任务池 | 不得进入执行 |

---

## 执行层门禁（Execution Layer）

| # | 门禁 | 触发条件 | 阻塞动作 |
|---|------|---------|---------|
| G18 | verification_method_missing | 任务无 verification_method | 不得开始执行 |
| G19 | verify_fail | 验证未通过 | 不得标记 verified/done |
| G20 | phantom_detected | 发现伪完成 | 必须打回 failed 并记录 failures.md |

---

## 基础设施门禁

| # | 门禁 | 触发条件 | 阻塞动作 |
|---|------|---------|---------|
| G21 | spec_changed | 规格变更后 | 必须 refresh_task_graph 并判断是否回流 |
| G22 | failure_no_snapshot | 任何失败 | 必须先 snapshot 再诊断 |
| G23 | interrupt_no_handoff | 任何中断前 | 必须 write_handoff，否则系统失败 |

---

## 门禁检查函数

每个脚本在关键节点必须调用门禁检查。门禁失败时应：
1. 拒绝执行并输出错误信息
2. 记录到当前 feature 的 issue_ledger
3. 报告当前状态和缺失条件

---

## 主人确认节点门禁（Anti-Fake 规则）

### G24: 未提交不得声称已确认

**规则**：未经以下全部步骤，不得写入任何 owner approved / rejected / revise_requested 决议：
1. 生成 review package（含 review_summary.md）
2. 系统状态更新为 waiting_owner_*
3. pending_owner_reviews.json 中写入待确认记录
4. 主人必须亲自查看文件并做出决定

**违反**：立即 failed → snapshot → failures.md → write_handoff

### G25: pending_owner_reviews 存在性检查

**规则**：任何 waiting_owner_* 状态前，必须先验证 pending_owner_reviews.json 中有对应记录。

**阻塞**：pending_owner_reviews.json 中无记录 → 拒绝执行。

### G26: owner_decision 与 target_file 对应检查

**规则**：写入 owner_review_decision.json 时，必须有对应的 pending_owner_reviews.json 记录。

**阻塞**：target_file 不存在于 pending 记录 → 拒绝写入。

### G27: 禁止 Test 冒充真实

**规则**：
- 禁止在非 test_mode 下写入任何 owner approved/rejected/revise_requested
- pending_owner_reviews.json 中每条记录必须标记 test_mode: true/false
- test_mode=true 时不得影响真实 feature 状态

**违反**：写入 failures.md，snapshot，回滚状态。

### G28: 回流节点检查

**规则**：主人 major/minor 回流时，必须指定具体回流目标（round 编号或节点名）。

**阻塞**：无回流节点指定 → 拒绝执行。

### G29: 主人确认文件不存在时禁止推进

**规则**：以下情况必须停在 waiting_owner_* 状态：
- pending_owner_reviews.json 中对应记录 status = pending
- 主人尚未做出决定

**阻塞**：继续调用后续脚本 → 报错退出。

---

## 主人确认节点一览

| 节点 | target_type | pending_owner_reviews 字段 | 必须先生成 |
|------|-------------|---------------------------|---------|
| plan_eval_spec | plan_evalspec | review_id | review package |
| final_plan | final_plan | review_id | review package |
| taskpool_eval_spec | taskpool_evalspec | review_id | review package |
| final_taskpool | final_taskpool | review_id | review package |

