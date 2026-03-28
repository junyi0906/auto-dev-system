# Requirement Layer Files — 需求层文件规范

> 本文件定义需求层所有文件的职责、格式、更新规则。
> 版本：v2.1

---

## 一、需求层文档清单

### 1. requirements/raw_request.md

**职责**：原始需求登记，记录用户最初的原始需求描述

**路径**：`requirements/raw_request.md`

**核心内容**：
- feature_id
- raw_request_text（原始需求原文）
- submitted_at（提交时间）
- submitted_by（提交人）
- source（对话/文档/其他）

**更新规则**：
- 只在 register_raw_request 时写入一次
- 后续不得修改原始内容

---

### 2. requirements/interview_log.md

**职责**：记录每次单问题访谈的问答历史

**路径**：`requirements/interview_log.md`

**核心内容**：
- 每次访谈轮次
- 唯一问题（single_question）
- 用户回答（raw_answer）
- 系统分析（structured_analysis）
- 缺口更新（updated_gaps）
- 是否触发 skill/search

**更新规则**：
- 每次访谈后追加记录
- 不得修改历史记录

---

### 3. requirements/evidence_pack.md

**职责**：汇总所有证据材料

**路径**：`requirements/evidence_pack.md`

**核心内容**：
- skill 调用记录
- 搜索结果
- 文档引用
- 数据来源
- 证据可信度评级

**更新规则**：
- 每次 skill/search 执行后追加
- 由 Requirement Synthesizer 维护

---

### 4. requirements/requirement_spec.md

**职责**：正式需求文档（可编辑版）

**路径**：`requirements/requirement_spec.md`

**核心内容**：
- 需求背景
- 业务目标
- 真实目标（real objective）
- 成功标准
- 主要用户 / 次要用户
- 范围内事项（in scope）
- 范围外事项（out of scope）
- 核心能力要求
- 关键业务流程
- 输入 / 输出定义
- 约束条件
- 集成需求
- 数据要求
- 部署要求
- 合规 / 安全 / 性能 / 运维要求
- 主人控制点
- 验收标准 / 验收测试口径
- 明确假设
- 已关闭问题摘要
- 尚未关闭但已被接受的问题
- skill 调用摘要
- 自动搜索摘要
- 风险摘要

**更新规则**：
- 由 Requirement Synthesizer 生成
- 评估后可修改
- 主人审查后可 minor 修改
- freeze 后不可编辑

---

### 5. requirements/frozen_requirement_spec.md

**职责**：冻结后的正式需求文档（方案层唯一正式输入）

**路径**：`requirements/frozen_requirement_spec.md`

**核心内容**：同 requirement_spec.md，但包含：
- requirement_version
- freeze_time
- approved_by_owner
- based_on_interview_rounds
- based_on_skill_calls
- based_on_search_runs
- hash（文档内容哈希）

**更新规则**：
- freeze 后不可编辑
- 如需修改必须解冻 → 修改 → 重新冻结

---

### 6. requirements/assumptions_and_risks.md

**职责**：记录需求中的假设与风险

**路径**：`requirements/assumptions_and_risks.md`

**核心内容**：
- 假设列表（assumption_id, description, source, status）
- 风险列表（risk_id, description, likelihood, impact, mitigation）

**更新规则**：
- 访谈过程中持续更新
- freeze 时必须最终确认

---

### 7. requirements/open_questions.md

**职责**：记录尚未关闭的开放问题

**路径**：`requirements/open_questions.md`

**核心内容**：
- question_id
- question_text
- priority（P1~P5）
- related_field（对应的 Requirement Information Model 字段）
- status（open/answered/converted_to_assumption/owner_decided）
- resolution（如已关闭）

**更新规则**：
- 每次访谈后更新
- 关闭后记录 resolution

---

### 8. requirements/requirement_coverage_matrix.md

**职责**：需求覆盖矩阵，检查需求完整性

**路径**：`requirements/requirement_coverage_matrix.md`

**核心内容**：
- Requirement Information Model 每个字段
- 填充状态（filled/partially_filled/empty）
- 来源（interview/skill/search/owner_confirmation）
- 证据引用

**更新规则**：
- gap_analysis 时更新
- freeze 前最终确认

---

## 二、运行时状态文件清单

### 1. runtime/raw_request.json

**职责**：原始需求运行时状态

**核心字段**：
```json
{
  "feature_id": "string",
  "raw_request_text": "string",
  "submitted_at": "ISO8601",
  "submitted_by": "string",
  "source": "string",
  "status": "registered"
}
```

**更新时机**：register_raw_request.sh 执行时

**谁可写入**：register_raw_request.sh

**谁只可读取**：所有需求层脚本

---

### 2. runtime/requirement_interview_state.json

**职责**：需求访谈运行时状态

**核心字段**：
```json
{
  "feature_id": "string",
  "current_round": "number",
  "current_question": "string",
  "question_priority": "P1~P5",
  "answered": "boolean",
  "answer_recorded": "boolean",
  "gaps": [
    {
      "field": "string",
      "gap_description": "string",
      "priority": "P1~P5",
      "status": "open/closed/converted_to_assumption"
    }
  ],
  "next_action": "single_question/search/skill/wait_answer"
}
```

**更新时机**：
- 每次访谈问题生成后
- 每次用户回答后
- 每次 gap 分析后

**谁可写入**：run_requirement_interview_round.sh

---

### 3. runtime/requirement_evidence_index.json

**职责**：证据包索引

**核心字段**：
```json
{
  "feature_id": "string",
  "evidence_items": [
    {
      "evidence_id": "string",
      "type": "skill/search/document",
      "source": "string",
      "invoked_at": "ISO8601",
      "content_summary": "string",
      "file_path": "string"
    }
  ]
}
```

**更新时机**：每次 skill/search 执行后

---

### 4. runtime/requirement_assumptions.json

**职责**：运行时假设记录

**核心字段**：
```json
{
  "feature_id": "string",
  "assumptions": [
    {
      "assumption_id": "string",
      "description": "string",
      "source": "interview/skill/search/owner",
      "status": "active/confirmed/rejected",
      "confirmed_at": "ISO8601"
    }
  ]
}
```

**更新时机**：
- 发现新假设时
- 假设被确认/否定时

---

### 5. runtime/requirement_open_questions.json

**职责**：运行时开放问题

**核心字段**：
```json
{
  "feature_id": "string",
  "open_questions": [
    {
      "question_id": "string",
      "question_text": "string",
      "priority": "P1~P5",
      "related_field": "string",
      "status": "open/answered/converted_to_assumption/owner_decided",
      "created_at": "ISO8601",
      "resolved_at": "ISO8601",
      "resolution": "string"
    }
  ]
}
```

**更新时机**：
- 发现新问题时
- 问题被回答/转化/裁决时

---

### 6. runtime/requirement_eval_round_state.json

**职责**：需求评估轮次状态

**核心字段**：
```json
{
  "feature_id": "string",
  "current_round": "number",
  "max_rounds": "3",
  "completed_rounds": ["number"],
  "eval_results": [
    {
      "round": "number",
      "completeness": "score",
      "consistency": "score",
      "executability": "score",
      "verifiability": "score",
      "issues": ["string"],
      "verdict": "pass/partial/fail"
    }
  ]
}
```

**更新时机**：每次评估轮次后

---

### 7. runtime/requirement_freeze_state.json

**职责**：需求冻结状态

**核心字段**：
```json
{
  "feature_id": "string",
  "freeze_status": "none/draft/frozen/unfrozen",
  "frozen_at": "ISO8601",
  "frozen_by": "string",
  "requirement_version": "string",
  "hash": "string",
  "unfrozen_reason": "string",
  "unfrozen_at": "ISO8601"
}
```

**更新时机**：
- freeze 时
- unfreeze 时

---

### 8. runtime/owner_requirement_review.json

**职责**：主人需求审查记录

**核心字段**：
```json
{
  "feature_id": "string",
  "spec_review": {
    "status": "pending/approved/revised",
    "reviewed_at": "ISO8601",
    "decision": "string",
    "feedback": "string"
  },
  "freeze_review": {
    "status": "pending/approved/revised",
    "reviewed_at": "ISO8601",
    "decision": "approved/minor/major",
    "feedback": "string"
  }
}
```

**更新时机**：主人做出审查决定时

---

## 三、纳入 Snapshot/Recover 的文件

以下需求层文件必须纳入快照恢复：

| 文件 | 纳入 snapshot | 纳入 recover |
|------|--------------|--------------|
| raw_request.json | ✅ | ✅ |
| requirement_interview_state.json | ✅ | ✅ |
| requirement_evidence_index.json | ✅ | ✅ |
| requirement_assumptions.json | ✅ | ✅ |
| requirement_open_questions.json | ✅ | ✅ |
| requirement_eval_round_state.json | ✅ | ✅ |
| requirement_freeze_state.json | ✅ | ✅ |
| owner_requirement_review.json | ✅ | ✅ |
| raw_request.md | ✅ | ✅ |
| interview_log.md | ✅ | ✅ |
| evidence_pack.md | ✅ | ✅ |
| requirement_spec.md | ✅ | ✅（freeze 后） |
| frozen_requirement_spec.md | ✅ | ✅ |
| assumptions_and_risks.md | ✅ | ✅ |
| open_questions.md | ✅ | ✅ |
| requirement_coverage_matrix.md | ✅ | ✅ |

---

## 四、文件写入权限

| 文件 | Requirement Interviewer | Skill Router | Auto Searcher | Requirement Synthesizer | Evaluator | 主人 |
|------|----------------------|--------------|--------------|----------------------|-----------|------|
| raw_request.json | - | - | - | W | - | - |
| interview_log.md | W | - | - | A | - | - |
| evidence_pack.md | - | W | W | A | - | - |
| requirement_spec.md | - | - | - | W | - | - |
| frozen_requirement_spec.md | - | - | - | W | - | - |
| assumption*.json | W | - | - | A | - | - |
| open_questions.json | W | - | - | A | - | - |

W = 可写，A = 可追加，- = 只读

---

*本文件为需求层文件规范，每次操作需求层文件前必须读取。*
