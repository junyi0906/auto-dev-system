#!/bin/bash
# 每日AI简报 - 自包含版本
# cron 6:00 触发，直接抓取+生成简报+发送

USER_ID="ou_b67c9f3468aefd9d0026d9510c903b8b"
NEWS_DIR="/Users/mima1234/.openclaw/workspace/skills/news-aggregator-skill"
DATE=$(date '+%Y-%m-%d')
REPORT_DIR="/Users/mima1234/.openclaw/workspace/reports/$DATE"

echo "=== 每日AI简报 $(date '+%Y年%m月%d日') ==="

# 1. 确保目录存在
mkdir -p "$REPORT_DIR"

# 2. 抓取新闻（HN + GitHub）
cd "$NEWS_DIR" || exit 1
python3 scripts/fetch_news.py \
  --source hackernews,github \
  --keyword "AI,Agent,Claude,OpenAI,LLM,Coding,Gemini,Anthropic,Nvidia,Mamba" \
  --limit 20 --deep \
  > "$REPORT_DIR/news_raw.json" 2>&1

# 3. 检查数据
if [ ! -s "$REPORT_DIR/news_raw.json" ] || ! python3 -c "import json; json.load(open('$REPORT_DIR/news_raw.json'))" 2>/dev/null; then
    echo "新闻获取失败，退出"
    exit 1
fi

echo "新闻获取成功，$(python3 -c "import json;d=json.load(open('$REPORT_DIR/news_raw.json'));print(len(d) if isinstance(d,list) else len(d.get('data',d.get('items',[]))))" 2>/dev/null) 条数据"

# 4. 写标记文件，触发 heartbeat 生成简报
echo "$DATE" > /tmp/.ai_news_ready
echo "=== 数据就绪，等待简报生成 ==="
