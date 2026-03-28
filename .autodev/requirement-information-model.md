# Requirement Information Model — 需求信息模型

> 本文件定义需求层的标准数据模型，所有访谈器、skill 路由器、搜索器、综合器必须共同写入此结构。
> 版本：v2.1

---

## 一、字段定义

### 必填字段（Requirement Spec 必须包含）

| 字段 | 说明 | 格式 | 填充要求 |
|------|------|------|---------|
| business_goal | 业务目标 | 文本 | 必须 |
| real_objective | 真实目标 | 文本 | 必须 |
| success_criteria | 成功标准 | 文本列表 | 必须 |
| primary_users | 主要用户 | 文本列表 | 必须 |
| in_scope | 范围内事项 | 文本列表 | 必须 |
| out_of_scope | 范围外事项 | 文本列表 | 必须 |
| core_capabilities | 核心能力要求 | 文本列表 | 必须 |
| acceptance_tests | 验收测试口径 | 文本列表 | 必须 |

### 条件必填字段（满足条件时必须）

| 字段 | 条件 | 说明 |
|------|------|------|
| secondary_users | 有次要用户时 | 次要用户 |
| workflows | 有业务流程时 | 关键业务流程 |
| inputs | 有输入时 | 输入定义 |
| outputs | 有输出时 | 输出定义 |
| constraints | 有约束时 | 约束条件 |
| integrations | 有集成需求时 | 集成需求 |
| data_requirements | 有数据需求时 | 数据要求 |
| deployment_constraints | 有部署约束时 | 部署要求 |
| compliance_requirements | 有合规需求时 | 合规要求 |
| security_requirements | 有安全需求时 | 安全要求 |
| performance_requirements | 有性能需求时 | 性能要求 |
| operational_requirements | 有运维需求时 | 运维要求 |

### 辅助字段

| 字段 | 说明 | 格式 |
|------|------|------|
| owner_control_points | 主人控制点 | 文本列表 |
| assumptions | 明确假设 | 文本列表 |
| risks | 风险摘要 | 文本列表 |
| open_questions | 尚未关闭的问题 | 文本列表 |
| skill_invocations | skill 调用摘要 | 结构化列表 |
| search_runs | 搜索摘要 | 结构化列表 |
| evidence_sources | 证据来源 | 文本列表 |

---

## 二、字段来源映射

| 字段 | 主要来源 | 辅助来源 |
|------|---------|---------|
| business_goal | 访谈 | 原始需求 |
| real_objective | 访谈（追问） | skill 分析 |
| success_criteria | 访谈 | owner 确认 |
| primary_users | 访谈 | 原始需求 |
| secondary_users | 访谈 | — |
| in_scope | 访谈 | owner 确认 |
| out_of_scope | 访谈 | — |
| core_capabilities | 访谈 | skill 分析 |
| workflows | 访谈 | search |
| inputs | 访谈 | — |
| outputs | 访谈 | — |
| constraints | 访谈 | search（法规） |
| integrations | 访谈 | skill 分析 |
| data_requirements | 访谈 | skill 分析 |
| deployment_constraints | 访谈 | search（技术限制） |
| compliance_requirements | search（法规） | 访谈 |
| security_requirements | search（安全标准） | 访谈 |
| performance_requirements | 访谈 | skill 分析 |
| operational_requirements | 访谈 | — |
| owner_control_points | owner 确认 | — |
| acceptance_tests | 访谈 | owner 确认 |
| assumptions | 访谈 | skill/search |
| risks | 访谈 | skill 分析 |
| open_questions | 访谈 | — |
| skill_invocations | skill 输出 | — |
| search_runs | search 输出 | — |
| evidence_sources | evidence_pack | — |

---

## 三、字段优先级

### P1（阻塞级）

以下字段未填充，**不得生成 requirement_spec**：
- business_goal
- real_objective
- success_criteria
- in_scope / out_of_scope
- acceptance_tests

### P2（高优先级）

以下字段未填充，**不得进入方案层**：
- primary_users
- core_capabilities
- constraints（如有）

### P3（中优先级）

以下字段影响方案质量，但不影响进入方案层：
- workflows
- integrations
- data_requirements
- performance_requirements

### P4（低优先级）

以下字段可后补或留空：
- operational_requirements
- owner_control_points

---

## 四、缺口检测规则

### 自动缺口检测

每次访谈后，系统必须检测：
1. P1 字段是否为空
2. P1 字段回答是否模糊（无法转化为具体规格）
3. P1 回答之间是否矛盾
4. 是否有未关闭的 P1 open_question

### 缺口关闭标准

| 优先级 | 关闭条件 |
|--------|---------|
| P1 | 字段已填充 + 回答清晰 + 无矛盾 |
| P2 | 字段已填充 + owner 确认或 assumption |
| P3 | 字段已填充或明确标记为 not_applicable |
| P4 | 可留空 |

---

## 五、假设转化规则

### 何时转化为 assumption

当以下情况发生时，缺口可转化为 assumption：
1. 用户明确表示某细节不重要
2. 用户表示信任系统判断
3. 追问后用户无法给出明确答案
4. owner 确认可接受 assumption

### Assumption 格式

```
assumption_id: ASSUM-XXX
description: 假设内容描述
source: interview/skill/search/owner
status: pending_confirmation/confirmed/rejected
confirmed_by: owner
confirmed_at: ISO8601
```

---

## 六、版本化

Requirement Information Model 填充状态必须版本化：

```json
{
  "requirement_version": "1.0.0",
  "feature_id": "string",
  "version_history": [
    {
      "version": "1.0.0",
      "updated_at": "ISO8601",
      "updated_by": "system/owner",
      "changes": ["string"]
    }
  ],
  "fields": {
    "business_goal": {
      "value": "string",
      "filled_at": "ISO8601",
      "source": "interview/skill/search",
      "evidence_ref": "string"
    }
  }
}
```

---

*本文件为需求信息模型规范，每次需求分析和文档生成时必须参照。*
