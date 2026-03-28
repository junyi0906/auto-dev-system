# 无限自动开发系统 v2.1 架构总览

> 版本：v2.1（需求层正式加入，形成三段闭环前置治理 + 单主控执行）
> 本文件是系统的核心架构说明，每次设计新 feature 或修改系统结构前必须读取。

---

## 一、版本说明

### v2.0 问题
用户提出需求后直接进入 Plan Generator，缺少"需求澄清与证据收集层"，导致在高复杂度项目中可能基于不完整、不准确、未证实的输入进入方案层，后续即使有高质量闭环也是在错误输入上做加工。

### v2.1 升级
正式补上 **Requirement Layer（需求层）**，形成完整三段闭环前置治理结构：

```
主人终审层
    ↓
需求层（Requirement Layer） ← 【新增】
    ↓
方案层（Plan Layer）
    ↓
任务池层（Task-Pool Layer）
    ↓
执行层（Execution Layer）
```

---

## 二、三段闭环前置治理 + 单主控执行

### 架构图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        主人终审层（Owner Gate）                          │
│            拥有最终裁决权：批准 / major_revision / minor_revision          │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    需求层（Requirement Layer）                    │   │
│  │                        3~5 轮闭环                                │   │
│  │                                                                   │   │
│  │   Requirement Interviewer ──→ Skill Router ──→ Auto Searcher     │   │
│  │          ↓                    ↓                ↓                  │   │
│  │   Requirement Synthesizer ←────────────────────────────────────   │   │
│  │          ↓                                                        │   │
│  │   Requirement Evaluator                                          │   │
│  │          ↓                                                        │   │
│  │   Owner Requirement Review ──→ Requirement Freeze ──→ Plan Enters │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                              ↓                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                     方案层（Plan Layer）                         │   │
│  │                        9 轮闭环                                  │   │
│  │                                                                   │   │
│  │   Plan Generator ──→ Plan Eval-Spec Generator ──→ Plan Evaluator │   │
│  │          ↓                    ↓                    ↓                │   │
│  │   Owner Plan Review ──→ Plan Freeze ──→ Task-Pool Enters          │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                              ↓                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                   任务池层（Task-Pool Layer）                    │   │
│  │                        3 轮闭环                                  │   │
│  │                                                                   │   │
│  │   Task-Pool Generator ──→ Task-Pool Eval-Spec ──→ TP Evaluator  │   │
│  │          ↓                    ↓                    ↓                │   │
│  │   Owner Task-Pool Review ──→ TP Freeze ──→ Execution Enters       │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
├─────────────────────────────────────────────────────────────────────────┤
│                      执行层（Execution Layer）                           │
│                      单主控串行执行                                       │
│          pick_next_task → execute_one_task → verify → done              │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 三、各层职责边界

### 需求层（Requirement Layer）

**目标**：将用户原始需求转化为完整、冻结、获批的正式需求文档

**子角色**：
| 角色 | 职责 |
|------|------|
| Requirement Interviewer | 单问题逐轮访谈，识别缺口 |
| Skill Router | 判断是否需要调用 skill，路由并收集输出 |
| Auto Searcher | 外部知识搜索、项目内部搜索、用户材料搜索 |
| Requirement Synthesizer | 将所有输入汇总为正式需求文档 |
| Requirement Evaluator | 评估需求完整性、一致性、可执行性 |

**输入**：用户原始需求（raw_request）
**输出**：frozen_requirement_spec.md（唯一正式输入）

### 方案层（Plan Layer）

**目标**：基于冻结需求文档生成可实施方案

**子角色**：
| 角色 | 职责 |
|------|------|
| Plan Generator | 生成和重写方案 |
| Plan Eval-Spec Generator | 生成方案评估标准 |
| Plan Evaluator | 按冻结标准评估方案 |

**输入**：frozen_requirement_spec.md
**输出**：frozen_final_plan.md

### 任务池层（Task-Pool Layer）

**目标**：将方案拆解为可执行任务池

**子角色**：
| 角色 | 职责 |
|------|------|
| Task-Pool Generator | 生成和重写任务池 |
| Task-Pool Eval-Spec Generator | 生成任务池评估标准 |
| Task-Pool Evaluator | 按冻结标准评估任务池 |

**输入**：frozen_final_plan.md
**输出**：frozen_final_taskpool.md

### 执行层（Execution Layer）

**目标**：串行执行任务，验证完成

**核心循环**：pick_next_task → execute_one_task → verify → done

**输入**：frozen_final_taskpool.md
**输出**：verified 状态的所有任务

---

## 四、各层输入输出与冻结物

| 层 | 输入 | 输出（冻结物） | 主人审查点 |
|----|------|--------------|-----------|
| 需求层 | raw_request | frozen_requirement_spec.md | requirement_spec_owner_review |
| 方案层 | frozen_requirement_spec.md | frozen_final_plan.md | plan_owner_review |
| 任务池层 | frozen_final_plan.md | frozen_final_taskpool.md | taskpool_owner_review |
| 执行层 | frozen_final_taskpool.md | verified tasks | — |

---

## 五、需求层闭环（3~5 轮）

```
raw_request_registered
    ↓
requirement_interview_round_1（单问题访谈）
    ↓
requirement_gap_analysis（缺口分析）
    ↓
skill_invocation / search_enrichment（如需要）
    ↓
requirement_interview_round_2（如需要）
    ↓
requirement_interview_round_N（如需要）
    ↓
requirement_draft_generated
    ↓
requirement_eval_round_1（需求评估）
    ↓
requirement_eval_round_2（需求评估）
    ↓
requirement_final_validation
    ↓
requirement_spec_owner_review（主人审查需求文档）
    ↓
requirement_spec_frozen（冻结需求文档）
    ↓
frozen_requirement_owner_approved（主人批准冻结需求）
    ↓
plan_layer_enabled → 进入方案层
```

---

## 六、核心铁律

### 需求层铁律

1. **单问题访谈模式**：每次只能问一个问题，不得一次性抛出多个问题
2. **需求文档作为唯一输入**：Plan Generator 只能读取 frozen_requirement_spec.md，不得直接读取原始对话
3. **冻结机制**：需求文档必须经过主人审查并冻结后才能进入方案层
4. **Skill 纳入正式能力**：skill 调用不是可选插件，是需求层的正式组成部分
5. **自动搜索纳入正式能力**：搜索不是可选补充，是需求层的正式组成部分

### 通用铁律

1. **不得跳层**：必须按顺序经历需求层→方案层→任务池层→执行层
2. **门禁保护**：每个出口必须满足对应门禁条件
3. **主人终审不可跳过**：系统评估通过 ≠ 最终批准
4. **状态文件驱动**：所有状态转换必须写入 runtime 文件
5. **快照恢复**：任何中断前必须 snapshot，任何失败前必须 snapshot

---

## 七、Plan Generator 唯一输入切换

### v2.0（旧）
```
用户原始需求 → Plan Generator → 方案候选
```

### v2.1（新）
```
用户原始需求 → Requirement Layer → frozen_requirement_spec.md → Plan Generator → 方案候选
```

**硬性约束**：Plan Generator 在未确认 frozen_requirement_spec.md 存在且已冻结前，不得启动。

---

## 八、变更影响传播

需求冻结后如有变更，必须触发变更影响分析：

| 变更类型 | 影响范围 | 处理方式 |
|---------|---------|---------|
| requirement 变更 | 需重跑需求层 | 回到 requirement_layer |
| plan 变更 | 需重跑方案层 | 回到 plan_layer |
| taskpool 变更 | 需重跑任务池层 | 回到 taskpool_layer |
| task 变更 | 评估影响 | 标记受影响任务，重新验证 |

---

## 九、文件结构

```
workspace/
├── requirements/                    # 需求层文档
│   ├── raw_request.md              # 原始需求登记
│   ├── interview_log.md            # 访谈记录
│   ├── evidence_pack.md            # 证据包
│   ├── requirement_spec.md          # 需求文档（可编辑版）
│   ├── frozen_requirement_spec.md   # 冻结需求文档（正式输入）
│   ├── assumptions_and_risks.md    # 假设与风险
│   ├── open_questions.md           # 开放问题
│   └── requirement_coverage_matrix.md  # 需求覆盖矩阵
│
├── .autodev/
│   ├── requirement_templates/       # 需求层模板
│   ├── runtime/                    # 运行时状态
│   │   ├── raw_request.json
│   │   ├── requirement_interview_state.json
│   │   ├── requirement_evidence_index.json
│   │   ├── requirement_assumptions.json
│   │   ├── requirement_open_questions.json
│   │   ├── requirement_eval_round_state.json
│   │   ├── requirement_freeze_state.json
│   │   └── owner_requirement_review.json
│   └── templates/                  # 原有模板
│
└── scripts/                       # 核心脚本
    ├── register_raw_request.sh
    ├── run_requirement_interview_round.sh
    ├── run_requirement_gap_analysis.sh
    ├── invoke_requirement_skill.sh
    ├── run_requirement_search.sh
    ├── generate_requirement_spec.sh
    ├── run_requirement_eval_round.sh
    ├── submit_requirement_spec_for_owner_review.sh
    ├── freeze_requirement_spec.sh
    ├── run_requirement_final_validation.sh
    └── submit_frozen_requirement_for_owner_review.sh
```

---

## 十、与 v2.0 的兼容性说明

- 方案层 9 轮闭环：**保持不变**
- 任务池层 3 轮闭环：**保持不变**
- 执行层串行执行：**保持不变**
- 主人终审机制：**保持不变**
- 快照恢复机制：**扩展覆盖需求层**
- Handoff 机制：**扩展覆盖需求层**
- 门禁规则：**新增需求层门禁，统一重新编号**

---

*本文件为系统核心架构说明，每次设计新 feature 或修改系统结构前必须读取。*
