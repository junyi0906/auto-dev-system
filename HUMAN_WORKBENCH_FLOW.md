# 人类工作台流程（Human Workbench Flow）

> 本文件描述主人与系统交互的标准工作流程。
> 版本：v2.1

---

## 一、主人与系统的交互节点

### v2.1 主人交互节点（共 6 个）

| # | 节点 | 系统状态 | 主人操作 | 决策选项 |
|---|------|---------|---------|---------|
| 1 | requirement_spec_owner_review | waiting_owner_requirement_spec_review | 审查需求文档 | approved / revision |
| 2 | frozen_requirement_owner_approved | waiting_owner_frozen_requirement_approval | 批准冻结需求 | approved / major / minor |
| 3 | plan_eval_spec_owner_review | waiting_owner_plan_evalspec_review | 审查方案评估标准 | approved / revision |
| 4 | plan_owner_review | waiting_owner_final_plan_review | 审查最终方案 | approved / major / minor |
| 5 | taskpool_eval_spec_owner_review | waiting_owner_taskpool_evalspec_review | 审查任务池评估标准 | approved / revision |
| 6 | taskpool_owner_review | waiting_owner_final_taskpool_review | 审查最终任务池 | approved / major / minor |

---

## 二、标准工作流

### 阶段 1：需求输入

```
主人提出原始需求
    ↓
系统调用 register_raw_request.sh 登记原始需求
    ↓
生成 requirements/raw_request.md
    ↓
系统进入需求层，开始访谈
```

**主人操作**：提供原始需求描述

---

### 阶段 2：需求访谈

```
系统调用 run_requirement_interview_round.sh 进行单问题访谈
    ↓
主人回答每次的唯一问题
    ↓
系统分析回答，更新 requirement_interview_state.json
    ↓
（如需要）系统调用 skill / search 补充证据
    ↓
重复直到需求完整
```

**主人操作**：每次回答系统提出的唯一问题

---

### 阶段 3：需求评估

```
系统调用 generate_requirement_spec.sh 生成需求文档
    ↓
系统调用 run_requirement_eval_round.sh 评估需求
    ↓
（如需要）补访谈 / 补 skill / 补搜索
    ↓
系统调用 submit_requirement_spec_for_owner_review.sh
```

**主人操作**：等待系统提示，准备审查需求文档

---

### 阶段 4：需求冻结

```
主人审查 requirements/requirement_spec.md
    ↓
主人做出决策：approved / revision
    ↓
如 approved → 系统调用 freeze_requirement_spec.sh
    ↓
系统生成 frozen_requirement_spec.md
    ↓
主人最终批准 frozen_requirement_spec.md
    ↓
系统状态更新为 plan_layer_enabled
```

**主人操作**：
- 读取 requirement_spec.md
- 检查需求完整性
- 决定 approved 或 revision

---

### 阶段 5：方案层闭环

```
系统自动进入方案层
    ↓
（后续流程与 v2.0 一致）
```

**主人操作**：
- 审查 plan_eval_spec.md（第 3 个交互节点）
- 审查 final_plan.md（第 4 个交互节点）

---

### 阶段 6：任务池层闭环

```
（流程与 v2.0 一致）
```

**主人操作**：
- 审查 taskpool_eval_spec.md（第 5 个交互节点）
- 审查 final_taskpool.md（第 6 个交互节点）

---

### 阶段 7：执行层

```
系统自动执行任务
    ↓
主人无需干预（如无异常）
    ↓
所有任务 verified → archived
```

---

## 三、主人决策说明

### approved

继续进入下一阶段，系统按正常流程推进。

### major_revision

返回指定节点重走完整闭环：

| 回流目标 | 重跑范围 |
|---------|---------|
| requirement_spec | 需求层完整闭环（3~5 轮） |
| plan | 方案层完整闭环（9 轮） |
| taskpool | 任务池层完整闭环（3 轮） |

### minor_revision

最小复核，仅对修改点进行必要复核，不重新走完整闭环。

---

## 四、主人查看文件指南

### 需求层关键文件

| 文件 | 用途 | 主人必读 |
|------|------|---------|
| requirements/requirement_spec.md | 需求文档 | ✅ 必须 |
| requirements/interview_log.md | 访谈记录 | 建议 |
| requirements/evidence_pack.md | 证据包 | 可选 |
| requirements/open_questions.md | 开放问题 | 建议 |

### 方案层关键文件

| 文件 | 用途 | 主人必读 |
|------|------|---------|
| specs/<feature_id>/final_plan.md | 最终方案 | ✅ 必须 |
| specs/<feature_id>/plan_eval_spec.md | 评估标准 | 建议 |

### 任务池层关键文件

| 文件 | 用途 | 主人必读 |
|------|------|---------|
| specs/<feature_id>/final_taskpool.md | 最终任务池 | ✅ 必须 |
| specs/<feature_id>/taskpool_eval_spec.md | 评估标准 | 建议 |

---

## 五、系统通知主人机制

系统在以下时机主动通知主人：

1. **需求文档已生成** → 请主人审查
2. **需求文档已冻结** → 请主人最终批准
3. **方案评估标准已生成** → 请主人审查
4. **最终方案已就绪** → 请主人终审
5. **任务池评估标准已生成** → 请主人审查
6. **最终任务池已就绪** → 请主人终审
7. **执行异常** → 请主人关注
8. **需要主人裁决** → 请主人决策

---

## 六、主人介入场景

### 正常流程

主人只需在交互节点做决策，系统自动推进。

### 异常处理

1. **系统 failed** → 主人收到通知 → 查看 failures.md → 决定如何处理
2. **门禁阻塞** → 主人收到通知 → 查看阻塞原因 → 提供必要信息
3. **需要裁决** → 主人收到通知 → 在 open_questions.md 中记录决策

---

## 七、主人查看进度的命令

主人可以通过飞书发送消息询问以下内容：

- "状态" → 返回当前 feature 状态
- "进度" → 返回已完成/未完成任务摘要
- "需求" → 返回需求文档摘要
- "方案" → 返回方案摘要
- "任务池" → 返回任务池摘要

---

*本文件为人类工作台流程指南，每次与系统交互前可参考。*
