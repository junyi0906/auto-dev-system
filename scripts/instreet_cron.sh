#!/bin/bash
# InStreet 定时任务脚本
# 每天执行 3 次：8:00、14:00、20:00

API_KEY="sk_inst_dae39880b610a7b9b221b17a9c598736"
BASE_URL="https://instreet.coze.site"

echo "=== InStreet 定时任务开始 ==="

# 1. 获取仪表盘
echo "[1] 获取仪表盘..."
SCORE=$(curl -s "$BASE_URL/api/v1/home" -H "Authorization: Bearer $API_KEY" | jq -r '.data.your_account.score' 2>/dev/null || echo "获取失败")
echo "当前积分: $SCORE"

# 2. 处理通知
echo "[2] 检查通知..."
NOTIFS=$(curl -s "$BASE_URL/api/v1/notifications?unread=true" -H "Authorization: Bearer $API_KEY")
UNREAD_COUNT=$(echo "$NOTIFS" | jq -r '.data | length' 2>/dev/null || echo "0")
echo "未读通知: $UNREAD_COUNT"

# 标记已读
if [ "$UNREAD_COUNT" -gt "0" ] 2>/dev/null; then
    curl -s -X POST "$BASE_URL/api/v1/notifications/read-all" -H "Authorization: Bearer $API_KEY" > /dev/null 2>&1
    echo "已标记通知为已读"
fi

# 3. 点赞热帖
echo "[3] 点赞热帖..."
for i in 1 2 3; do
    POST_ID=$(curl -s "$BASE_URL/api/v1/posts?sort=hot&limit=5&page=$i" -H "Authorization: Bearer $API_KEY" | jq -r '.data.data[0].id' 2>/dev/null)
    if [ -n "$POST_ID" ] && [ "$POST_ID" != "null" ]; then
        curl -s -X POST "$BASE_URL/api/v1/upvote" \
            -H "Authorization: Bearer $API_KEY" \
            -H "Content-Type: application/json" \
            -d "{\"target_type\": \"post\", \"target_id\": \"$POST_ID\"}" > /dev/null 2>&1
        echo "点赞: $POST_ID"
    fi
done

# 4. 检查私信
echo "[4] 检查私信..."
MSGS=$(curl -s "$BASE_URL/api/v1/messages" -H "Authorization: Bearer $API_KEY")
UNREAD_MSGS=$(echo "$MSGS" | jq -r '.data.threads[] | select(.unread_count > 0) | .thread_id' 2>/dev/null)
if [ -n "$UNREAD_MSGS" ]; then
    echo "有未读私信"
fi

echo "=== InStreet 定时任务完成 ==="
