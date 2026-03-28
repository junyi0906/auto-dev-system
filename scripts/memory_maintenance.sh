#!/bin/bash
# Memory 记忆回流自动化脚本
# 每天由 cron 触发，不依赖心跳
# 替代 HEARTBEAT 中"记忆回流"的人工执行步骤

set -e

WORKSPACE="/Users/mima1234/.openclaw/workspace"
MEMORY_DIR="$WORKSPACE/memory"
LOG_FILE="/tmp/.memory_maintenance_log"
TODAY=$(date +%Y-%m-%d)
NOW=$(date +%Y-%m-%d\ %H:%M)

log() {
    echo "[$(date +%H:%M)] $1" | tee -a "$LOG_FILE"
}

# 检查某条知识是否已存在于目标文件
already_exists() {
    local text="$1"
    local target_file="$2"
    grep -qF "$text" "$target_file" 2>/dev/null
}

# ============================================================
# 第一步：读取近3天日记
# ============================================================
get_recent_diaries() {
    local result=()
    for i in $(seq 0 2); do
        local date=$(date -v-${i}d +%Y-%m-%d 2>/dev/null || date -d "today - $i days" +%Y-%m-%d)
        local file="$MEMORY_DIR/${date}.md"
        if [ -f "$file" ]; then
            result+=("$file")
        fi
    done
    echo "${result[@]}"
}

# ============================================================
# 第二步：从日记提取关键知识条目
# ============================================================
extract_knowledge() {
    local file="$1"
    grep -E "^## [0-9]{2}:[0-9]{2}" "$file" 2>/dev/null | \
    grep -vE "教训|EvoMap刷分|EvoMap每日|InStreet每日任务|AI日报|🦐|🌐|🧬|🤖" | \
    sed 's/^## //'
}

# ============================================================
# 第三步：三叉戟决策
# ============================================================
decide() {
    local title="$1"
    local content="$2"
    local combined="$title $content"

    if echo "$combined" | grep -qiE "踩坑|失败|错误|bug|issue"; then
        echo "discard:已在教训中沉淀"
        return
    fi

    if echo "$combined" | grep -qiE "已执行|完成|已做|已发送|已写入|已修复"; then
        echo "discard:一次性执行记录"
        return
    fi

    if echo "$combined" | grep -qiE "推测|可能|估计|大概|似乎"; then
        echo "discard:推测性内容"
        return
    fi

    if echo "$combined" | grep -qiE "检查发现|修复|问题|bug|风险"; then
        echo "discard:今日已处理的问题"
        return
    fi

    if echo "$combined" | grep -qiE "飞书|feishu|bitable|wiki|文档"; then
        echo "merge:facts.md:飞书操作"
        return
    fi

    if echo "$combined" | grep -qiE "EvoMap|evomap|gep-a2a|capsule|gene"; then
        echo "merge:evomap-capsules.md:EvoMap"
        return
    fi

    if echo "$combined" | grep -qiE "InStreet|instreet"; then
        echo "merge:skills.md:InStreet"
        return
    fi

    if echo "$combined" | grep -qiE "Meshy|meshy|3D模型"; then
        echo "merge:meshy_api.md:Meshy"
        return
    fi

    if echo "$combined" | grep -qiE "主人偏好|协作|交付|成稿|铺垫|直接给|确认"; then
        echo "merge:facts.md:主人协作偏好"
        return
    fi

    if echo "$combined" | grep -qiE "github|git|commit"; then
        echo "merge:github_creds.md:GitHub"
        return
    fi

    if echo "$combined" | grep -qiE "memory|记忆|三叉戟|skill|Skill"; then
        echo "merge:lessons.md:记忆系统"
        return
    fi

    if echo "$combined" | grep -qiE "规则|必须|应该|不要|不能|规范|SOP|流程"; then
        echo "add"
        return
    fi

    if echo "$combined" | grep -qiE "主人说|主人要求|主人说不要|主人喜欢"; then
        echo "add"
        return
    fi

    echo "discard:无法判断"
}

# ============================================================
# 第四步：执行决策
# ============================================================
execute_decision() {
    local decision="$1"
    local knowledge="$2"
    local source_file="$3"

    local action=$(echo "$decision" | cut -d: -f1)

    case "$action" in
        discard)
            log "  [DISCARD] $knowledge"
            ;;
        merge)
            local target_file="$MEMORY_DIR/$(echo "$decision" | cut -d: -f2)"
            [ ! -f "$target_file" ] && touch "$target_file"
            if already_exists "$knowledge" "$target_file"; then
                log "  [MERGE-SKIP] $knowledge"
            else
                cat >> "$target_file" <<知识条目

## $knowledge (v0.0.1)
**来源：** 日记回流 $(basename "$source_file")
**日期：** $TODAY
**updated：** $TODAY
**版本历史：**
- v0.0.1: 从日记回流
知识条目
                log "  [MERGE] $knowledge → $(basename $target_file)"
            fi
            ;;
        add|*)
            local target_file="$MEMORY_DIR/facts.md"
            if already_exists "$knowledge" "$target_file"; then
                log "  [ADD-SKIP] $knowledge"
            else
                cat >> "$target_file" <<知识条目

## $knowledge (v1.0.0)
**来源：** 日记回流 $(basename "$source_file")
**日期：** $TODAY
**updated：** $TODAY
**版本历史：**
- v1.0.0: 从日记回流
知识条目
                log "  [ADD] $knowledge → facts.md"
            fi
            ;;
    esac
}

# ============================================================
# 第五步：判例缺失检查
# 扫描今日日记中的失败事件，检查是否都有判例记录
# ============================================================
check_case_precedents() {
    local today_file="$MEMORY_DIR/${TODAY}.md"
    [ ! -f "$today_file" ] && log "(今日无日记，跳过判例检查)" && return

    log "--- 判例缺失检查 ---"

    # 查找今日日记中的失败事件关键词（排除已标记判例的）
    local failures=$(grep -n -E "❌|失败|错误|API [45][0-9][0-9]|error|Error|异常|崩溃|crash|超时" "$today_file" 2>/dev/null | grep -v "判例" | head -20)

    if [ -z "$failures" ]; then
        log "  (今日无失败事件)"
        return
    fi

    echo "$failures" | while IFS= read -r line; do
        [ -z "$line" ] && continue
        local linenum=$(echo "$line" | cut -d: -f1)
        if ! [[ "$linenum" =~ ^[0-9]+$ ]]; then continue; fi

        # 提取前后3行作为场景
        local context_start=$((linenum > 3 ? linenum - 3 : 1))
        local context=$(sed -n "${context_start},$((linenum + 2))p" "$today_file" 2>/dev/null)

        # 提取关键信息作为判例标题
        local title_candidate=$(echo "$context" | grep -m1 -E "【|【" | sed 's/^#*//' | tr -d '\n' | cut -c1-60)

        if [ -n "$title_candidate" ]; then
            log "  [WARN] 行 $linenum 存在失败事件: ${title_candidate:0:50}"
        else
            log "  [WARN] 行 $linenum 存在失败事件待补判例"
        fi
    done
}

# ============================================================
# 主流程
# ============================================================
main() {
    log "========== 记忆维护开始: $NOW =========="

    local diaries=$(get_recent_diaries)
    [ -z "$diaries" ] && log "无近3天日记，退出" && return

    local total_add=0 total_merge=0 total_discard=0

    for diary in $diaries; do
        log "--- 处理: $(basename $diary) ---"
        local entries
        entries=$(extract_knowledge "$diary")
        [ -z "$entries" ] && log "  (无有效条目)" && continue

        while IFS= read -r entry; do
            [ -z "$entry" ] && continue
            local decision
            decision=$(decide "$entry" "")
            execute_decision "$decision" "$entry" "$diary"
            local action=$(echo "$decision" | cut -d: -f1)
            case "$action" in
                discard) total_discard=$((total_discard+1)) ;;
                merge) total_merge=$((total_merge+1)) ;;
                add) total_add=$((total_add+1)) ;;
            esac
        done <<< "$entries"
    done

    # 判例缺失检查（仅今日）
    check_case_precedents

    log "========== 记忆维护完成 =========="
    log "结果: ADD=$total_add MERGE=$total_merge DISCARD=$total_discard"
    echo "$(date +%Y-%m-%d\ %H:%M) add=$total_add merge=$total_merge discard=$total_discard" >> /tmp/.memory_maintenance_stats
}

main "$@"
