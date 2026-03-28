# Requirement Layer Gates — 需求层门禁规则

> 所有门禁为刚性约束，违反即阻塞。系统不得绕过任何门禁。
> 版本：v2.1（新增需求层门禁 G-R1~G-R10）

---

## 一、需求层门禁（Requirement Layer）

| # | 门禁 | 触发条件 | 阻塞动作 | 放行动作 |
|---|------|---------|---------|---------|
| G-R1 | raw_request_not_registered | raw_request.json 不存在 | 不得进入需求层 | register_raw_request.sh |
| G-R2 | interview_protocol_breach | 访谈违反单问题模式 | 记录 breach，不得继续访谈 | 修正访谈记录 |
| G-R3 | critical_gap_unfilled | 高优先级需求缺口未关闭 | 不得生成 requirement_spec | 完成关键缺口访谈 |
| G-R4 | skill_needed_but_not_invoked | 需要 skill 但未执行 | 不得冻结需求 | 调用对应 skill |
| G-R5 | search_needed_but_not_done | 需要搜索但未执行 | 不得冻结需求 | 完成搜索 |
| G-R6 | requirement_spec_not_generated | requirement_spec.md 不存在 | 不得提交主人审查 | generate_requirement_spec.sh |
| G-R7 | requirement_eval_incomplete | 需求评估未完成 | 不得提交主人审查 | 完成需求评估 |
| G-R8 | requirement_spec_not_reviewed | 需求文档未经主人确认 | 不得冻结需求 | 主人审查通过 |
| G-R9 | frozen_requirement_not_approved | 冻结需求未经主人最终批准 | 不得进入方案层 | 主人最终批准 |
| G-R10 | plan_started_without_frozen_req | 启动 Plan Generator 时 frozen_requirement_spec.md 不存在或未冻结 | 直接判定架构违规 | 必须有 frozen_requirement_spec.md |

---

## 二、需求层内部门禁详细说明

### G-R1: 原始需求登记门禁

**触发条件**：`.autodev/runtime/raw_request.json` 不存在

**阻塞动作**：不得调用 `run_requirement_interview_round.sh`

**放行动作**：`register_raw_request.sh` 成功执行，生成 raw_request.json

---

### G-R2: 访谈协议门禁

**触发条件**：
- 单轮访谈输出了多个独立问题
- 未分析回答就继续发问
- 未更新状态就继续发问
- 高优先级缺口未关闭却跳问低优先级

**阻塞动作**：记录 `requirement_interview_breach.log`，不得进入下一轮访谈

**放行动作**：人工审核确认 breach 已修正

---

### G-R3: 关键缺口门禁

**触发条件**：
- Requirement Information Model 必填字段为空
- 高优先级 open_question 未关闭

**阻塞动作**：不得调用 `generate_requirement_spec.sh`

**放行动作**：
- 完成关键缺口访谈
- 或将缺口转化为 assumptions 并获主人确认

---

### G-R4: Skill 调用门禁

**触发条件**：
- Skill Router 判断需要调用 skill
- 但 skill 尚未执行或输出未归档

**阻塞动作**：不得进入 requirement freeze

**放行动作**：
- `invoke_requirement_skill.sh <feature_id> <skill_name>` 执行成功
- skill 输出写入 evidence_pack.md

---

### G-R5: 搜索门禁

**触发条件**：
- Auto Searcher 判断需要搜索
- 但搜索尚未执行或结果未归档

**阻塞动作**：不得进入 requirement freeze

**放行动作**：
- `run_requirement_search.sh <feature_id>` 执行成功
- 搜索结果写入 evidence_pack.md

---

### G-R6: 需求文档生成门禁

**触发条件**：`requirements/requirement_spec.md` 不存在

**阻塞动作**：不得调用 `submit_requirement_spec_for_owner_review.sh`

**放行动作**：`generate_requirement_spec.sh <feature_id>` 执行成功

---

### G-R7: 需求评估门禁

**触发条件**：需求评估未完成或评估轮次不足

**阻塞动作**：不得提交主人审查

**放行动作**：`run_requirement_eval_round.sh <feature_id> <round_no>` 完成

---

### G-R8: 需求审查门禁

**触发条件**：主人未确认 requirement_spec.md

**阻塞动作**：不得调用 `freeze_requirement_spec.sh`

**放行动作**：主人审查并批准 requirement_spec.md

---

### G-R9: 冻结需求批准门禁

**触发条件**：主人未最终批准 frozen_requirement_spec.md

**阻塞动作**：不得进入方案层

**放行动作**：主人批准 frozen_requirement_spec.md

---

### G-R10: 生成器输入完整性门禁

**触发条件**：
- `generate_plan_candidate.sh` 执行时
- `frozen_requirement_spec.md` 不存在
- 或 `requirement_freeze_state.json` 中 freeze_status ≠ "frozen"
- 或 `owner_requirement_review.json` 中 final_approval ≠ "approved"

**阻塞动作**：Plan Generator 不得启动，直接判定为架构违规（architecture_breach）

**放行动作**：
- 完成需求层全部闭环
- 确认 frozen_requirement_spec.md 存在且已冻结

---

## 三、需求层 → 方案层 门禁链条

```
G-R1: raw_request_registered
    ↓
(访谈完成，所有缺口关闭或转化为 assumptions)
    ↓
G-R6: requirement_spec_generated
    ↓
G-R7: requirement_eval_complete
    ↓
G-R8: requirement_spec_reviewed
    ↓
G-R9: frozen_requirement_approved
    ↓
G-R10: frozen_requirement_exists_and_valid ← 【最后关卡】
    ↓
Plan Generator 启动
```

---

## 四、门禁检查函数

每个需求层脚本在关键节点必须调用门禁检查：

```bash
# 示例
bash scripts/check_requirement_gate.sh <feature_id> G-R3
```

门禁失败时应：
1. 拒绝执行并输出错误信息
2. 记录到 `requirement_issue_ledger.json`
3. 报告当前状态和缺失条件

---

## 五、架构违规处理

### G-R10 违规（最严重）

当检测到 Plan Generator 在没有有效 frozen_requirement_spec.md 的情况下启动：

1. **立即停止** Plan Generator
2. **记录** `architecture_breach.json`
3. **快照** 当前状态
4. **通知** 主人
5. **不得** 继续任何后续流程

违规内容：
- 时间戳
- feature_id
- 违规类型
- Plan Generator 读取了什么输入
- frozen_requirement_spec.md 实际状态

---

*本文件为需求层门禁规则，每次需求层操作前必须检查相关门禁。*
