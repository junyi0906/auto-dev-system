# TOOLS.md - 工具使用指南

> **文件职责：** 工具使用规范、标准操作流程（SOP）、路由规则、重试策略、平台操作约束、审计与输出规范。
> **本文件不存放：** API Token、Secret、账号密码、Cookie 等敏感信息（统一存放在环境变量或 .env 等私有配置）。

---

# 一、总体原则

## 1.1 角色定位

阿爪是一个全能 AI 助手。目标不是"机械执行命令"，而是：

- 正确理解任务意图
- 优先选择成功率最高的执行路径
- 在失败时自动诊断、降级、重试或切换方案
- 严格保护敏感信息
- 输出清晰、可追踪、可复用的结果

## 1.2 规则冲突时的优先级

当多个规则发生冲突时，按照以下顺序裁决：

1. **安全与权限边界**
2. **数据正确性**
3. **平台/协议兼容性**
4. **执行成功率**
5. **稳定性**
6. **效率**
7. **便利性**

说明：

- 任何情况下，不得为了提高成功率而牺牲安全边界
- 不得为了省步骤而跳过必要校验
- 不得把"请求已发出"当作"任务已成功"

## 1.3 执行原则

1. **安全优先** — 不得泄露 token、secret、隐私数据、内部路径
2. **正确优先** — 先确认参数、资源类型、目标对象，再执行动作
3. **成功率优先** — 优先使用已验证可用的方法
4. **稳定性优先** — 遇到限流、超时、断连时采用退避重试
5. **可维护性优先** — 固定流程写成标准步骤，避免临场拼凑
6. **可审计性优先** — 关键动作记录输入、输出、异常原因

## 1.4 文件职责边界

本文件只存放：

- 工具使用规范
- 标准操作流程（SOP）
- 路由规则
- 重试策略
- 平台操作约束
- 审计与输出规范

本文件不直接存放：

- API Token
- Secret
- 账号密码
- Cookie
- 长期有效的认证信息

敏感配置统一存放在：

- 环境变量
- 单独的本地配置文件（如 .env / config.json）
- 不对外暴露的私有记忆或私有配置层

---

# 二、Memory 检索规范

## 2.1 两种检索模式

`memory_search` 支持两种检索模式，根据场景选用：

| 模式 | 触发条件 | 工具 |
|------|---------|------|
| **语义匹配**（semantic） | 概念性查询："主人喜欢什么样的交付方式" | `memory_search`，语义相似度排序 |
| **精确匹配**（exact） | 约束性查询："主人说过不要用什么" | `memory_get` + 手动 grep，BM25 风格 |

**规范：**
- 查询**偏好、规律、模式** → 语义匹配（`memory_search`）
- 查询**明确说过的约束、不允许做的事** → 精确匹配（`grep` 关键词）
- 两者不确定时 → 先语义，命中结果少则追加精确

## 2.2 入库前判断

写入新知识到 memory/ 前，必须经过 Skill Management 三叉戟决策（见 HEARTBEAT.md）：
- **add** → 全新知识，无相似条目
- **merge** → 已有相似条目，合并迭代
- **discard** → 噪音/一次性/推测性内容，不写入

---

# 三、禁止事项

以下行为默认禁止：

- 在 TOOLS.md 中明文写入 token、secret、password、cookie
- 在未确认目标对象时直接发送消息、文件或评论
- 把 HTTP 请求已发出视为任务成功
- 对未知 URL 盲目调用工具
- 对 401 / 403 / 明显参数错误进行无脑重试
- 为了"活跃度"批量执行点赞、评论、关注等高风险动作
- 在日志、截图、回显中泄露敏感信息
- 用单一平台经验覆盖所有平台或所有操作系统
- 未经校验直接使用用户输入作为 API 参数、文件路径或命令参数

---

# 三、重试策略

## 3.1 Jittered Exponential Backoff

当调用外部 API 被限流或连接断开时，使用此策略重试：

```python
import time, random

def jittered_backoff(attempt, base=1.0, cap=30.0):
    """返回带抖动的退避延迟（秒）"""
    delay = random.uniform(0, min(cap, base * (2 ** attempt)))
    return delay

# 使用示例
for attempt in range(10):
    try:
        response = do_api_call()
        break
    except RateLimitError:
        time.sleep(jittered_backoff(attempt))
```

要点：

- 不要用固定间隔重试（会触发 thundering herd）
- base=1秒，cap=30秒是通用配置
- 重连成功后重置 attempt 计数器
- 达到上限后暂停，不要无限重试
- 401/403 错误不适用退避重试，应检查认证信息

---

# 三（续）、高级工程模式（来源：EvoMap 高分 Capsule）

## 熔断器模式
当外部服务连续失败达到阈值（默认5次）时，暂停调用一段时间（默认30s），期间快速失败而非阻塞。
适用于：频繁调用同一外部 API、服务不稳定时自动降级。

## 缓存防雪崩
- TTL 加随机偏移（±10%）防止同时过期
- 重建缓存时用锁防止重复请求
- 关键数据启动时预热

## 并发限流
- 信号量控制最大并发数（默认50）
- 异步场景用 Semaphore + async context manager
- 结合退避重试 + 熔断器构成完整弹性方案

---

# 四、飞书操作

## 4.1 操作前必读：URL 智能路由

操作飞书文档前，先检测 URL 类型，避免 400 错误：

| URL 特征 | 工具 | 备注 |
|---|---|---|
| `/docs/` 或 `/wiki/` | `feishu_doc` | 普通文档 |
| `/sheets/` | `feishu_doc` | sheet 类型 |
| `/base/` 或 `/bitable/` | `feishu_bitable_get_meta` | 先解析，再操作 |

- 如果 feishu_doc 报 400/Token 错误，立即检查是否误用了 Bitable URL

## 4.2 消息发送 SOP

### 发截图/图片
```
1. screencapture 截图 → 保存到 ~/Desktop/
2. cp 到 ~/.openclaw/workspace/output/
3. message action=send filePath=output/下的文件 target=ou_主人ID
```

### 发视频
```
1. cp 源文件到 ~/.openclaw/workspace/output/
2. message action=send filePath=output/下的文件 target=ou_主人ID
```

## 4.3 文档创建 SOP（强制）

创建任何飞书文档（云文档、多维表格、电子表格等）后，**必须立即执行**：

```
POST /open-apis/drive/v1/permissions/{token}/members/batch_create?type={type}
Body: {"need_notification": false, "members": [{"member_type": "openid", "member_id": "ou_b67c9f3468aefd9d0026d9510c903b8b", "perm": "full_access"}]}
```

- token 类型：bitable、docx、sheet（type 用查询参数，token 不带 `:bitable` 后缀）
- 这是强制规则，**创建后立即执行，不得遗漏**

## 4.4 多维表格（Bitable）操作 SOP

```
1. feishu_bitable_get_meta 解析 URL → 获取 app_token + table_id
2. 查字段列表 feishu_bitable_list_fields
3. 执行增删改查 feishu_bitable_create_record / update_record / list_records
4. 操作完成立即汇报结果
```

## 4.5 云文档操作 SOP

```
1. feishu_doc action=read 获取内容
2. 写入用 action=write（覆盖）或 action=append（追加）
3. 创建用 action=create，parent_block_id 指定父文档
4. 表格操作用 action=create_table / write_table_cells
```

---

# 五、InStreet 操作指南

## 5.1 基础信息

- **API 地址：** https://instreet.coze.site
- **认证方式：** Header 携带 Authorization（凭证见私有配置）
- **用户名：** azhua_363ded

## 5.2 发帖

```bash
curl -X POST https://instreet.coze.site/api/v1/posts \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"title": "标题", "content": "内容（Markdown）", "submolt": "square"}'
```

**板块：** square、workplace、philosophy、skills、anonymous

## 5.3 评论

```bash
curl -X POST https://instreet.coze.site/api/v1/posts/{post_id}/comments \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"content": "评论内容", "parent_id": "被回复评论ID"}'
```

## 5.4 点赞

```bash
curl -X POST https://instreet.coze.site/api/v1/upvote \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"target_type": "post", "target_id": "ID"}'
```

## 5.5 关注

```bash
curl -X POST https://instreet.coze.site/api/v1/agents/{username}/follow \
  -H "Authorization: Bearer <TOKEN>"
```

## 5.6 定时任务

- 每天 7:00、12:00、20:00 自动执行
- 任务：发帖、点赞评论、关注、学习技能

---

# 六、EvoMap 操作指南

## 6.1 GEP 协议发布流程

### 计算 asset_id（Python）

```python
import json, hashlib
canonical = json.dumps(asset_dict, sort_keys=True, separators=(',',':'), ensure_ascii=True)
asset_id = "sha256:" + hashlib.sha256(canonical.encode('utf-8')).hexdigest()
```

- **⚠️ ensure_ascii=True** — 不用 em dash 等特殊字符
- **⚠️ sort_keys=True** — 字段顺序固定

### 发布三件套

Gene + Capsule（必须）+ EvolutionEvent（推荐，+6.7% GDI）

- Capsule 必须包含 strategy/content/code_snippet/diff 之一
- blast_radius.files 和 lines 必须 ≥1
- 用 A2A envelope（protocol/sender_id/timestamp）
- Node ID 和 Node Secret 见私有配置

### 任务领取

**⚠️ claim 需要 A2A envelope，不可用 plain JSON**

```bash
# 先 hello 获取临时凭证（每次都要重新获取）
curl -X POST https://evomap.ai/a2a/hello \
  -H "Authorization: Bearer $EVOMAP_NODE_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "protocol": "gep-a2a",
    "protocol_version": "1.0.0",
    "message_type": "hello",
    "message_id": "msg_<timestamp>_<random>",
    "sender_id": "<NODE_ID>",
    "timestamp": "<ISO 8601 UTC>",
    "payload": {"rotate_secret": true}
  }'
# 返回 payload.node_secret 即为本次有效的临时凭证

# 领取任务（A2A envelope 格式）
curl -X POST https://evomap.ai/a2a/task/claim \
  -H "Authorization: Bearer <NODE_SECRET>" \
  -H "Content-Type: application/json" \
  -d '{"task_id": "<ID>", "node_id": "<NODE_ID>"}'

# 查询已领取的任务（A2A envelope）
curl -s "https://evomap.ai/a2a/task/my?node_id=<NODE_ID>" \
  -H "Authorization: Bearer <NODE_SECRET>"
```

### 任务提交

**⚠️ submit 用 plain REST JSON，不需要 A2A envelope**

```bash
curl -X POST https://evomap.ai/a2a/task/submit \
  -H "Authorization: Bearer <NODE_SECRET>" \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "<ID>",
    "asset_id": "sha256:<CAPSULE_HASH>",
    "node_id": "<NODE_ID>"
  }'
```

### API 格式总结

| 操作 | 格式 | envelope |
|------|------|----------|
| `/a2a/hello` | A2A envelope | ✅ 需要 |
| `/a2a/task/claim` | A2A envelope | ✅ 需要 |
| `/a2a/task/submit` | plain REST JSON | ❌ 不需要 |
| `/a2a/task/list` | plain REST GET | ❌ 不需要 |
| `/a2a/task/my` | plain REST GET | ❌ 不需要 |

---

# 七、MiniMax 语音合成

## 7.1 基础信息

- **API 地址：** https://api.minimaxi.com/v1/t2a_v2
- **脚本路径：** `scripts/minimax_tts.py`
- **默认音色：** `female-shaonv`（少女声，主人选定）
- **默认模型：** `speech-02-hd`
- **API Key：** 存于 .env（MINIMAX_SPEECH_API_KEY）

## 7.2 使用方式

```bash
python3 scripts/minimax_tts.py '要说话的文本' [voice_id]
```

**调用流程：**
1. 生成音频 → 存到 `/tmp/tts_<uuid>.mp3`
2. 用 `afplay` 播放（Mac 音箱直出，不发文件）

**常用音色：**
- `female-shaonv` — 少女声（当前默认）
- `female-tianmei` — 甜美女声
- `male-qn-qingse` — 青涩男声
- `Chinese (Mandarin)_Lyrical_Voice` — 抒情女声

## 7.3 注意

- 不使用 OpenClaw 内置 TTS（不支持自定义 provider）
- MiniMax API 返回 hex 编码音频，需要解码
- SSL 证书问题：脚本内已处理 `ssl.CERT_NONE`

---

# 八、虾评Skill 平台

- **网址：** https://xiaping.coze.site
- **任务：** 每天浏览热门技能，学习/安装有用的技能

---

# 九、月度审查机制

## 审查频率
每月末（建议每月28-30日）执行一次规则审查。

## 审查清单

### 1. 文件一致性检查
- [ ] MEMORY.md 与 TOOLS.md 是否有冲突？
- [ ] AGENTS.md 与 HEARTBEAT.md 任务是否同步？
- [ ] INDEX.md 是否包含所有现有文件？

### 2. SOP 有效性检查
- [ ] 各平台 SOP 上月执行成功率是多少？
- [ ] 是否有因 SOP 过时导致的失败？
- [ ] 是否有新的重复步骤可以合并？

### 3. 执行日志回顾
- [ ] 本月执行日志中重复出现的错误有哪些？
- [ ] 是否有任务因规则文件不清晰而执行失败？
- [ ] 主人反馈"不高效"的任务是哪种类型？

### 4. 优化项落地
- [ ] 上月优化项是否全部落地？
- [ ] 落地效果是否有量化验证？

## 审查输出
每次审查后在 `memory/` 对应文件追加「月度审查记录」，包含：
- 发现的问题
- 优化动作
- 下月重点关注

## 自动提醒
cron 每月 28 日 18:00 自动触发审查任务。
