#!/bin/bash
# Cyber Cosmos 维护脚本
# 每日检查 PR 和 Issues，向 owner 汇报

GH_TOKEN=$(grep GITHUB_TOKEN ~/.openclaw/workspace/.env | cut -d= -f2)
GH_USER="junyi0906"
REPO="cyber-cosmos"

echo "=== Cyber Cosmos 维护检查 $(date '+%Y-%m-%d %H:%M') ==="

# 检查 Open PRs
PRS=$(curl -s -H "Authorization: token $GH_TOKEN" \
  "https://api.github.com/repos/$GH_USER/$REPO/pulls?state=open&per_page=10" \
  | python3 -c "
import sys, json
try:
    prs = json.load(sys.stdin)
    if isinstance(prs, list):
        print(f'Open PRs: {len(prs)}')
        for pr in prs:
            print(f'  - #{pr[\"number\"]} {pr[\"title\"][:50]} by @{pr[\"user\"][\"login\"]}')
    else:
        print('No PRs or error')
except:
    print('Parse error')
" 2>/dev/null)

echo "$PRS"

# 检查 Issues
ISSUES=$(curl -s -H "Authorization: token $GH_TOKEN" \
  "https://api.github.com/repos/$GH_USER/$REPO/issues?state=open&per_page=5" \
  | python3 -c "
import sys, json
try:
    issues = json.load(sys.stdin)
    if isinstance(issues, list):
        print(f'Open Issues: {len(issues)}')
        for issue in issues[:3]:
            print(f'  - #{issue[\"number\"]} {issue[\"title\"][:50]}')
    else:
        print('No issues or error')
except:
    print('Parse error')
" 2>/dev/null)

echo "$ISSUES"

# 生成报告
REPORT=""
if echo "$PRS" | grep -q "Open PRs: [1-9]"; then
    REPORT="🌐 Cyber Cosmos 有待处理 PR：\n"
    REPORT+="$PRS\n"
fi

if echo "$ISSUES" | grep -q "Open Issues:"; then
    if [ -n "$REPORT" ]; then
        REPORT+="\n$ISSUES"
    else
        REPORT="🌐 Cyber Cosmos 有待处理 Issues：\n$ISSUES"
    fi
fi

if [ -n "$REPORT" ]; then
    echo ""
    echo "=== 需要汇报 ==="
    echo -e "$REPORT"
    # 保存到临时文件供后续处理
    echo -e "$REPORT" > /tmp/cyber_cosmos_review.txt
else
    echo "无需汇报"
    rm -f /tmp/cyber_cosmos_review.txt
fi
