# Task-Pool Eval-Spec — 任务池评估标准

> 由 Task-Pool Eval-Spec Generator 生成，用于评估任务池候选的质量。
> 此文件经主人确认后必须冻结，评估过程中不得修改。

## 元信息

| 字段 | 值 |
|------|---|
| feature_id | |
| version | |
| generated_at | |
| generated_by | Task-Pool Eval-Spec Generator |
| frozen | false |
| frozen_at | （确认后填写） |
| frozen_by | owner |

---

## 评估维度与标准

### 1. 完整性审查

**标准**：任务池是否覆盖最终方案的所有实现点
**通过条件**：无遗漏的实现子项

### 2. 依赖正确性审查

**标准**：任务间的依赖关系是否正确
**通过条件**：无循环依赖，依赖任务已先完成

### 3. 顺序合理性审查

**标准**：任务执行顺序是否合理
**通过条件**：无逻辑错误的前后关系

### 4. 原子性审查

**标准**：每个任务是否原子化（可独立验证）
**通过条件**：每个任务有独立的 verification_method

### 5. 执行就绪审查（全量）

**标准**：每个任务是否具备：
- verification_method
- evidence_requirements
- rollback_strategy
- block_conditions
- failure_handling

**通过条件**：所有任务具备上述字段

### 6. 单主控适配性审查

**标准**：任务池是否适合单主控串行推进
**通过条件**：无真正可并行的任务被拆分过细

---

## 问题分类

| 类别 | 说明 |
|------|------|
| missing_task | 遗漏任务 |
| wrong_order | 顺序错误 |
| dependency_error | 依赖错误 |
| non_atomic | 非原子任务 |
| no_verification_method | 无验证方法 |
| no_evidence_requirements | 无证据要求 |
| no_rollback | 无回滚策略 |
| block_condition | 阻塞条件不明确 |
| failure_handling | 失败处理缺失 |

---

## 严重程度定义

| 级别 | 定义 |
|------|------|
| critical | 导致无法执行或执行结果无法验证 |
| major | 功能不完整或严重降低可维护性 |
| minor | 非关键问题 |
