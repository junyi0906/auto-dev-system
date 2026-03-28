#!/bin/bash
# 录制外接摄像头视频

# 关闭可能占用摄像头的应用
osascript -e 'tell application "QuickTime Player" to quit' 2>/dev/null
osascript -e 'tell application "Photo Booth" to quit' 2>/dev/null
sleep 1

OUTPUT_DIR="$HOME/.openclaw/workspace/output"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
OUTPUT_FILE="$OUTPUT_DIR/recording_$TIMESTAMP.mp4"

echo "开始录制外接摄像头..."
echo "输出文件: $OUTPUT_FILE"

# 使用 ffmpeg 录制外接摄像头
ffmpeg -f avfoundation -framerate 30 -video_size 1920x1440 -i "2K USB Camera" \
    -t 10 -c:v libx264 -preset fast "$OUTPUT_FILE" -y 2>&1 | tail -10

if [ -f "$OUTPUT_FILE" ]; then
    echo "录制完成！"
    echo "文件: $OUTPUT_FILE"
    ls -lh "$OUTPUT_FILE"
else
    echo "录制失败，尝试使用内置摄像头..."
    # 如果外接摄像头失败，使用内置摄像头
    ffmpeg -f avfoundation -framerate 30 -video_size 1280x720 -i "MacBook Air相机" \
        -t 10 -c:v libx264 -preset fast "$OUTPUT_FILE" -y 2>&1 | tail -10
    if [ -f "$OUTPUT_FILE" ]; then
        echo "内置摄像头录制完成！"
        ls -lh "$OUTPUT_FILE"
    else
        echo "录制失败"
    fi
fi
