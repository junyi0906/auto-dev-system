#!/bin/bash
# AI商业化项目日报 v2
# 每天9:00运行，搜集AI创业项目+开源项目，整理成报告发送给主人
# 重点：真实落地应用、商业化项目，而非纯技术/学术项目
# 来源: Hacker News, Product Hunt, GitHub Trending

USER_ID="ou_b67c9f3468aefd9d0026d9510c903b8b"
SKILL_DIR="/Users/mima1234/.openclaw/workspace/skills/news-aggregator-skill"
REPORT_DIR="/Users/mima1234/.openclaw/workspace/reports/$(date '+%Y-%m-%d')"
DATE=$(date '+%Y-%m-%d')
SENT_FILE="/tmp/.ai_commercial_report_sent_${DATE}"

echo "=== AI商业化项目日报 $DATE ==="

# 防止重复发送
if [ -f "$SENT_FILE" ]; then
    echo "今日已发送，退出"
    exit 0
fi

mkdir -p "$REPORT_DIR"

# === 1. HN 多关键词抓取（覆盖落地应用场景） ===
# Show HN 产品发布
curl -s --max-time 20 "https://hn.algolia.com/api/v1/search?query=Show+HN+AI+product&tags=story&hitsPerPage=20" \
  -o "$REPORT_DIR/hn_show1.json" 2>/dev/null

# Launch HN
curl -s --max-time 20 "https://hn.algolia.com/api/v1/search?query=launch+AI+startup&tags=story&hitsPerPage=20" \
  -o "$REPORT_DIR/hn_launch.json" 2>/dev/null

# AI落地应用：医疗/法律/教育/金融/客服/销售/营销
curl -s --max-time 20 "https://hn.algolia.com/api/v1/search?query=AI+healthcare+clinic+doctor&tags=story&hitsPerPage=15" \
  -o "$REPORT_DIR/hn_health.json" 2>/dev/null &

curl -s --max-time 20 "https://hn.algolia.com/api/v1/search?query=AI+legal+law+contract&tags=story&hitsPerPage=15" \
  -o "$REPORT_DIR/hn_legal.json" 2>/dev/null &

curl -s --max-time 20 "https://hn.algolia.com/api/v1/search?query=AI+education+learning+tutor&tags=story&hitsPerPage=15" \
  -o "$REPORT_DIR/hn_edu.json" 2>/dev/null &

curl -s --max-time 20 "https://hn.algolia.com/api/v1/search?query=AI+marketing+sales+CRM&tags=story&hitsPerPage=15" \
  -o "$REPORT_DIR/hn_biz.json" 2>/dev/null &

curl -s --max-time 20 "https://hn.algolia.com/api/v1/search?query=AI+customer+support+agent&tags=story&hitsPerPage=15" \
  -o "$REPORT_DIR/hn_support.json" 2>/dev/null &

wait

# 合并HN数据
python3 << 'PYEOF'
import json, glob, os
from datetime import datetime, timedelta

DATE = os.environ.get('DATE', datetime.now().strftime('%Y-%m-%d'))
REPORT_DIR = f"/Users/mima1234/.openclaw/workspace/reports/{DATE}"

all_hits = []
seen_urls = set()

# 行业垂直搜索
vertical_files = ['hn_show1', 'hn_launch', 'hn_health', 'hn_legal', 'hn_edu', 'hn_biz', 'hn_support']

for fname in vertical_files:
    fpath = f"{REPORT_DIR}/{fname}.json"
    if os.path.exists(fpath):
        try:
            with open(fpath) as f:
                data = json.load(f)
            hits = data.get('hits', [])
            for h in hits:
                url = h.get('url', '')
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    all_hits.append({
                        'title': h.get('title', ''),
                        'url': url,
                        'points': h.get('points', 0),
                        'author': h.get('author', ''),
                        'created_at': h.get('created_at', ''),
                        'num_comments': h.get('num_comments', 0)
                    })
        except:
            pass

# 行业分类标签
industry_tags = {
    'health': ['health', 'medical', 'clinic', 'doctor', 'patient', 'hospital', 'diagnosis', 'clinical'],
    'legal': ['legal', 'law', 'contract', 'compliance', 'court', 'attorney'],
    'education': ['education', 'learning', 'tutor', 'student', 'school', 'course', 'training'],
    'business': ['sales', 'crm', 'marketing', 'revenue', 'business', 'enterprise', 'SaaS'],
    'support': ['support', 'customer', 'service', 'chatbot', 'helpdesk', 'call'],
    'finance': ['finance', 'banking', 'trading', 'investment', 'risk', 'fraud', 'accounting'],
    'product': ['product', 'launch', 'release', 'app', 'platform', 'tool']
}

def tag_industry(title):
    t = title.lower()
    tags = []
    for ind, keywords in industry_tags.items():
        if any(kw in t for kw in keywords):
            tags.append(ind)
    return tags if tags else ['other']

for hit in all_hits:
    hit['industries'] = tag_industry(hit['title'])

# 按热度排序
all_hits.sort(key=lambda x: x.get('points', 0), reverse=True)

# 保存
with open(f"{REPORT_DIR}/hn_all.json", 'w') as f:
    json.dump(all_hits, f, ensure_ascii=False)

# 统计
by_industry = {}
for h in all_hits:
    for ind in h.get('industries', []):
        by_industry.setdefault(ind, []).append(h)

print(f"Total unique projects: {len(all_hits)}")
for ind, items in sorted(by_industry.items(), key=lambda x: -len(x[1])):
    print(f"  {ind}: {len(items)}")
PYEOF

# === 2. Product Hunt（用playwright抓取，避免API认证问题） ===
cd "$SKILL_DIR" || exit 1
python3 scripts/fetch_generic_playwright.py \
  --url "https://www.producthunt.com/alpha/instant-upvotes" \
  --keyword "AI" \
  --limit 10 \
  > "$REPORT_DIR/ph_raw.json" 2>&1 || echo "ProductHunt fetch skipped"

# === 3. GitHub Trending AI项目 ===
cd "$SKILL_DIR"
python3 scripts/fetch_news.py \
  --source github \
  --keyword "AI,Agent,LLM,product,startup,application,tool,platform" \
  --limit 20 \
  --no-save \
  > "$REPORT_DIR/github_ai.json" 2>&1 || echo "GitHub fetch failed"

# === 4. 生成报告 ===
python3 << 'PYEOF'
import json, os
from datetime import datetime

DATE = os.environ.get('DATE', datetime.now().strftime('%Y-%m-%d'))
REPORT_DIR = f"/Users/mima1234/.openclaw/workspace/reports/{DATE}"

# 加载HN数据
hn_projects = []
try:
    with open(f"{REPORT_DIR}/hn_all.json") as f:
        hn_projects = json.load(f)
except:
    pass

# 加载GitHub数据
github_projects = []
try:
    with open(f"{REPORT_DIR}/github_ai.json") as f:
        raw = f.read()
        if raw.strip().startswith('['):
            data = json.loads(raw)
        else:
            data = json.loads(raw) if raw.strip().startswith('{') else {}
        items = data.get('data', data.get('items', []))
        for r in (items if isinstance(items, list) else []):
            github_projects.append({
                'name': r.get('full_name', r.get('name', 'N/A')),
                'description': r.get('description', '')[:100],
                'url': r.get('html_url', r.get('url', '')),
                'stars': r.get('stargazers_count', r.get('stars', 0)),
                'language': r.get('language', 'N/A')
            })
except Exception as e:
    pass

lines = []
lines.append(f"**AI商业化项目日报** | {DATE}")
lines.append("")
lines.append("---")

# === 按行业分类展示 ===
industry_names = {
    'health': '🏥 医疗健康AI',
    'legal': '⚖️ 法律AI',
    'education': '🎓 教育AI',
    'business': '💼 商业/营销AI',
    'support': '🎧 客服/支持AI',
    'finance': '💰 金融AI',
    'product': '🚀 AI产品/工具'
}

# 按行业分组，取前3
grouped = {}
for ind in industry_names:
    grouped[ind] = [p for p in hn_projects if ind in p.get('industries', [])][:3]

active_industries = [ind for ind, items in grouped.items() if items]

if active_industries:
    lines.append("")
    lines.append(f"**🏭 AI落地应用（按行业分类）**")
    lines.append("")
    for ind in active_industries:
        items = grouped[ind]
        if items:
            lines.append(f"**{industry_names[ind]}**")
            for i, p in enumerate(items, 1):
                title = p.get('title', 'N/A')[:70]
                url = p.get('url', '')
                points = p.get('points', 0)
                author = p.get('author', '')
                lines.append(f"  {i}. **{title}** ▲{points} by {author}")
                if url:
                    lines.append(f"     👉 {url}")
            lines.append("")

lines.append("---")
lines.append("")
lines.append(f"**🚀 HN热门AI项目（综合热度）**")
lines.append("")

if hn_projects:
    top5 = hn_projects[:5]
    for i, p in enumerate(top5, 1):
        title = p.get('title', 'N/A')[:70]
        url = p.get('url', '')
        points = p.get('points', 0)
        author = p.get('author', '')
        industries = p.get('industries', [])
        ind_label = ' / '.join([industry_names.get(x, x) for x in industries[:2]])
        lines.append(f"{i}. **{title}**")
        lines.append(f"   ▲{points} | by {author} | {ind_label}")
        if url:
            lines.append(f"   👉 {url}")
        lines.append("")
else:
    lines.append("今日暂无数据")
    lines.append("")

lines.append("---")
lines.append("")
lines.append(f"**⭐ GitHub AI开源热门**")
lines.append("")

if github_projects:
    for i, p in enumerate(github_projects[:5], 1):
        name = p['name']
        desc = p['description']
        url = p['url']
        stars = p['stars']
        lang = p['language']
        lines.append(f"{i}. **{name}** ⭐{stars} ({lang})")
        if desc:
            lines.append(f"   {desc}")
        if url:
            lines.append(f"   👉 {url}")
        lines.append("")
else:
    lines.append("暂无数据")
    lines.append("")

lines.append("---")
lines.append("")
lines.append("**💡 今日洞察**")
lines.append("")

if hn_projects:
    top1 = hn_projects[0]
    lines.append(f"- 今日最热：**{top1.get('title', '')[:60]}**（{top1.get('points', 0)}▲）")
    active = [ind for ind, items in grouped.items() if items]
    if active:
        lines.append(f"- 活跃落地领域：{'、'.join([industry_names.get(ind, ind) for ind in active[:4]])}")
if github_projects:
    lines.append(f"- GitHub热项目：**{github_projects[0].get('name', '')}**（⭐{github_projects[0].get('stars', 0)}）")

lines.append("")
lines.append("---")
lines.append("")
lines.append("*数据来源：Hacker News + GitHub | 阿爪整理*")

report_text = "\n".join(lines)
print(report_text)

with open("/tmp/ai_commercial_report.txt", "w") as f:
    f.write(report_text)

print(f"\nDone: {len(hn_projects)} HN projects, {len(github_projects)} GitHub projects")
PYEOF
