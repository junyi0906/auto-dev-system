# Owner Requirement Review — 主人需求审查模板

> 版本：v1.0.0

---

## 审查信息

| 字段 | 值 |
|------|---|
| feature_id | __FEATURE_ID__ |
| requirement_version | __VERSION__ |
| review_type | spec_review / freeze_review |
| reviewed_at | __TIMESTAMP__ |
| reviewer | __OWNER__ |

---

## 审查类型

### Spec Review（需求文档审查）

主人审查 `requirements/requirement_spec.md`

### Freeze Review（冻结审查）

主人审查 `requirements/frozen_requirement_spec.md`

---

## 主人决策

| 决策 | 含义 |
|------|------|
| approved | 需求文档通过，可进入下一阶段 |
| revision | 需要修改后重新审查 |
| need_more_clarification | 需要更多澄清 |

---

## 审查反馈

### 优点

（主人认为做得好的地方）

### 需要修改

（主人认为需要修改的地方）

### 补充问题

（主人提出的额外问题或关注点）

---

## 主人决策记录

```json
{
  "decision": "approved / revision / need_more_clarification",
  "feedback": "string",
  "reviewed_at": "ISO8601"
}
```

---

## 后续动作

（根据决策需要执行的动作）
