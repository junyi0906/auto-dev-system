#!/usr/bin/env python3
"""
外接摄像头录制应用 - 自动录制版本
启动后自动开始录制
"""

import os
import sys
import time
import subprocess
from pathlib import Path
import re

def get_available_cameras():
    """获取可用摄像头"""
    result = subprocess.run(
        ["ffmpeg", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
        capture_output=True, text=True
    )
    
    cameras = []
    in_video_section = False
    
    for line in result.stderr.split('\n'):
        if 'AVFoundation video devices:' in line:
            in_video_section = True
            continue
        
        if in_video_section:
            if not line.strip() or 'AVFoundation audio devices:' in line:
                break
            
            match = re.search(r'\[(\d+)\]\s+(.+)', line)
            if match:
                idx = match.group(1)
                name = match.group(2).strip()
                if 'Audio' not in name and 'screen' not in name.lower():
                    cameras.append((idx, name))
    
    return cameras

def record_camera(camera_name="2K USB Camera", duration=10):
    """录制摄像头视频"""
    
    # 关闭可能占用摄像头的应用
    print("关闭可能占用摄像头的应用...")
    subprocess.run(["osascript", "-e", 'tell application "QuickTime Player" to quit'], capture_output=True)
    subprocess.run(["osascript", "-e", 'tell application "Photo Booth" to quit'], capture_output=True)
    time.sleep(2)
    
    # 打开 Photo Booth 并切换到外接摄像头
    print("打开 Photo Booth...")
    subprocess.run(["/usr/bin/open", "-a", "Photo Booth"], capture_output=True)
    time.sleep(3)
    
    try:
        subprocess.run([
            "osascript", "-e", 
            'tell application "System Events" to tell menu "摄像头" of menu bar item "摄像头" of menu bar 1 of application process "Photo Booth" to click menu item "2K USB Camera"'
        ], capture_output=True)
        time.sleep(2)
    except:
        pass
    
    # 关闭 Photo Booth
    subprocess.run(["osascript", "-e", 'tell application "Photo Booth" to quit'], capture_output=True)
    time.sleep(1)
    
    # 设置输出路径
    output_dir = Path.home() / ".openclaw" / "workspace" / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"recording_{timestamp}.mp4"
    
    print(f"开始录制 {camera_name}...")
    print(f"输出文件: {output_path}")
    print(f"录制时长: {duration} 秒")
    
    # 录制
    cmd = [
        "ffmpeg", "-f", "avfoundation", "-framerate", "30",
        "-video_size", "1920x1440", "-i", camera_name,
        "-t", str(duration), "-c:v", "libx264", "-preset", "fast",
        str(output_path), "-y"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=duration+10)
    
    if result.returncode == 0 and output_path.exists():
        size = output_path.stat().st_size / 1024 / 1024
        print(f"✅ 录制完成! 文件大小: {size:.2f} MB")
        print(f"📁 文件位置: {output_path}")
        return str(output_path)
    else:
        print(f"❌ 录制失败")
        print(result.stderr[-300:])
        return None

def main():
    print("=" * 50)
    print("外接摄像头自动录制应用")
    print("=" * 50)
    
    # 获取可用摄像头
    print("\n可用摄像头:")
    cameras = get_available_cameras()
    for idx, cam in cameras:
        print(f"  [{idx}] {cam}")
    
    # 选择外接摄像头
    camera_name = None
    for idx, cam in cameras:
        if "USB" in cam and "Camera" in cam:
            camera_name = cam
            break
    
    if not camera_name and cameras:
        camera_name = cameras[0][1]
    
    if not camera_name:
        print("❌ 未找到可用摄像头！")
        return
    
    print(f"\n使用摄像头: {camera_name}")
    
    # 录制10秒
    result = record_camera(camera_name, duration=10)
    
    if result:
        print(f"\n✅ 成功! 视频已保存到: {result}")
    else:
        print("\n❌ 录制失败!")

if __name__ == "__main__":
    main()
