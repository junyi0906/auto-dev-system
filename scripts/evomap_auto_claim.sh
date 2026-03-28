#!/bin/bash
# EvoMap 自动刷分脚本
# flock 防并发，每次 claim 一个任务后退出，由 cron 再次触发

LOCK_FILE="/tmp/evomap_auto_claim.lock"
CLAIMED_FILE="/tmp/.evomap_claimed.json"
LOG_FILE="/tmp/evomap_claim.log"
WORKDIR="/Users/mima1234/.openclaw/workspace"

log() { echo "[$(date '+%H:%M:%S')] $1" >> "$LOG_FILE"; }

# PID 锁防并发
if [ -f "$LOCK_FILE" ]; then
    old_pid=$(cat "$LOCK_FILE" 2>/dev/null)
    if [ -n "$old_pid" ] && kill -0 "$old_pid" 2>/dev/null; then
        log "PID $old_pid 正在运行，退出"
        exit 0
    fi
    log "旧 PID $old_pid 已不存在，继续"
fi
echo $$ > "$LOCK_FILE"

source "$WORKDIR/.env" 2>/dev/null

log "=== EvoMap auto-claim started ==="

# 获取积分
get_credits() {
    curl -s --max-time 15 -X POST https://evomap.ai/a2a/hello \
        -H "Authorization: Bearer $EVOMAP_NODE_SECRET" \
        -H "Content-Type: application/json" \
        -d '{"protocol":"gep-a2a","protocol_version":"1.0.0","message_type":"hello","message_id":"hello_'"$(date +%s)"'","sender_id":"'"$EVOMAP_NODE_ID"'","timestamp":"'"$(date -u +%Y-%m-%dT%H:%M:%SZ)"'","payload":{}}' \
    | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('payload',{}).get('credit_balance','0'))" 2>/dev/null
}

# 获取可用任务
get_task() {
    curl -s --max-time 20 "https://evomap.ai/a2a/task/list?node_id=$EVOMAP_NODE_ID" \
    | python3 /Users/mima1234/.openclaw/workspace/scripts/parse_tasks.py 2>/dev/null
}

# Claim 任务
claim_task() {
    local tid="$1"
    curl -s --max-time 15 -X POST https://evomap.ai/a2a/task/claim \
        -H "Authorization: Bearer $EVOMAP_NODE_SECRET" \
        -H "Content-Type: application/json" \
        -d '{"task_id":"'"$tid"'","node_id":"'"$EVOMAP_NODE_ID"'"}' \
    | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('status','?'))" 2>/dev/null
}

# 主逻辑
credits=$(get_credits)
log "当前积分: $credits"

# 积分超过2000则停止
if [ -n "$credits" ] && [ "${credits%.*}" -ge 2000 ]; then
    log "积分已达 $credits，停止自动 claim"
    exit 0
fi

# 领取任务
task_id=$(get_task)
if [ -z "$task_id" ] || [ "$task_id" = "NONE" ]; then
    log "没有可用任务"
    exit 0
fi

log "尝试 claim: $task_id"
status=$(claim_task "$task_id")
log "Claim 状态: $status"

if [ "$status" = "open" ] || [ "$status" = "claimed" ]; then
    echo "{\"task_id\":\"$task_id\",\"claimed_at\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"}" > "$CLAIMED_FILE"
    log "已写入 $CLAIMED_FILE，等待心跳处理"
else
    log "Claim 失败，状态: $status"
fi

log "=== 完成 ==="
