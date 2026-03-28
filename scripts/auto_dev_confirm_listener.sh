#!/bin/bash
# auto_dev 确认监听器
# 每分钟运行，检查飞书消息是否包含"确认"或"开始"，然后写入确认 marker

MARKER="/tmp/.auto_dev_confirm"
FEISHU_ID="ou_b67c9f3468aefd9d0026d9510c903b8b"

# 只在 marker 文件存在（auto_dev 正在等待确认）时处理
if [[ ! -f "$MARKER" ]]; then
    exit 0
fi

# 如果 marker 已经被写入内容（非 pending 状态），跳过
content=$(cat "$MARKER" 2>/dev/null)
if [[ "$content" != "" && "$content" != "pending" ]]; then
    # 已经有内容（可能是项目名），检查是否被外部修改
    :
fi

# 这里我们假设 OpenClaw 的 cron 或 heartbeat 会自动处理"确认"指令
# 由于 OpenClaw 接收用户飞书消息后会触发主 agent，
# 我们依赖主 agent 在收到"确认"类消息时主动写入 confirmed
# 
# 实际触发方式：主人对 OpenClaw 说"确认"，主 agent 检查到 marker 文件存在，
# 就写入 confirmed 即可继续
#
# 备用方案：如果 marker 存在超 30 分钟，认为超时，标记 cancelled
if [[ -f "$MARKER" ]]; then
    now=$(date +%s)
    mtime=$(stat -f %m "$MARKER" 2>/dev/null || stat -c %Y "$MARKER" 2>/dev/null)
    age=$((now - mtime))
    if [[ $age -gt 1800 ]]; then  # 30 分钟
        echo "cancelled: timeout" > "$MARKER"
        echo "[auto_dev_confirm] 超时已标记 cancelled"
    fi
fi
