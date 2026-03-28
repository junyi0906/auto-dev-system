# Requirement Eval-Spec — 需求评估标准

> 版本：v1.0.0
> 冻结后不得修改

---

## 评估维度

### 1. 完整性（Completeness）

| 维度 | 权重 | 说明 |
|------|------|------|
| 必填字段填充率 | 20% | Requirement Information Model 必填字段是否全部填充 |
| P1 缺口关闭率 | 15% | 高优先级缺口是否已关闭 |
| 假设覆盖率 | 5% | 关键假设是否已显式化 |

### 2. 一致性（Consistency）

| 维度 | 权重 | 说明 |
|------|------|------|
| 目标-约束一致性 | 10% | 业务目标与约束条件是否矛盾 |
| 范围边界一致性 | 10% | 范围内外是否明确且不冲突 |
| 用户-需求一致性 | 5% | 用户描述与核心能力是否匹配 |

### 3. 可执行性（Executability）

| 维度 | 权重 | 说明 |
|------|------|------|
| 方案生成支撑度 | 15% | 需求文档是否提供足够信息生成方案 |
| 技术可行性 | 5% | 是否有明确技术可行性判断 |

### 4. 可验证性（Verifiability）

| 维度 | 权重 | 说明 |
|------|------|------|
| 验收标准明确度 | 10% | 验收标准是否可独立验证 |
| 成功标准可测度 | 5% | 成功标准是否可以量化测量 |

### 5. 边界清晰度（Boundary Clarity）

| 维度 | 权重 | 说明 |
|------|------|------|
| 范围边界清晰度 | 5% | 范围内外是否清晰可辨 |
| 依赖边界清晰度 | 5% | 外部依赖是否明确 |

### 6. 风险显式化程度（Risk Explicitness）

| 维度 | 权重 | 说明 |
|------|------|------|
| 风险识别率 | 5% | 主要风险是否已识别并记录 |
| 假设确认率 | 5% | 关键假设是否已确认或待确认 |

---

## 评分标准

| 评分 | 含义 |
|------|------|
| 90-100 | 优秀，无需修改即可进入方案层 |
| 75-89 | 良好，有 minor 问题需要修复 |
| 60-74 | 一般，有 major 问题需要修复 |
| <60 | 不足，需要重新进行需求收集 |

---

## 问题分类

### 阻塞性问题（Major）

- 核心目标不明确
- 范围边界模糊导致无法生成方案
- 关键假设未确认且可能影响方案方向
- 验收标准完全缺失

### 重要问题（Minor）

- 部分字段填充不完整
- 风险识别不全
- 部分边界不够清晰

### 建议性问题（Suggestion）

- 优化措辞
- 补充说明
- 完善证据

---

## 输出格式

```json
{
  "eval_result": {
    "completeness": {"score": 0-100, "weighted": 0-100},
    "consistency": {"score": 0-100, "weighted": 0-100},
    "executability": {"score": 0-100, "weighted": 0-100},
    "verifiability": {"score": 0-100, "weighted": 0-100},
    "boundary_clarity": {"score": 0-100, "weighted": 0-100},
    "risk_explicitness": {"score": 0-100, "weighted": 0-100},
    "total_score": 0-100
  },
  "issues": [
    {
      "type": "major/minor/suggestion",
      "category": "completeness/consistency/...",
      "description": "string",
      "recommendation": "string",
      "blocking": true/false
    }
  ],
  "verdict": "pass/partial/fail",
  "summary": "string"
}
```
