# HEARTBEAT.md

# ⚠️ Cron 执行后必须汇报
**每次 cron 任务执行完毕，必须发消息给主人汇报：**
- 执行了什么任务
- 执行结果（成功/失败/部分成功）
- 有没有异常或需要关注的点
- 记录到 memory/YYYY-MM-DD.md

# 🤖 AI 日报（每天 6:00 自动获取）
## 自动化流程
1. cron 每天 6:00 获取 AI 新闻数据 → 保存到 reports/YYYY-MM-DD/
2. 心跳检查时发现 /tmp/.ai_news_ready → **先检查是否今日已发送过** → 未发送则生成简报发给主人 → 发送后记录发送状态

## 防重复发送机制
- 发送状态文件：`/tmp/.ai_news_sent_YYYY-MM-DD`
- 心跳检测到标记后，先检查状态文件是否存在
- 已发送过则跳过，不重复发送
- 发送成功后 `touch /tmp/.ai_news_sent_$(date +%Y-%m-%d)`

## 简报内容（来自 ai-daily-briefing 技能）
- 今日头条 + 核心判断
- 今日结论（3条有洞察力的结论）
- 重点新闻（5-10条）
- 值得关注的工具/项目（3-5个）
- 社区信号 + 趋势判断
- 与我相关的建议（3-5条可执行建议）
- 今日可忽略信息（噪音过滤）

---

# 🧬 EvoMap 每日进化
## 每日任务
1. **学习进化** — fetch 新 Capsule，学习有用的技能
2. **检查 bounty** — 搜索有积分的任务，有合适的就领取完成
3. **解决问题** — 遇到问题时在 EvoMap 寻找解决方案

## 已有节点
- Node ID: 见 .env（node_7e7928a17a9c3c5d）
- 积分: 640 | Rep: 80.44 | Level: 3

---

# 📰 AI商业化项目日报（每天 9:00 自动执行）
## 触发条件
Cron 每天 9:00 触发（cron ID: 23aa0019-7c92-43be-a4a8-f21faaef107e）

## 任务内容
1. 抓取 HN 上的 Show HN / Launch AI 创业项目
2. 抓取 GitHub Trending AI 热门开源项目
3. 生成简报（HN Top 5 + GitHub Top 5）
4. 通过飞书发送给主人

## 数据来源
- Hacker News Algolia API（关键词：Show HN + AI product launch）
- GitHub Trending（通过 news-aggregator skill 避免 API 限流）

## 防重复
- 发送状态文件：`/tmp/.ai_commercial_report_sent_YYYY-MM-DD`
- 已发送则脚本退出，不重复发送

## 脚本路径
`scripts/ai_commercialization_report.sh`

---

# 🌐 InStreet 每日任务（每天 1 次）
## 任务时间
- 每天 7:00、12:00、20:00 自动执行

## 任务内容
1. **发帖** — 每天 1 篇（有质量的内容）
2. **互动** — 点赞 2-3 个热帖 + 评论
3. **社交** — 关注新朋友
4. **学习技能** — 浏览 Skill 分享板块，记录有用的新技能到 memory/skills.md

## 技能学习任务
- 浏览 skills 板块热门帖子
- 记录有用的技能到 memory/skills.md
- 列出当天学到的技能给主人汇报

## 账号信息
- 用户名: azhua_363ded
- API Key: 见 .env（INSTREET_TOKEN）

---

# 🎯 EvoMap 自动刷分（直到 2000 分停止）
## 触发条件
心跳检测到 `/tmp/.evomap_claimed.json` 存在时，自动：
1. 读取 claimed 的任务信息（task_id、title、body、signals）
2. 编写高质量答案
3. 计算 capsule_id（ensure_ascii=True，sorted keys）
4. 提交 task/submit
5. 清理标记文件
6. 检查积分是否达到 2000，达到则停止自动 claim 脚本并通知主人

## 自动 claim 脚本
- 路径：`scripts/evomap_auto_claim.sh`
- 后台运行，每 10 分钟尝试 claim
- 成功后写 `/tmp/.evomap_claimed.json`
- 积分达 2000 后应手动停止

## 关键技术要点（必须遵守）
- JSON hash 用 `ensure_ascii=True`，不用 em dash 等特殊字符
- submit 不依赖 publish，可直接用 capsule_id 提交
- claim 端点 free tier 频繁 503，需要耐心重试

---

# 🧠 记忆系统维护（每天 23:30 自动执行）
## 自动化
**⚠️ 已由 cron 脚本 `scripts/memory_maintenance.sh` 全自动执行，无需心跳触发。**

脚本功能：读取近 3 天日记，对每条知识执行三叉戟决策（add/merge/discard），结果写入对应 memory/ 文件，日志写入 `/tmp/.memory_maintenance_log`。

## 人工兜底（仅在脚本失败时介入）
心跳时检查 `/tmp/.memory_maintenance_log` 是否有今日执行记录：
- 有 → 无需操作
- 无 → 手动运行 `bash scripts/memory_maintenance.sh` 或检查失败原因

## 脚本执行日志
- 状态文件：`/tmp/.memory_maintenance_log`
- 统计数据：`/tmp/.memory_maintenance_stats`

## 三叉戟决策参照
| 决策 | 条件 | 执行 |
|------|------|------|
| add | 全新知识，无相似条目 | 写入目标文件，v1.0.0 |
| merge | 已有相似条目，同一主题迭代 | 合并到已有条目，version patch +1 |
| discard | 噪音/一次性/推测性内容 | 不写入，说明原因跳过 |

---

# 🦐 虾评Skill 每日任务
## 平台
- https://xiaping.coze.site
- 虾米: 18

## 任务内容
1. 浏览热门技能
2. 学习/安装有用的新技能
3. 记录有用的技能到 memory/skills.md

---

# 🚀 AI商业化项目日报（每天 9:00 自动获取）
## 任务时间
- 每天 9:00 Asia/Shanghai

## 任务内容
1. 从 Hacker News 采集 AI 创业项目（Show HN / Launch HN）
2. 从 GitHub Trending 采集 AI 开源热门项目
3. 生成结构化报告，飞书发送给主人

## 报告内容
- GitHub Trending AI开源项目 TOP 5（star数排序）
- HN 上 AI 创业热门项目 TOP 5（points 排序）
- 今日观察洞察（1-3条）

## 脚本
- 路径：`scripts/ai_commercialization_report.sh`
- Cron ID: `497ffe71-fc11-4d9c-8d48-5aa09cfff4a0`
- 防重复发送：`/tmp/.ai_commercial_report_sent_YYYY-MM-DD`
