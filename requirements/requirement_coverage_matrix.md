# 需求覆盖矩阵（Requirement Coverage Matrix）

> feature_id: __FEATURE_ID__
> 版本: 1.0.0
> 最后更新: __TIMESTAMP__

---

## 字段覆盖状态

### 必填字段

| 字段 | 填充状态 | 来源 | 证据引用 | 备注 |
|------|---------|------|---------|------|
| business_goal | filled/empty/partially_filled | interview/... |  |  |
| real_objective | filled/empty/partially_filled | interview/... |  |  |
| success_criteria | filled/empty/partially_filled | interview/... |  |  |
| primary_users | filled/empty/partially_filled | interview/... |  |  |
| in_scope | filled/empty/partially_filled | interview/... |  |  |
| out_of_scope | filled/empty/partially_filled | interview/... |  |  |
| core_capabilities | filled/empty/partially_filled | interview/... |  |  |
| acceptance_tests | filled/empty/partially_filled | interview/... |  |  |

### 条件必填字段

| 字段 | 条件 | 填充状态 | 来源 | 证据引用 |
|------|------|---------|------|---------|
| secondary_users | 有次要用户时 |  |  |  |
| workflows | 有业务流程时 |  |  |  |
| inputs | 有输入时 |  |  |  |
| outputs | 有输出时 |  |  |  |
| constraints | 有约束时 |  |  |  |
| integrations | 有集成需求时 |  |  |  |
| data_requirements | 有数据需求时 |  |  |  |
| deployment_constraints | 有部署约束时 |  |  |  |
| compliance_requirements | 有合规需求时 |  |  |  |
| security_requirements | 有安全需求时 |  |  |  |
| performance_requirements | 有性能需求时 |  |  |  |
| operational_requirements | 有运维需求时 |  |  |  |

### 辅助字段

| 字段 | 填充状态 | 来源 | 证据引用 |
|------|---------|------|---------|
| owner_control_points |  |  |  |
| assumptions |  |  |  |
| risks |  |  |  |
| open_questions |  |  |  |
| skill_invocations |  |  |  |
| search_runs |  |  |  |
| evidence_sources |  |  |  |

---

## 覆盖完整性统计

| 类别 | 必填 | 已填 | 填充率 |
|------|-----|------|-------|
| 必填字段 | 8 | N | XX% |
| 条件必填字段 | N/A | N | - |
| 辅助字段 | 7 | N | XX% |

---

## 缺口摘要

（需要补充的字段列表）

---

*本文件由 Requirement Synthesizer 维护，在需求分析过程中持续更新。*
