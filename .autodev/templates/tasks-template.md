# Tasks — 任务定义（用于执行）

> 由 Final Task Pool 派生，格式与 task_state.json 对齐。
> 此文件为执行层的输入，不得在执行阶段修改任务定义。

## 任务列表

（每个任务的完整 schema 定义，字段见下）

---

## Task Schema（完整字段）

```yaml
task_id: string          # 唯一标识，格式：<feature_id>-<NNN>
title: string            # 简短标题
goal: string             # 任务目标描述
depends_on: [string]     # 依赖的任务ID列表
inputs: [string]         # 执行所需输入
target_files: [string]   # 执行后必须修改的文件
execution_steps: [string] # 执行步骤
verification_method: string  # 验证方法（shell命令或Python表达式）
evidence_requirements: string # 证据要求描述
rollback_strategy: string    # 回滚策略
block_conditions: [string]   # 阻塞条件列表
failure_handling: string     # 失败处理方式
done_definition: string      # 完成定义
priority: integer            # 优先级（1=最高）
status: string              # todo | ready | in_progress | blocked | failed | verified | done
```
