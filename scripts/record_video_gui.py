#!/usr/bin/env python3
"""
外接摄像头录制应用 - 图形界面版本（带预览）
"""

import os
import sys
import time
import subprocess
import threading
from pathlib import Path
import re
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import cv2

class CameraRecorderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("外接摄像头录制应用")
        self.root.geometry("1000x750")
        
        self.is_recording = False
        self.is_previewing = False
        self.output_path = None
        self.capture = None
        self.preview_thread = None
        self.recording_process = None
        self.is_unlimited = False
        
        # 摄像头选项
        self.cameras = self.get_available_cameras()
        
        self.setup_ui()
        self.start_preview()
    
    def setup_ui(self):
        """设置界面"""
        
        # 顶部控制栏 - 白色背景
        top_frame = tk.Frame(self.root, height=70, bg="white", relief=tk.RIDGE, bd=2)
        top_frame.pack(fill=tk.X, padx=0, pady=0)
        
        # 摄像头选择
        tk.Label(top_frame, text="摄像头", bg="white", font=("Arial", 12, "bold")).pack(side=tk.LEFT, padx=10)
        
        self.cam_var = tk.StringVar()
        cam_combo = ttk.Combobox(top_frame, textvariable=self.cam_var, state="readonly", width=20, font=("Arial", 12))
        cam_combo['values'] = [cam[1] for cam in self.cameras]
        if cam_combo['values']:
            cam_combo.current(0)
        cam_combo.pack(side=tk.LEFT, padx=5)
        cam_combo.bind('<<ComboboxSelected>>', self.on_camera_changed)
        
        # 时长选择
        tk.Label(top_frame, text="时长", bg="white", font=("Arial", 12, "bold")).pack(side=tk.LEFT, padx=30)
        
        self.duration_var = tk.StringVar(value="10")
        duration_combo = ttk.Combobox(top_frame, textvariable=self.duration_var, state="readonly", width=10, font=("Arial", 12))
        duration_combo['values'] = ["10", "30", "60", "120", "不限时"]
        duration_combo.pack(side=tk.LEFT, padx=5)
        tk.Label(top_frame, text="秒", bg="white", font=("Arial", 12)).pack(side=tk.LEFT)
        
        # 录制按钮 - 两个按钮
        btn_frame = tk.Frame(top_frame, bg="white")
        btn_frame.pack(side=tk.RIGHT, padx=15)
        
        self.record_btn = tk.Button(btn_frame, text="🎬 开始录制", command=self.start_recording, 
                                   bg="#e74c3c", fg="white", font=("Arial", 14, "bold"), 
                                   width=12, relief=tk.RAISED, bd=3)
        self.record_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = tk.Button(btn_frame, text="⏹ 停止", command=self.stop_recording, 
                                 bg="#7f8c8d", fg="white", font=("Arial", 14, "bold"), 
                                 width=10, relief=tk.RAISED, bd=3, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        # 状态显示 - 深色文字
        self.status_label = tk.Label(top_frame, text="预览中", bg="white", font=("Arial", 14, "bold"), fg="black")
        self.status_label.pack(side=tk.RIGHT, padx=20)
        
        # 中间视频预览区域 - 占据主要空间
        self.preview_frame = tk.Frame(self.root, bg="black", relief=tk.SUNKEN, bd=2)
        self.preview_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.preview_label = tk.Label(self.preview_frame, text="正在启动预览...", bg="black", fg="white", font=("Arial", 24))
        self.preview_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        # 底部状态栏
        bottom_frame = tk.Frame(self.root, height=35, bg="white", relief=tk.RIDGE, bd=1)
        bottom_frame.pack(fill=tk.X, padx=0, pady=0)
        
        self.output_label = tk.Label(bottom_frame, text="", bg="white", font=("Arial", 11), fg="black")
        self.output_label.pack(side=tk.LEFT, padx=10)
    
    def on_camera_changed(self, event):
        """摄像头切换事件"""
        self.status_label.config(text="切换中...", fg="orange")
        if self.is_previewing:
            self.is_previewing = False
            time.sleep(0.5)
        self.start_preview()
    
    def get_available_cameras(self):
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
    
    def start_preview(self):
        """开始预览"""
        if self.is_previewing:
            return
        
        self.is_previewing = True
        self.preview_thread = threading.Thread(target=self.preview_loop)
        self.preview_thread.daemon = True
        self.preview_thread.start()
    
    def preview_loop(self):
        """预览循环 - 使用 Photo Booth 预览"""
        selected_cam = self.cam_var.get()
        camera_idx = "0"
        for idx, name in self.cameras:
            if name == selected_cam:
                camera_idx = idx
                break
        
        # 先关闭可能占用摄像头的应用
        subprocess.run(["osascript", "-e", 'tell application "QuickTime Player" to quit'], capture_output=True)
        subprocess.run(["osascript", "-e", 'tell application "Photo Booth" to quit'], capture_output=True)
        time.sleep(1)
        
        # 使用 Photo Booth 打开摄像头进行预览
        subprocess.run(["/usr/bin/open", "-a", "Photo Booth"], capture_output=True)
        time.sleep(3)
        
        # 切换到选中的摄像头
        cam_name_for_menu = "2K USB Camera" if "USB" in selected_cam else selected_cam
        try:
            subprocess.run([
                "osascript", "-e", 
                f'tell application "System Events" to tell menu "摄像头" of menu bar item "摄像头" of menu bar 1 of application process "Photo Booth" to click menu item "{cam_name_for_menu}"'
            ], capture_output=True)
            time.sleep(1)
        except:
            pass
        
        # 显示提示让用户看 Photo Booth 窗口
        self.root.after(0, lambda: self.preview_label.config(text="请查看 Photo Booth 窗口\n中的摄像头画面", fg="white"))
        
        # 保持预览状态
        while self.is_previewing:
            time.sleep(0.5)
    
    def start_recording(self):
        """开始录制"""
        if self.is_recording:
            return
        
        selected_cam = self.cam_var.get()
        camera_idx = None
        for idx, name in self.cameras:
            if name == selected_cam:
                camera_idx = idx
                break
        
        if not camera_idx:
            messagebox.showerror("错误", "请选择摄像头")
            return
        
        # 检查是否是不限时录制
        duration_str = self.duration_var.get()
        if duration_str == "不限时":
            self.is_unlimited = True
            duration = 3600  # 临时设置为1小时
        else:
            self.is_unlimited = False
            try:
                duration = int(duration_str)
            except:
                duration = 10
        
        # 更新界面
        self.is_recording = True
        self.record_btn.config(text="录制中...", bg="#c0392b", state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        if self.is_unlimited:
            self.status_label.config(text="录制中(不限时)", fg="red")
            self.output_label.config(text="正在录制... 点击停止按钮结束")
        else:
            self.status_label.config(text="录制中", fg="red")
            self.output_label.config(text=f"正在录制 {duration} 秒...")
        
        # 停止预览
        self.is_previewing = False
        time.sleep(0.5)
        
        # 开始录制
        thread = threading.Thread(target=self.recording_thread, args=(camera_idx, duration))
        thread.start()
    
    def recording_thread(self, camera_idx, duration):
        """录制线程 - 使用与预览相同的方式"""
        selected_cam = self.cam_var.get()
        
        # 先关闭可能占用摄像头的应用
        subprocess.run(["osascript", "-e", 'tell application "QuickTime Player" to quit'], capture_output=True)
        subprocess.run(["osascript", "-e", 'tell application "Photo Booth" to quit'], capture_output=True)
        time.sleep(1)
        
        # 打开 Photo Booth 并切换摄像头
        subprocess.run(["/usr/bin/open", "-a", "Photo Booth"], capture_output=True)
        time.sleep(3)
        
        cam_name_for_menu = "2K USB Camera" if "USB" in selected_cam else selected_cam
        try:
            subprocess.run([
                "osascript", "-e", 
                f'tell application "System Events" to tell menu "摄像头" of menu bar item "摄像头" of menu bar 1 of application process "Photo Booth" to click menu item "{cam_name_for_menu}"'
            ], capture_output=True)
            time.sleep(2)
        except:
            pass
        
        # 关闭 Photo Booth
        subprocess.run(["osascript", "-e", 'tell application "Photo Booth" to quit'], capture_output=True)
        time.sleep(1)
        
        # 现在录制
        output_dir = Path.home() / ".openclaw" / "workspace" / "output"
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        self.output_path = output_dir / f"recording_{timestamp}.mp4"
        
        cmd = [
            "ffmpeg", "-f", "avfoundation", "-framerate", "30",
            "-video_size", "1920x1440", "-i", selected_cam,
            "-t", str(duration), "-c:v", "libx264", "-preset", "fast",
            str(self.output_path), "-y"
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=duration+10)
            
            if result.returncode == 0 and self.output_path.exists():
                self.root.after(0, self.recording_finished, True)
            else:
                self.root.after(0, self.recording_finished, False, result.stderr[-200:])
        except Exception as e:
            self.root.after(0, self.recording_finished, False, str(e))
    
    def recording_finished(self, success, error_msg=None):
        """录制完成"""
        self.is_recording = False
        self.recording_process = None
        self.record_btn.config(text="🎬 开始录制", bg="#e74c3c", state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        
        if success and self.output_path and self.output_path.exists():
            self.status_label.config(text="录制完成", fg="green")
            size = self.output_path.stat().st_size / 1024 / 1024
            self.output_label.config(text=f"已保存: {self.output_path}")
            messagebox.showinfo("成功", f"视频已保存!\n大小: {size:.2f} MB")
        else:
            self.status_label.config(text="录制失败", fg="red")
            messagebox.showerror("失败", error_msg or "录制失败")
        
        # 恢复预览
        self.start_preview()
    
    def stop_recording(self):
        """停止录制"""
        if self.recording_process:
            self.recording_process.terminate()
            self.output_label.config(text="正在停止...")
    
    def on_closing(self):
        """关闭程序"""
        self.is_previewing = False
        self.is_recording = False
        if self.capture:
            self.capture.release()
        self.root.destroy()

def main():
    root = tk.Tk()
    app = CameraRecorderApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
