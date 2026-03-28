# Change Impact Rules — 变更影响规则

> 版本：v2.1（需求层变更规则）

---

## 一、变更类型定义

### 需求层变更类型

| 类型 | 定义 | 影响范围 |
|------|------|---------|
| requirement_minor | 文字修正、格式调整、不影响理解和方案方向 | 仅需求文档 |
| requirement_major | 核心目标改变、范围边界变化、成功标准修改 | 需重跑需求层闭环 |
| requirement_scope_only | 仅范围内外调整 | 评估影响，可能需要方案层重评估 |

### 方案层变更类型

| 类型 | 定义 | 影响范围 |
|------|------|---------|
| plan_minor | 实现细节调整、不影响架构和任务结构 | 仅方案文档 |
| plan_major | 架构变化、方案方向根本改变 | 需重跑方案层闭环 |

### 任务池层变更类型

| 类型 | 定义 | 影响范围 |
|------|------|---------|
| taskpool_minor | 任务拆分合并、不影响执行顺序 | 仅任务池 |
| taskpool_major | 执行流程根本改变 | 需重跑任务池层闭环 |

---

## 二、需求层变更影响矩阵

### 需求变更后影响评估

| 变更类型 | 影响层 | 处理方式 |
|---------|--------|---------|
| requirement_minor | 无 | 记录变更，解冻 → 修改 → 重新冻结 |
| requirement_major | 需求层 + 方案层 | 回到需求层，重新生成 frozen_requirement_spec.md |
| requirement_scope_only | 需求层 + 方案层（评估） | 评估影响，决定是否重跑方案层 |

### 需求变更判断流程

```
需求变更请求
    ↓
判断变更类型
    ├── 仅文字修正 → requirement_minor
    ├── 核心目标/范围/成功标准变化 → requirement_major
    └── 仅范围内外调整 → requirement_scope_only
    ↓
根据类型执行对应处理
```

---

## 三、需求变更后处理流程

### requirement_minor

1. 解冻 requirement_spec.md（unfreeze）
2. 修改文档
3. 重新生成 frozen_requirement_spec.md
4. 主人重新批准

### requirement_major

1. 记录变更内容
2. 回到 requirement_interview_round_N
3. 重新进行需求访谈（如需要）
4. 重新生成 requirement_spec.md
5. 重新执行需求层评估
6. 重新冻结
7. 主人重新批准
8. 通知方案层：需求已变更，方案可能需要重新评估

### requirement_scope_only

1. 更新 requirement_spec.md
2. 评估对方案层的影响：
   - 如不影响当前方案 → 记录，继续执行
   - 如影响当前方案 → 通知方案层重新评估

---

## 四、方案层变更影响矩阵

### 方案变更后影响评估

| 变更类型 | 影响层 | 处理方式 |
|---------|--------|---------|
| plan_minor | 无 | 记录变更 |
| plan_major | 方案层 + 任务池层 | 回到方案层闭环 |
| task_level | 执行层 | 标记受影响任务 |

### 方案变更后处理流程

1. 记录变更内容
2. 判断变更类型
3. 根据类型执行对应处理
4. 通知下游层

---

## 五、Invalidated / Suspect / Reopen 标记规则

### 变更影响的标记

| 标记 | 含义 | 触发条件 |
|------|------|---------|
| invalidated | 已失效 | 依赖的底层变更导致其无效 |
| suspect | 可疑 | 可能受影响，需重新验证 |
| reopen | 重新打开 | 需要重新执行 |

### 标记规则

**需求层变更时**：
- 方案层：所有 plan → suspect
- 任务池层：所有 taskpool → suspect
- 执行层：所有 pending tasks → suspect

**方案层变更时**：
- 任务池层：相关 taskpool → invalidated
- 执行层：相关 tasks → invalidated

**任务池层变更时**：
- 执行层：相关 tasks → invalidated

---

## 六、变更审计

### 必须记录的变更

1. 变更内容
2. 变更原因
3. 变更类型判定
4. 影响范围
5. 处理方式
6. 处理结果
7. 变更时间
8. 变更人

### 变更日志位置

```
.requirements/
├── requirement_spec.md
│   └── ## 变更历史
├── change_log.md          # 变更日志
└── impact_assessment.md   # 影响评估
```

---

## 七、变更传播规则

```
需求变更
    ↓
需求层影响评估
    ↓
├── requirement_minor → 更新文档，重新冻结
└── requirement_major → 回到需求层闭环
    ↓
方案层影响评估
    ↓
├── plan_minor_impact → 记录，继续执行
└── plan_major_impact → 回到方案层闭环
    ↓
任务池层影响评估
    ↓
├── taskpool_minor_impact → 记录，继续执行
└── taskpool_major_impact → 回到任务池层闭环
    ↓
执行层标记
    ↓
标记 affected tasks → suspect
```

---

*本文件为变更影响规则，每次处理变更时必须读取。*
