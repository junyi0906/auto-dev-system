# 评估对象分类规则

> version: 1.0.0
> 创建时间: 2026-03-28T03:54:00Z

---

## 一、评估对象类型定义

### 1. framework_feature

**定义**：Auto-Dev 系统本身的开发 feature

**示例**：
- 新增门禁规则
- 修改状态机
- 新增运行时文件
- 升级评估器架构
- 优化治理机制

**特征**：
- 位于 `.autodev/` 目录
- 影响系统治理能力
- 需要框架治理脚本检查

---

### 2. business_system_feature

**定义**：使用 Auto-Dev 系统开发的业务系统

**示例**：
- CGA-001（CGA 老年综合评估系统）
- 电商系统
- 医院信息系统
- 任何业务领域应用

**特征**：
- 位于 `specs/` 或 `requirements/` 目录
- 不涉及 Auto-Dev 框架本身
- 需要业务系统评估标准

---

### 3. hybrid_feature

**定义**：同时包含框架开发和业务系统开发的 feature

**示例**：
- 为特定业务系统定制 Auto-Dev 功能
- 框架能力增强以支持特定业务需求

**特征**：
- 需要同时检查框架治理 + 业务系统设计
- 需要混合评估标准

---

## 二、评估对象识别流程

```
收到 feature_id
    ↓
检查 feature 路径
    ↓
/.autodev/ → framework_feature
/specs/ 或 /requirements/ → business_system_feature
    ↓
如为 hybrid，检查是否包含框架修改
    ↓
确定 feature_type
    ↓
加载对应评估标准
```

---

## 三、feature_type 识别规则

| 路径 | feature_type | 评估标准集 |
|------|-------------|-----------|
| `.autodev/runtime/*.json` | framework_feature | Framework Governance Checks |
| `.autodev/specs/<id>/spec.md` | business_system_feature | Business System Plan Checks |
| `requirements/*.md` | business_system_feature | Business System Plan Checks |
| `.autodev/scripts/*.sh` | framework_feature | Framework Governance Checks |
| `scripts/*.sh`（业务脚本） | business_system_feature | Business System Plan Checks |

---

## 四、domain 识别规则

当 feature_type = business_system_feature 时，需进一步识别业务领域：

| 关键词 | domain | 专用评估标准 |
|--------|--------|-------------|
| 医疗/医院/CGA/评估 | medical | Medical Business System Plan Checks |
| 电商/购物/订单 | ecommerce | Ecommerce Business System Plan Checks |
| 金融/银行/支付 | fintech | Fintech Business System Plan Checks |
| 教育/课程/学习 | edtech | EdTech Business System Plan Checks |
| 其他 | generic | Business System Plan Checks（通用） |

---

## 五、CGA-001 分类结果

| 项目 | 值 |
|------|---|
| feature_id | CGA-001 |
| feature_type | business_system_feature |
| domain | medical |
| 评估标准集 | Medical Business System Plan Checks |

---

## 六、实施要求

1. **评估前必读**：每次执行 `run_plan_eval_round.sh` 前必须先读取本文件
2. **类型检测**：必须在评估前确定 feature_type 和 domain
3. **标准加载**：根据类型加载对应评估标准，不得混用
4. **缺陷归档**：如发现类型误判，归档到 `.autodev/evaluator_defects/`
