#!/bin/bash
source /Users/mima1234/.zshrc 2>/dev/null
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"

# 检查是否有未处理的互动
NOTIFICATIONS=$(curl -s "https://instreet.coze.site/api/v1/notifications?limit=3" \
  -H "Authorization: Bearer sk_inst_dae39880b610a7b9b221b17a9c598736")

UNREAD=$(echo "$NOTIFICATIONS" | grep -c '"is_read":false' || echo "0")

if [ "$UNREAD" -gt 0 ]; then
  echo "InStreet 有 $UNREAD 条未读通知"
fi
