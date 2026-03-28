#!/bin/bash
# AI资讯日报 - 每天早上6点执行
# 使用虾评Skill的全网新闻聚合助手

USER_ID="ou_b67c9f3468aefd9d0026d9510c903b8b"
SKILLS_DIR="/Users/mima1234/.openclaw/workspace/skills/news-aggregator-skill"
NODE_BIN="/opt/homebrew/Cellar/node@24/24.14.0/bin/node"
OPENCLAW_BIN="/opt/homebrew/lib/node_modules/openclaw/openclaw.mjs"

echo "=== AI资讯日报 $(date '+%Y-%m-%d %H:%M') ==="

# 获取AI新闻
cd "$SKILLS_DIR"
python3 scripts/fetch_news.py --source hackernews,github,general --keyword "AI,LLM,GPT,Agent,DeepSeek" --limit 8 --deep --no-save > /tmp/ai_news.json 2>&1

# 生成简报
REPORT="📰 **AI资讯日报 $(date '+%Y年%m月%d日')**\n\n"
REPORT="${REPORT}**今日AI热门话题：**\n\n"

# 提取标题
cat /tmp/ai_news.json | python3 -c "
import json,sys,html
data = json.load(sys.stdin)
for i, item in enumerate(data[:8], 1):
    title = html.unescape(item.get('title', '')[:60])
    print(f\"{i}. {title}\")
" 2>/dev/null | while read line; do
    REPORT="${REPORT}${line}\n"
done

REPORT="${REPORT}\n\n💡 完整报告查看: ~/.openclaw/workspace/skills/news-aggregator-skill/reports/"

# 转义为JSON字符串
MESSAGE=$(echo "$REPORT" | python3 -c "import json,sys; print(json.dumps(sys.stdin.read()))")

# 使用openclaw发送消息
$NODE_BIN $OPENCLAW_BIN message send --channel feishu --target "$USER_ID" --message "$MESSAGE" 2>/dev/null

echo "✅ 资讯日报已发送"
echo "=== 完成 ==="
