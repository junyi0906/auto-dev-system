# Global Intent — 全局目标

> 系统级目标描述。所有 feature spec 的 goals 必须与此处一致或更具体。

## 使命

构建一个可持续运行、可验证、可从故障恢复的无限自动开发系统，使人类能够通过自然语言指令驱动持续的软件构建。系统具备方案层 9 轮评估闭环和任务池层 3 轮评估闭环，所有关键状态文件化，主人拥有终审权。

## 核心价值

1. **规格驱动**：所有行动从规格派生，禁止凭空生成
2. **证据即完成**：无证据的完成是谎言
3. **可验证**：每轮产出必须可独立验证
4. **可恢复**：任何状态可从快照恢复
5. **双闭环评估**：方案层和任务池层各有独立的评估闭环
6. **主人终审**：系统评估 ≠ 最终批准，主人拥有终审权

## 双闭环架构

### 方案层闭环（9 轮）
```
plan_eval_spec_generated
    ↓
plan_eval_spec_owner_review（主人确认评估标准）
    ↓
plan_eval_spec_frozen（评估标准冻结）
    ↓
plan_eval_round_1 ～ plan_eval_round_8（每轮：评估→重写）
    ↓
plan_final_review_round_9（终审封版）
    ↓
plan_ready_for_owner
    ↓
plan_owner_review（主人终审）
    ↓
plan_owner_approved → 进入任务池层
```

### 任务池层闭环（3 轮）
```
taskpool_eval_spec_generated
    ↓
taskpool_eval_spec_owner_review（主人确认评估标准）
    ↓
taskpool_eval_spec_frozen（评估标准冻结）
    ↓
taskpool_eval_round_1 ～ taskpool_eval_round_2（每轮：评估→重写）
    ↓
taskpool_final_review_round_3（终审封版）
    ↓
taskpool_ready_for_owner
    ↓
taskpool_owner_review（主人终审）
    ↓
taskpool_owner_approved → 进入执行层
```

## 长期目标

- 无人干预下持续构建真实可用的软件
- 每次迭代都能产生可运行的工件
- 故障自动恢复，不丢失进度
- 主人只做终审，不参与中间重写
- 方案层与任务池层完全分离
- 评估器只负责挑错，不负责改方案
