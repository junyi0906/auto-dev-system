# Snapshot & Recover Specification — 快照恢复规范

> 版本：v2.1（扩展覆盖需求层）

---

## 一、快照时机

### 需求层快照时机

| 时机 | 说明 | 必须 |
|------|------|------|
| 进入需求层前 | raw_request_registered 后 | ✅ |
| 每轮访谈完成后 | requirement_interview_round_N 后 | ✅ |
| Skill/Search 完成后 | 证据收集后 | ✅ |
| 需求文档生成后 | requirement_spec_generated 后 | ✅ |
| 需求冻结前 | requirement_spec_frozen 前 | ✅ |
| 主人审查前 | waiting_owner_*_review 前 | ✅ |
| 进入方案层前 | plan_layer_enabled 前 | ✅ |

### 方案层快照时机

| 时机 | 说明 | 必须 |
|------|------|------|
| 进入方案层前 | plan_candidate_created 后 | ✅ |
| 每轮评估完成后 | plan_eval_round_N 后 | ✅ |
| 方案冻结前 | plan_eval_spec_frozen 前 | ✅ |
| 主人审查前 | waiting_owner_*_review 前 | ✅ |
| 进入任务池层前 | taskpool_candidate_created 前 | ✅ |

### 任务池层快照时机

（同方案层模式）

### 执行层快照时机

| 时机 | 说明 | 必须 |
|------|------|------|
| 每个任务执行后 | execute_one_task 后 | ✅ |
| 每个任务验证后 | verify 后 | ✅ |
| 失败前 | 任何 failed 状态前 | ✅ |
| 中断前 | 任何主动中断前 | ✅ |

---

## 二、快照内容

### 快照文件结构

```
.autodev/snapshots/<snapshot_id>/
├── timestamp.txt
├── feature_state.json
├── requirement_state.json        # v2.1 新增
├── requirement_interview_state.json
├── requirement_evidence_index.json
├── requirement_assumptions.json
├── requirement_open_questions.json
├── requirement_eval_round_state.json
├── requirement_freeze_state.json
├── owner_requirement_review.json
├── plan_eval_round_state.json
├── plan_eval_config.json
├── taskpool_eval_round_state.json
├── taskpool_eval_config.json
├── task_state.json
├── loop_state.json
├── handoff.md
└── requirements/                 # v2.1 新增
    ├── raw_request.md
    ├── interview_log.md
    ├── evidence_pack.md
    ├── requirement_spec.md
    ├── frozen_requirement_spec.md
    ├── assumptions_and_risks.md
    ├── open_questions.md
    └── requirement_coverage_matrix.md
```

---

## 三、恢复流程

### 需求层恢复入口

```bash
bash scripts/recover.sh <snapshot_id>
```

**恢复步骤**：
1. 读取快照元数据
2. 恢复所有 runtime 文件
3. 恢复 requirements/ 目录文件
4. 更新 requirement_state.json
5. 验证恢复完整性
6. 输出恢复报告

### 恢复后状态验证

恢复后必须验证：
1. requirement_state.json 与快照一致
2. 所有 requirement_*_state.json 存在且格式正确
3. requirements/ 目录文件完整
4. owner_requirement_review.json 状态正确

---

## 四、需求层中断恢复

### 访谈中断恢复

**场景**：访谈进行到一半被中断

**恢复步骤**：
1. `recover.sh` 恢复快照
2. 读取 `requirement_interview_state.json`
3. 确定当前轮次和最后一个问题
4. 继续访谈流程

**特殊处理**：
- 如用户已回答但未记录 → 需要重新获取答案或标记为可疑
- 如 gap 分析未完成 → 从最后已知状态重新分析

### Skill/Search 中断恢复

**场景**：skill 或 search 执行中断

**恢复步骤**：
1. 检查 skill/search 是否已完成
2. 如未完成 → 重新执行
3. 检查 evidence_pack.md 是否已更新
4. 如未更新 → 重新收集

### 冻结中断恢复

**场景**：冻结过程中系统崩溃

**恢复步骤**：
1. 检查 frozen_requirement_spec.md 是否存在
2. 如存在 → 检查 hash 是否匹配
3. 如不匹配或不存在 → 重新冻结
4. 更新 requirement_freeze_state.json

---

## 五、快照完整性校验

### 快照后校验

创建快照后，系统必须校验：
1. 所有 runtime JSON 文件可解析
2. 所有 requirements/ 文件可读
3. 快照元数据完整

### 恢复前校验

恢复前必须校验：
1. 快照目录存在
2. 快照元数据完整
3. 无损坏文件

---

## 六、自动快照策略

### 定期快照

建议每小时自动创建一次快照：
- 不影响正在进行的任务
- 作为增量备份

### 关键节点快照

每个门禁通过后自动创建快照：
- 确保门禁状态已保存
- 便于回溯

### 增量快照

对于大文件（如 evidence_pack.md），使用增量快照：
- 只备份变更部分
- 节省存储空间

---

*本文件为快照恢复规范，每次创建快照或执行恢复前必须读取。*
