# Handoff Specification — 交接规范

> 版本：v2.1（扩展覆盖需求层）

---

## 一、Handoff 触发时机

### 需求层触发时机

| 时机 | 说明 |
|------|------|
| 每轮访谈完成 | 需要交接当前访谈进度 |
| Gap 分析完成 | 需要交接缺口状态 |
| Skill/Search 执行完成 | 需要交接证据收集结果 |
| 需求文档生成 | 需要交接需求文档状态 |
| 主人审查前 | 需要交接待审查内容 |
| 任何主动中断 | 必须交接 |
| 异常中断 | 必须交接 |

### 方案层触发时机

（同 v2.0）

### 任务池层触发时机

（同 v2.0）

### 执行层触发时机

（同 v2.0）

---

## 二、Handoff 内容

### 需求层 Handoff 内容

```markdown
# Handoff Report

**生成时间**：[ISO8601]
**Feature ID**：[feature_id]
**当前层**：[Requirement Layer]
**当前状态**：[requirement_state]
**当前轮次**：[round_no]

---

## 已完成项

- [ ] 原始需求登记
- [ ] 访谈轮次：X/Y
- [ ] 已关闭缺口：N 个
- [ ] Skill 调用：N 次
- [ ] 搜索执行：N 次
- [ ] 需求文档生成：Y/N
- [ ] 主人审查：pending/approved

## 未完成项

### 高优先级缺口
- [缺口描述]

### 开放问题
- [question_id]: [问题内容]

### 待主人决策
- [决策项]

## 当前进展

[当前正在进行的具体工作]

## 下一步动作

1. [下一个具体动作]
2. [后续动作]

## 恢复入口

```bash
bash scripts/recover.sh [snapshot_id]
```

## 关键文件路径

- requirements/raw_request.md
- requirements/interview_log.md
- requirements/requirement_spec.md
- requirements/frozen_requirement_spec.md
- runtime/requirement_interview_state.json
```

---

## 三、机器可读 Handoff

除了人类可读的 handoff.md，还需要机器可恢复的状态：

```json
{
  "handoff_id": "string",
  "feature_id": "string",
  "layer": "requirement/plan/taskpool/execution",
  "status": "string",
  "round": "number",
  "timestamp": "ISO8601",
  "snapshot_id": "string",
  "next_action": {
    "script": "string",
    "args": ["string"]
  },
  "resume_state": {
    "requirement_interview_round": "number",
    "last_question_id": "string",
    "pending_answers": ["string"],
    "gaps_closed": ["string"],
    "gaps_open": ["string"]
  }
}
```

---

## 四、Handoff 写入规则

1. **必须立即写入**：触发时机到达后立即写入，不得延迟
2. **不得覆盖历史**：每次 handoff 生成新文件（带时间戳）
3. **原子性写入**：写入前先写临时文件，成功后 rename
4. **完整性校验**：写入后校验文件完整性

---

## 五、需求层 Handoff 示例

### 访谈进行中的 Handoff

```markdown
# Handoff Report

**生成时间**：2026-03-28T10:30:00Z
**Feature ID**：006-new-feature
**当前层**：Requirement Layer
**当前状态**：requirement_interview_round_2
**当前轮次**：2/5

---

## 已完成项

- [x] 原始需求登记（10:00）
- [x] 访谈轮次：1/5
- [x] 已关闭缺口：3 个（P1: 1, P2: 2）
- [ ] Skill 调用：pending（需要 UI 设计 skill）
- [x] 搜索执行：1 次（技术限制搜索）
- [ ] 需求文档生成：N
- [ ] 主人审查：pending

## 未完成项

### 高优先级缺口（P1）
- business_goal 已填充，但 real_objective 仍模糊

### 开放问题
- Q-001: 是否需要离线模式？（P2，阻塞 UI 设计决策）
- Q-002: 性能指标具体数值？（P3）

### 待主人决策
- 无

## 当前进展

已完成第 1 轮访谈，识别出 UI 设计领域需要专业 skill。
已调用 ui-ux-pro-max-skill，结果正在整理中。

## 下一步动作

1. 等待 skill 输出
2. 基于 skill 结果决定第 2 轮访谈问题
3. 继续访谈直到 P1 缺口全部关闭

## 恢复入口

```bash
bash scripts/recover.sh snap_006_20260328_1030
```
```

---

## 六、Handoff 审计

系统必须审计：
1. 每次触发时机是否都有 handoff
2. handoff 内容是否完整
3. handoff 与实际状态是否一致

---

*本文件为交接规范，每次需要交接或恢复时必须读取。*
