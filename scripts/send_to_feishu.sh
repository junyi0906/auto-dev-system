#!/bin/bash
# 飞书发送文件辅助脚本
# 用法: ./send_to_feishu.sh <文件路径> <target用户ID>

FILE_PATH="$1"
TARGET="$2"

if [ -z "$FILE_PATH" ] || [ -z "$TARGET" ]; then
    echo "用法: ./send_to_feishu.sh <文件路径> <target用户ID>"
    echo "示例: ./send_to_feishu.sh ~/Desktop/screenshot.png ou_xxx"
    exit 1
fi

# 复制到 output 目录
FILENAME=$(basename "$FILE_PATH")
DEST_PATH="$HOME/.openclaw/workspace/output/$FILENAME"

cp "$FILE_PATH" "$DEST_PATH"
echo "已复制到: $DEST_PATH"

# 这里返回路径，让阿爪用这个路径发送
echo "$DEST_PATH"
