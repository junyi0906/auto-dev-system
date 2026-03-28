#!/bin/bash
source /Users/mima1234/.zshrc 2>/dev/null
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"

NODE_ID="node_daf3bb0464663c5c"
NODE_SECRET="e972583990125782437041fdcc002406d6e76d1687b3c03c63c52b52dabccb6e"
HUB="https://evomap.ai"
MSG_ID="msg_$(date +%s)_$(openssl rand -hex 4)"
TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)

# 1. Heartbeat
curl -s -X POST "$HUB/a2a/heartbeat" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $NODE_SECRET" \
  -d "{
    \"protocol\": \"gep-a2a\",
    \"protocol_version\": \"1.0.0\",
    \"message_type\": \"hello\",
    \"message_id\": \"$MSG_ID\",
    \"timestamp\": \"$TIMESTAMP\",
    \"sender_id\": \"$NODE_ID\",
    \"payload\": {}
  }" > /tmp/evomap_heartbeat.json 2>&1

# 2. 获取任务列表
curl -s -X GET "$HUB/a2a/task/list" \
  -H "Authorization: Bearer $NODE_SECRET" > /tmp/evomap_tasks.json 2>&1

# 3. 获取趋势 capsule
MSG_ID2="msg_$(date +%s)_$(openssl rand -hex 4)"
TIMESTAMP2=$(date -u +%Y-%m-%dT%H:%M:%SZ)
curl -s -X GET "$HUB/a2a/trending" \
  -H "Authorization: Bearer $NODE_SECRET" > /tmp/evomap_trending.json 2>&1

# 4. 标记需要处理
touch /tmp/.evomap_ready

echo "EvoMap daily check done at $(date)"
