# 评估标准加载机制

> version: 1.0.0
> 创建时间: 2026-03-28T03:54:00Z

---

## 一、评估标准加载流程

```
run_plan_eval_round.sh <feature_id> <round_no>
    ↓
读取 feature-type-rules.md
    ↓
识别 feature_type（framework/business/hybrid）
    ↓
识别 domain（如为 business）
    ↓
加载对应评估标准集
    ↓
执行评估
```

---

## 二、评估标准集分类

### 1. Framework Governance Checks

**适用**：framework_feature

**检查项**：
- 门禁规则完整性
- 状态机正确性
- 运行时文件规范性
- 脚本存在性（recover.sh 等）
- 快照恢复机制
- Handoff 机制

---

### 2. Business System Plan Checks

**适用**：business_system_feature（通用领域）

**检查项**：
- 架构完整性
- 功能覆盖度
- 数据模型正确性
- 接口设计
- 安全设计
- 性能设计
- 可测试性

---

### 3. Medical Business System Plan Checks

**适用**：business_system_feature + domain=medical

**检查项**：
- 架构完整性
- 功能覆盖度（医疗业务）
- 数据安全合规（HIPAA/中国医疗法规）
- AI能力设计（语音/ASR/影像）
- 三端联动设计
- Agent架构
- 适老化设计
- HIS集成设计
- 随访管理设计
- 风险预警设计

---

### 4. Ecommerce Business System Plan Checks

**适用**：business_system_feature + domain=ecommerce

**检查项**：
- 订单流程完整性
- 支付集成
- 库存管理
- 用户系统
- 促销机制

---

### 5. Hybrid Plan Checks

**适用**：hybrid_feature

**检查项**：
- Framework Governance Checks（框架部分）
- Business System Plan Checks（业务部分）
- 两者一致性

---

## 三、标准加载配置文件

```json
{
  "feature_id": "CGA-001",
  "feature_type": "business_system_feature",
  "domain": "medical",
  "evaluation_standard": "Medical Business System Plan Checks",
  "loaded_at": "2026-03-28T03:54:00Z"
}
```

---

## 四、实施要求

1. **加载优先级**：
   - domain 专用标准 > 通用业务标准 > 框架标准
   - 不得加载无关标准集

2. **标准隔离**：
   - framework_feature 不得使用 business_system 标准
   - business_system_feature 不得使用 framework 标准
   - domain 专用标准优先于通用标准

3. **缺陷检测**：
   - 如发现加载了错误的评估标准，立即归档为 evaluator defect

---

## 五、CGA-001 加载结果

```json
{
  "feature_id": "CGA-001",
  "feature_type": "business_system_feature",
  "domain": "medical",
  "evaluation_standard": "Medical Business System Plan Checks",
  "loaded_at": "2026-03-28T03:54:00Z"
}
```

**加载的检查项**：
- 架构完整性（医疗三端）
- AI能力设计（语音评估）
- 数据安全合规
- Agent架构
- 适老化设计
- HIS集成设计
- 随访管理设计
- 风险预警设计

**不加载的检查项**：
- recover.sh 等框架脚本（不适用）
- fault_injection.sh 等框架工具（不适用）
- owner_decision_replay.py 等框架治理（不适用）
