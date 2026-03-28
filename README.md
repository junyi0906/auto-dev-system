# 无限自动开发系统 (Auto-Dev System)

> 一个双闭环架构的 AI 自动化开发运行系统。核心理念：任何方案都必须经过方案层闭环评估，任何任务池都必须经过任务池层闭环评估，只有双闭环全部通过，才能进入执行层。

## 系统架构

```
┌─────────────────────────────────────────────┐
│              主人终审层                      │
│  （主人拥有最终裁决权：批准/major/minor）      │
├─────────────────────────────────────────────┤
│  方案层（9轮闭环）  │  任务池层（3轮闭环）   │
│  Plan Generator      │  Task-Pool Generator │
│  Plan Eval-Spec Gen  │  Task-Pool Eval-Spec│
│  Plan Evaluator     │  Task-Pool Evaluator │
├─────────────────────────────────────────────┤
│              执行层（单主控串行）             │
│  pick_next_task → execute_one_task → verify │
└─────────────────────────────────────────────┘
```

## 核心特性

### 双闭环架构
- **方案层闭环（9轮）**：前8轮"评估→重写"，第9轮终审封版
- **任务池层闭环（3轮）**：前2轮"评估→重写"，第3轮终审封版
- **主人终审**：每个关键节点都需要主人确认

### 质量保障
- 伪完成审计（phantom completion detection）
- 评估标准冻结机制
- 全量状态持久化
- 快照+恢复机制

### 执行铁律
- 每轮只推进一个任务
- 必须先 `pick_next_task` 才能 `execute`
- 必须有 `verification_method` 才能执行
- 失败必须先快照再诊断

## 核心文件

| 文件 | 职责 |
|------|------|
| `AGENTS.md` | 系统操作手册，每次执行前必读 |
| `SOUL.md` | 人格与行为原则 |
| `TOOLS.md` | 工具使用规范与 SOP |
| `HEARTBEAT.md` | 自动化任务与心跳机制 |
| `.autodev/constitution.md` | 系统不可变原则（12条核心原则） |
| `.autodev/gates.md` | 门禁规则（G1-G23） |
| `.autodev/state-machine.md` | 完整状态机定义 |
| `scripts/` | 核心脚本入口 |

## 快速开始

### 1. 环境配置

复制环境变量模板并填入真实值：

```bash
cp .env.example .env
# 编辑 .env 填入你的 API keys
```

### 2. 系统初始化

```bash
bash scripts/bootstrap_system.sh
```

### 3. 创建 Feature

```bash
bash scripts/create_feature_spec.sh <feature_id> <title>
```

### 4. 运行方案层闭环

```bash
# 生成方案评估标准
bash scripts/generate_plan_eval_spec.sh <feature_id>

# 冻结评估标准
bash scripts/freeze_plan_eval_spec.sh <feature_id>

# 运行评估轮次（1-8轮）
bash scripts/run_plan_eval_round.sh <feature_id> <round_no>

# 运行终审（第9轮）
bash scripts/run_plan_final_review.sh <feature_id>

# 提交主人终审
bash scripts/submit_final_plan_for_owner_review.sh <feature_id>
```

### 5. 运行任务池层闭环

```bash
# 生成任务池评估标准
bash scripts/generate_taskpool_eval_spec.sh <feature_id>

# 冻结评估标准
bash scripts/freeze_taskpool_eval_spec.sh <feature_id>

# 运行评估轮次（1-2轮）
bash scripts/run_taskpool_eval_round.sh <feature_id> <round_no>

# 运行终审（第3轮）
bash scripts/run_taskpool_final_review.sh <feature_id>

# 提交主人终审
bash scripts/submit_final_taskpool_for_owner_review.sh <feature_id>
```

### 6. 执行循环

```bash
# 选择下一个任务
bash scripts/pick_next_task.sh

# 执行任务
bash scripts/execute_one_task.sh <task_id>

# 验证
bash scripts/verify.sh <task_id>
```

## 主人终审节点

主人必须在以下4个节点进行确认：

| 节点 | 文件 | 主人操作 |
|------|------|---------|
| plan_eval_spec_owner_review | plan_eval_spec.md | 批准/要求修改 |
| plan_owner_review | final_plan.md | 批准/major/minor |
| taskpool_eval_spec_owner_review | taskpool_eval_spec.md | 批准/要求修改 |
| taskpool_owner_review | final_taskpool.md | 批准/major/minor |

### 主人决定格式
- `approved` → 进入下一阶段
- `major_revision` → 重走完整闭环
- `minor_revision` → 最小复核
- `rejected` → 废弃

## 快照与恢复

### 创建快照
```bash
bash scripts/snapshot.sh
```

### 恢复
```bash
bash scripts/recover.sh
# 或指定快照
bash scripts/recover.sh <snapshot_id>
```

## 禁止事项

- ❌ 不读 AGENTS.md / constitution.md / gates.md 直接执行
- ❌ 跳过 pick_next_task 直接编码
- ❌ 没有 verification_method 就执行
- ❌ 没有 evidence 就标记 done
- ❌ 不写 handoff 就中断
- ❌ 规格变更后继续执行旧任务队列
- ❌ placeholder / 空目录 / 伪测试 / 伪造通过
- ❌ 多主控并行推进（单主控）
- ❌ 评估器修改方案或任务池
- ❌ 跳过主人终审进入下一阶段
- ❌ 方案层/任务池层跳轮

## License

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
