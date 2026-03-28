#!/bin/bash
# check_gate.sh - 门禁检查函数库
# 用法: source scripts/check_gate.sh && check_gate <feature_id> <gate_id>

WORKSPACE="/Users/mima1234/.openclaw/workspace"

check_gate() {
  local FEATURE_ID="$1"
  local GATE_ID="$2"
  local RESULT=0

  case "$GATE_ID" in
    # ========== 需求层门禁 ==========
    G24)
      # raw_request_registered
      if [ ! -f "$WORKSPACE/.autodev/runtime/raw_request.json" ]; then
        echo "[GATE $GATE_ID] FAIL: raw_request.json 不存在"
        return 1
      fi
      ;;

    G25)
      # interview_protocol_breach
      local INTERVIEW_STATE="$WORKSPACE/.autodev/runtime/requirement_interview_state.json"
      if [ -f "$INTERVIEW_STATE" ]; then
        local LAST_ANSWERED=$(grep -o '"answered"[[:space:]]*:[[:space:]]*[^,}]*' "$INTERVIEW_STATE" 2>/dev/null | head -1 | grep -o 'true\|false' || echo "true")
        local LAST_RECORDED=$(grep -o '"answer_recorded"[[:space:]]*:[[:space:]]*[^,}]*' "$INTERVIEW_STATE" 2>/dev/null | head -1 | grep -o 'true\|false' || echo "true")
        if [ "$LAST_ANSWERED" == "false" ] || [ "$LAST_RECORDED" == "false" ]; then
          echo "[GATE $GATE_ID] FAIL: 访谈协议违规 - 上轮回答未记录"
          return 1
        fi
      fi
      ;;

    G26)
      # critical_gap_filled - P1 缺口未关闭
      local COVERAGE="$WORKSPACE/requirements/requirement_coverage_matrix.md"
      if [ -f "$COVERAGE" ]; then
        local P1_EMPTY=$(grep -E "business_goal|real_objective|success_criteria" "$COVERAGE" 2>/dev/null | grep -c "empty" || echo "0")
        if [ "$P1_EMPTY" -gt 0 ]; then
          echo "[GATE $GATE_ID] FAIL: P1 字段存在空缺"
          return 1
        fi
      fi
      ;;

    G27)
      # required_skill_invoked
      local EVIDENCE="$WORKSPACE/.autodev/runtime/requirement_evidence_index.json"
      if [ -f "$EVIDENCE" ]; then
        local SKILL_COUNT=$(grep -o '"type"[[:space:]]*:[[:space:]]*"skill"' "$EVIDENCE" 2>/dev/null | wc -l || echo "0")
        if [ "$SKILL_COUNT" -eq 0 ]; then
          echo "[GATE $GATE_ID] FAIL: 需要 skill 但未执行"
          return 1
        fi
      fi
      ;;

    G28)
      # required_search_done
      local EVIDENCE="$WORKSPACE/.autodev/runtime/requirement_evidence_index.json"
      if [ -f "$EVIDENCE" ]; then
        local SEARCH_COUNT=$(grep -o '"type"[[:space:]]*:[[:space:]]*"search"' "$EVIDENCE" 2>/dev/null | wc -l || echo "0")
        if [ "$SEARCH_COUNT" -eq 0 ]; then
          echo "[GATE $GATE_ID] FAIL: 需要搜索但未执行"
          return 1
        fi
      fi
      ;;

    G29)
      # requirement_spec_generated
      if [ ! -f "$WORKSPACE/requirements/requirement_spec.md" ]; then
        echo "[GATE $GATE_ID] FAIL: requirement_spec.md 不存在"
        return 1
      fi
      ;;

    G30)
      # requirement_eval_complete
      local EVAL_STATE="$WORKSPACE/.autodev/runtime/requirement_eval_round_state.json"
      if [ -f "$EVAL_STATE" ]; then
        local CURRENT_ROUND=$(grep -o '"current_round"[[:space:]]*:[[:space:]]*[0-9]*' "$EVAL_STATE" 2>/dev/null | grep -o '[0-9]*' || echo "0")
        if [ "$CURRENT_ROUND" -lt 1 ]; then
          echo "[GATE $GATE_ID] FAIL: 需求评估未完成"
          return 1
        fi
      else
        echo "[GATE $GATE_ID] FAIL: 需求评估状态文件不存在"
        return 1
      fi
      ;;

    G31)
      # requirement_spec_owner_reviewed
      local OWNER_REVIEW="$WORKSPACE/.autodev/runtime/owner_requirement_review.json"
      if [ -f "$OWNER_REVIEW" ]; then
        local SPEC_STATUS=$(grep -o '"status"[[:space:]]*:[[:space:]]*"[^"]*"' "$OWNER_REVIEW" 2>/dev/null | head -1 | grep -o '"[^"]*"$' | tr -d '"' || echo "pending")
        if [ "$SPEC_STATUS" != "approved" ]; then
          echo "[GATE $GATE_ID] FAIL: 主人尚未批准 requirement_spec (status: $SPEC_STATUS)"
          return 1
        fi
      else
        echo "[GATE $GATE_ID] FAIL: 主人审查记录不存在"
        return 1
      fi
      ;;

    G32)
      # frozen_requirement_approved
      local OWNER_REVIEW="$WORKSPACE/.autodev/runtime/owner_requirement_review.json"
      if [ -f "$OWNER_REVIEW" ]; then
        local FREEZE_STATUS=$(grep -o '"status"[[:space:]]*:[[:space:]]*"[^"]*"' "$OWNER_REVIEW" 2>/dev/null | tail -1 | grep -o '"[^"]*"$' | tr -d '"' || echo "pending")
        if [ "$FREEZE_STATUS" != "approved" ]; then
          echo "[GATE $GATE_ID] FAIL: 主人尚未批准冻结需求 (status: $FREEZE_STATUS)"
          return 1
        fi
      else
        echo "[GATE $GATE_ID] FAIL: 主人审查记录不存在"
        return 1
      fi
      ;;

    G33)
      # frozen_requirement_valid - 最关键门禁
      local FROZEN_SPEC="$WORKSPACE/requirements/frozen_requirement_spec.md"
      local FREEZE_STATE="$WORKSPACE/.autodev/runtime/requirement_freeze_state.json"
      local OWNER_REVIEW="$WORKSPACE/.autodev/runtime/owner_requirement_review.json"

      # 检查文件存在
      if [ ! -f "$FROZEN_SPEC" ]; then
        echo "[GATE $GATE_ID] FAIL: frozen_requirement_spec.md 不存在"
        return 1
      fi

      # 检查冻结状态
      if [ -f "$FREEZE_STATE" ]; then
        local FREEZE_STATUS=$(grep -o '"freeze_status"[[:space:]]*:[[:space:]]*"[^"]*"' "$FREEZE_STATE" 2>/dev/null | grep -o '"[^"]*"$' | tr -d '"' || echo "none")
        if [ "$FREEZE_STATUS" != "frozen" ]; then
          echo "[GATE $GATE_ID] FAIL: frozen_requirement_spec.md 未冻结 (status: $FREEZE_STATUS)"
          return 1
        fi
      else
        echo "[GATE $GATE_ID] FAIL: requirement_freeze_state.json 不存在"
        return 1
      fi

      # 检查主人最终批准
      if [ -f "$OWNER_REVIEW" ]; then
        local FINAL_APPROVAL=$(grep -o '"status"[[:space:]]*:[[:space:]]*"[^"]*"' "$OWNER_REVIEW" 2>/dev/null | tail -1 | grep -o '"[^"]*"$' | tr -d '"' || echo "pending")
        if [ "$FINAL_APPROVAL" != "approved" ]; then
          echo "[GATE $GATE_ID] FAIL: 冻结需求未经主人最终批准 (status: $FINAL_APPROVAL)"
          return 1
        fi
      else
        echo "[GATE $GATE_ID] FAIL: owner_requirement_review.json 不存在"
        return 1
      fi
      ;;

    # ========== 方案层门禁 ==========
    G4)
      if [ ! -f "$WORKSPACE/.autodev/runtime/plan_eval_config.json" ]; then
        echo "[GATE $GATE_ID] FAIL: 方案评估标准未生成"
        return 1
      fi
      ;;

    G6)
      local PLAN_STATE="$WORKSPACE/.autodev/runtime/plan_eval_round_state.json"
      if [ -f "$PLAN_STATE" ]; then
        local SPEC_FROZEN=$(grep -o '"spec_frozen"[[:space:]]*:[[:space:]]*[^,}]*' "$PLAN_STATE" 2>/dev/null | grep -o 'true\|false' || echo "false")
        if [ "$SPEC_FROZEN" != "true" ]; then
          echo "[GATE $GATE_ID] FAIL: 方案评估标准未冻结"
          return 1
        fi
      fi
      ;;

    # ========== 默认 ==========
    *)
      echo "[GATE $GATE_ID] UNKNOWN gate"
      return 1
      ;;
  esac

  echo "[GATE $GATE_ID] PASS"
  return 0
}

# 如果直接执行此脚本而非 source，则运行测试
if [ "${BASH_SOURCE[0]}" == "${0}" ]; then
  echo "check_gate.sh - 门禁检查函数库"
  echo "用法: source scripts/check_gate.sh && check_gate <feature_id> <gate_id>"
  echo ""
  echo "支持的门禁:"
  echo "  需求层: G24-G33"
  echo "  方案层: G4, G6"
fi
