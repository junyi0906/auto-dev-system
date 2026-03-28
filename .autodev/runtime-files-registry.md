# Runtime Files Registry — 运行时文件注册表

> 版本：v2.1（新增需求层 runtime 文件）

---

## 一、Runtime 文件总览

| 文件 | 职责 | 所属层 | 纳入 Snapshot | 纳入 Recover |
|------|------|--------|-------------|-------------|
| raw_request.json | 原始需求状态 | 需求层 | ✅ | ✅ |
| requirement_interview_state.json | 访谈状态 | 需求层 | ✅ | ✅ |
| requirement_evidence_index.json | 证据索引 | 需求层 | ✅ | ✅ |
| requirement_assumptions.json | 假设记录 | 需求层 | ✅ | ✅ |
| requirement_open_questions.json | 开放问题 | 需求层 | ✅ | ✅ |
| requirement_eval_round_state.json | 需求评估状态 | 需求层 | ✅ | ✅ |
| requirement_freeze_state.json | 冻结状态 | 需求层 | ✅ | ✅ |
| owner_requirement_review.json | 主人需求审查 | 需求层 | ✅ | ✅ |
| feature_state.json | Feature 全局状态 | 公共 | ✅ | ✅ |
| loop_state.json | 循环状态 | 公共 | ✅ | ✅ |
| task_state.json | 任务队列 | 执行层 | ✅ | ✅ |
| plan_eval_round_state.json | 方案评估状态 | 方案层 | ✅ | ✅ |
| plan_eval_config.json | 方案评估配置 | 方案层 | ✅ | ✅ |
| taskpool_eval_round_state.json | 任务池评估状态 | 任务池层 | ✅ | ✅ |
| taskpool_eval_config.json | 任务池评估配置 | 任务池层 | ✅ | ✅ |
| owner_review_decision.json | 主人终审决定 | 公共 | ✅ | ✅ |
| owner_plan_evalspec_review.json | 主人方案评估标准终审 | 方案层 | ✅ | ✅ |
| owner_taskpool_evalspec_review.json | 主人任务池评估标准终审 | 任务池层 | ✅ | ✅ |
| pending_owner_reviews.json | 待主人审查 | 公共 | ✅ | ✅ |
| plan_issue_ledger.json | 方案层问题分类账 | 方案层 | ✅ | ✅ |
| taskpool_issue_ledger.json | 任务池层问题分类账 | 任务池层 | ✅ | ✅ |

---

## 二、Runtime 文件详情

### 1. raw_request.json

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

**职责**：记录原始需求信息

---

### 2. requirement_interview_state.json

```json
{
  "feature_id": "string",
  "current_round": "number",
  "total_rounds_completed": "number",
  "current_question": "string",
  "question_priority": "P1~P5",
  "awaiting_answer": "boolean",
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
  "next_action": "single_question/search/skill/wait_answer",
  "last_updated": "ISO8601"
}
```

**职责**：记录需求访谈进度和缺口状态

---

### 3. requirement_evidence_index.json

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
  ],
  "total_count": "number"
}
```

**职责**：记录所有证据材料的索引

---

### 4. requirement_assumptions.json

```json
{
  "feature_id": "string",
  "assumptions": [
    {
      "assumption_id": "string",
      "description": "string",
      "source": "interview/skill/search/owner",
      "status": "active/confirmed/rejected",
      "created_at": "ISO8601",
      "confirmed_at": "ISO8601"
    }
  ]
}
```

**职责**：记录需求中的假设

---

### 5. requirement_open_questions.json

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

**职责**：记录尚未关闭的开放问题

---

### 6. requirement_eval_round_state.json

```json
{
  "feature_id": "string",
  "current_round": "number",
  "max_rounds": "3",
  "completed_rounds": ["number"],
  "eval_results": [
    {
      "round": "number",
      "completeness_score": "number",
      "consistency_score": "number",
      "executability_score": "number",
      "verifiability_score": "number",
      "issues": ["string"],
      "verdict": "pass/partial/fail",
      "evaluated_at": "ISO8601"
    }
  ]
}
```

**职责**：记录需求评估轮次状态

---

### 7. requirement_freeze_state.json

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

**职责**：记录需求冻结状态

---

### 8. owner_requirement_review.json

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

**职责**：记录主人对需求的审查决定

---

## 三、文件写入权限

| 文件 | Requirement Interviewer | Skill Router | Auto Searcher | Synthesizer | Evaluator | Plan/TaskPool Generator | 主人 |
|------|----------------------|--------------|--------------|-------------|-----------|----------------------|------|
| raw_request.json | - | - | - | - | - | - | W |
| requirement_interview_state.json | W | - | - | A | - | - | - |
| requirement_evidence_index.json | - | W | W | A | - | - | - |
| requirement_assumptions.json | W | - | - | A | - | - | R |
| requirement_open_questions.json | W | - | - | A | - | - | R |
| requirement_eval_round_state.json | - | - | - | - | W | - | R |
| requirement_freeze_state.json | - | - | - | W | - | - | R |
| owner_requirement_review.json | - | - | - | - | - | - | W |

W = 可写，A = 可追加，R = 可读，- = 不可访问

---

*本文件为运行时文件注册表，每次操作 runtime 文件时必须参照。*
