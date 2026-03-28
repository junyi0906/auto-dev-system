# Plan Eval-Spec — 方案评估标准

> 由 Plan Eval-Spec Generator 生成，用于评估方案候选的质量。
> 此文件经主人确认后必须冻结，评估过程中不得修改。

## 元信息

| 字段 | 值 |
|------|---|
| feature_id | |
| version | |
| generated_at | |
| generated_by | Plan Eval-Spec Generator |
| frozen | false |
| frozen_at | （确认后填写） |
| frozen_by | owner |

---

## 评估维度与标准

### 1. [维度名称]

**标准**：描述此维度的评估标准
**通过条件**：此维度必须满足的具体条件
**权重**：critical / major / minor

---

## 评分规则

- 所有 critical 维度必须通过
- 超过 1 个 major 维度未通过 → 整体 fail
- 1 个 major + 若干 minor → 整体 partial（可重写修复）
- 全部 minor → 整体 partial（可选重写）

---

## 问题分类

| 类别 | 说明 |
|------|------|
| correctness | 方案正确性 |
| completeness | 完整性 |
| consistency | 一致性 |
| testability | 可测试性 |
| maintainability | 可维护性 |
| security | 安全性 |
| performance | 性能 |

---

## 严重程度定义

| 级别 | 定义 |
|------|------|
| critical | 导致系统不可用或严重安全风险 |
| major | 功能不完整或用户体验严重受损 |
| minor | 非关键问题，不影响核心功能 |
