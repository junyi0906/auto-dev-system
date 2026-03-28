# Requirement Layer Scripts — 需求层脚本规范

> 本文件定义需求层所有脚本的输入、输出、前置条件、失败处理。
> 版本：v2.1

---

## 一、核心脚本清单

### 1. register_raw_request.sh

**功能**：登记原始需求

**输入**：
- feature_id
- raw_request_text（可通过管道或参数传入）

**输出**：
- `requirements/raw_request.md`
- `runtime/raw_request.json`
- 状态更新

**前置条件**：
- feature_id 不存在于 requirement_state.json

**失败处理**：
- 已存在 raw_request → 报错退出
- 目录不存在 → 创建目录

---

### 2. run_requirement_interview_round.sh

**功能**：执行单问题访谈轮次

**输入**：
- feature_id
- round_no（可选，默认从状态读取）

**输出**：
- 唯一的下一个问题（输出到终端/消息）
- 更新 `requirements/interview_log.md`
- 更新 `runtime/requirement_interview_state.json`

**前置条件**：
- raw_request 已登记
- feature 处于 requirement_interview 状态

**关键约束**：
- **每次只能输出一个问题**
- 不得输出问题列表
- 不得批量提问

**失败处理**：
- 无问题可问 → 结束访谈，进入 gap_analysis
- 状态异常 → 报错退出

---

### 3. run_requirement_gap_analysis.sh

**功能**：分析需求缺口

**输入**：
- feature_id

**输出**：
- 更新的 `runtime/requirement_interview_state.json`（gaps 字段）
- 更新的 `runtime/requirement_open_questions.json`
- 决定是否需要 skill/search

**前置条件**：
- 至少完成 1 轮访谈

---

### 4. invoke_requirement_skill.sh

**功能**：调用 skill 并收集输出

**输入**：
- feature_id
- skill_name（可选，默认自动判断）

**输出**：
- skill 执行结果
- 更新 `requirements/evidence_pack.md`
- 更新 `runtime/requirement_evidence_index.json`

**前置条件**：
- 需求缺口分析完成

**Skill 路由规则**：
```
需要 UI 设计 → ui-ux-pro-max-skill
需要 API 设计 → api-design-skill
需要数据库设计 → database-design-skill
需要安全性分析 → security-analysis-skill
需要性能评估 → performance-skill
需要合规性检查 → compliance-skill
其他 → 通用调研 skill
```

---

### 5. run_requirement_search.sh

**功能**：执行自动搜索

**输入**：
- feature_id
- search_type（external/internal/materials，可选）
- search_query（可选，自动从缺口推断）

**输出**：
- 搜索结果
- 更新 `requirements/evidence_pack.md`
- 更新 `runtime/requirement_evidence_index.json`

**搜索类型**：
| 类型 | 说明 | 触发条件 |
|------|------|---------|
| external | 外部知识搜索 | 需要行业知识/技术规范 |
| internal | 项目内部搜索 | 需要了解现有代码/架构 |
| materials | 用户材料搜索 | 有上传材料/参考文档 |

---

### 6. generate_requirement_spec.sh

**功能**：生成需求文档

**输入**：
- feature_id

**输出**：
- `requirements/requirement_spec.md`
- 更新的 `runtime/requirement_freeze_state.json`

**前置条件**：
- 访谈完成（或明确结束）
- 所有关键缺口已关闭或转化为 assumptions

**需求文档必须包含章节**（见 REQUIREMENT_FILES.md）

---

### 7. run_requirement_eval_round.sh

**功能**：评估需求文档

**输入**：
- feature_id
- round_no（可选）

**输出**：
- 评估结果（pass/partial/fail）
- 问题清单（如有）
- 更新的 `runtime/requirement_eval_round_state.json`

**评估维度**：
| 维度 | 说明 |
|------|------|
| completeness | 完整性（必填字段是否全部填充） |
| consistency | 一致性（目标与约束是否冲突） |
| executability | 可执行性（是否有足够细节支持方案生成） |
| verifiability | 可验证性（是否有明确验收标准） |
| boundary_clarity | 边界清晰度（范围是否明确） |
| risk_explicitness | 风险显式化程度 |

**前置条件**：
- requirement_spec.md 已生成

---

### 8. submit_requirement_spec_for_owner_review.sh

**功能**：提交需求文档供主人审查

**输入**：
- feature_id

**输出**：
- 更新 `runtime/requirement_state.json` 状态为 waiting_owner_requirement_spec_review
- 生成 review package
- 通知主人

**前置条件**：
- requirement_eval_round 完成
- 无阻塞性问题

---

### 9. freeze_requirement_spec.sh

**功能**：冻结需求文档

**输入**：
- feature_id

**输出**：
- `requirements/frozen_requirement_spec.md`
- 更新的 `runtime/requirement_freeze_state.json`
- 更新的 `runtime/requirement_state.json`

**前置条件**：
- 主人批准 requirement_spec.md

**冻结后**：
- requirement_spec.md 不可编辑
- 生成 hash 用于完整性校验

---

### 10. run_requirement_final_validation.sh

**功能**：最终验证

**输入**：
- feature_id

**输出**：
- 验证结果
- 决定是否可以提交冻结

**前置条件**：
- 所有评估轮次完成
- 无阻塞性问题

---

### 11. submit_frozen_requirement_for_owner_review.sh

**功能**：提交冻结需求供主人最终批准

**输入**：
- feature_id

**输出**：
- 更新 `runtime/requirement_state.json` 状态为 waiting_owner_frozen_requirement_approval
- 通知主人

**前置条件**：
- requirement_spec_frozen

---

## 二、脚本与 Runtime 文件交互

| 脚本 | 读取 | 写入 |
|------|------|------|
| register_raw_request.sh | — | raw_request.json, requirement_state.json |
| run_requirement_interview_round.sh | requirement_interview_state.json | interview_log.md, requirement_interview_state.json |
| run_requirement_gap_analysis.sh | requirement_interview_state.json, requirement_open_questions.json | requirement_interview_state.json, requirement_open_questions.json |
| invoke_requirement_skill.sh | requirement_interview_state.json | evidence_pack.md, requirement_evidence_index.json |
| run_requirement_search.sh | requirement_interview_state.json | evidence_pack.md, requirement_evidence_index.json |
| generate_requirement_spec.sh | interview_log.md, evidence_pack.md, *_state.json | requirement_spec.md, requirement_freeze_state.json |
| run_requirement_eval_round.sh | requirement_spec.md, requirement_eval_round_state.json | requirement_eval_round_state.json |
| submit_requirement_spec_for_owner_review.sh | requirement_spec.md | owner_requirement_review.json |
| freeze_requirement_spec.sh | requirement_spec.md | frozen_requirement_spec.md, requirement_freeze_state.json |
| submit_frozen_requirement_for_owner_review.sh | frozen_requirement_spec.md | owner_requirement_review.json |

---

## 三、脚本执行时机

| 时机 | 脚本 |
|------|------|
| 收到原始需求 | register_raw_request.sh |
| 每轮访谈 | run_requirement_interview_round.sh |
| 访谈后缺口分析 | run_requirement_gap_analysis.sh |
| 需要补充能力 | invoke_requirement_skill.sh / run_requirement_search.sh |
| 访谈完成 | generate_requirement_spec.sh |
| 每轮评估 | run_requirement_eval_round.sh |
| 最终验证 | run_requirement_final_validation.sh |
| 提交主人审查 | submit_requirement_spec_for_owner_review.sh |
| 主人批准 | freeze_requirement_spec.sh |
| 提交冻结批准 | submit_frozen_requirement_for_owner_review.sh |

---

## 四、Handoff 触发时机

以下脚本执行后必须触发 handoff：

1. `run_requirement_interview_round.sh`（每轮完成后）
2. `run_requirement_gap_analysis.sh`
3. `invoke_requirement_skill.sh`
4. `run_requirement_search.sh`
5. `generate_requirement_spec.sh`
6. `submit_requirement_spec_for_owner_review.sh`
7. `submit_frozen_requirement_for_owner_review.sh`

---

## 五、Snapshot 触发时机

以下脚本执行后必须触发 snapshot：

1. `register_raw_request.sh`（进入需求层前）
2. `run_requirement_interview_round.sh`（每轮完成后）
3. `generate_requirement_spec.sh`（需求文档生成后）
4. `freeze_requirement_spec.sh`（冻结前）

---

## 六、门禁检查

每个脚本必须在执行前检查相关门禁：

| 脚本 | 必须检查的门禁 |
|------|--------------|
| register_raw_request.sh | G-R1 |
| run_requirement_interview_round.sh | G-R1, G-R2 |
| run_requirement_gap_analysis.sh | G-R3 |
| invoke_requirement_skill.sh | G-R4 |
| run_requirement_search.sh | G-R5 |
| generate_requirement_spec.sh | G-R3, G-R4, G-R5 |
| run_requirement_eval_round.sh | G-R6 |
| submit_requirement_spec_for_owner_review.sh | G-R7 |
| freeze_requirement_spec.sh | G-R8 |
| submit_frozen_requirement_for_owner_review.sh | G-R9 |

---

*本文件为需求层脚本规范，每次执行需求层脚本前必须读取。*
