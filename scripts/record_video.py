#!/usr/bin/env python3
"""
外接摄像头录制应用 v4
使用 subprocess 调用 ffmpeg 录制
"""

import os
import sys
import time
import subprocess
from pathlib import Path
import re

def get_available_cameras():
    """获取可用的摄像头列表"""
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

def record_camera(camera_name="2K USB Camera", duration=10, output_path=None):
    """录制摄像头视频"""
    
    if output_path is None:
        output_dir = Path.home() / ".openclaw" / "workspace" / "output"
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        output_path = output_dir / f"recording_{timestamp}.mp4"
    
    print(f"开始录制 {camera_name}...")
    print(f"输出文件: {output_path}")
    
    # 先关闭可能占用摄像头的应用
    print("关闭可能占用摄像头的应用...")
    subprocess.run(["osascript", "-e", 'tell application "QuickTime Player" to quit'], 
                   capture_output=True, timeout=5)
    subprocess.run(["osascript", "-e", 'tell application "Photo Booth" to quit'], 
                   capture_output=True, timeout=5)
    time.sleep(2)
    
    # 使用 ffmpeg 直接录制
    cmd = [
        "ffmpeg",
        "-f", "avfoundation",
        "-framerate", "30",
        "-video_size", "1920x1440",
        "-i", camera_name,
        "-t", str(duration),
        "-c:v", "libx264",
        "-preset", "fast",
        str(output_path),
        "-y"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    
    if result.returncode != 0:
        print(f"录制失败!")
        print(result.stderr[-500:])
        return None
    
    if output_path.exists():
        size = output_path.stat().st_size
        print(f"录制完成! 文件大小: {size / 1024 / 1024:.2f} MB")
        print(f"视频路径: {output_path}")
        return str(output_path)
    else:
        print("录制失败：文件未创建")
        return None

def main():
    print("=" * 50)
    print("外接摄像头录制应用 v4.0")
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
        print("未找到可用摄像头！")
        return
    
    print(f"\n使用摄像头: {camera_name}")
    
    # 录制
    result = record_camera(camera_name, duration=10)
    
    if result:
        print(f"\n✅ 成功! 视频已保存")
    else:
        print("\n❌ 录制失败！")

if __name__ == "__main__":
    main()
