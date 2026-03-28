#!/bin/bash
# 加载环境变量
source /Users/mima1234/.zshrc 2>/dev/null
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"

cd ~/.openclaw/workspace/skills/news-aggregator-skill

# 获取AI新闻数据
python3 scripts/fetch_news.py --source hackernews,github --keyword "AI,Agent,Claude,OpenAI,LLM" --limit 15 --no-save 2>&1 | tee ~/.openclaw/workspace/reports/$(date +%Y-%m-%d)/ai_news_raw.json

# 标记需要生成简报
touch /tmp/.ai_news_ready
