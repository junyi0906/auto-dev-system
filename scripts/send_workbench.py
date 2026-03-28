#!/usr/bin/env python3
"""
send_workbench.py — 渲染并推送工作台到飞书
"""
import subprocess, sys, os

WORKSPACE = "/Users/mima1234/.openclaw/workspace"

result = subprocess.run(
    ["python3", f"{WORKSPACE}/scripts/render_workbench.py"],
    capture_output=True, text=True, cwd=WORKSPACE,
    env={**os.environ, "WORKSPACE": WORKSPACE}
)
output = result.stdout.strip() if result.returncode == 0 else f"渲染失败：{result.stderr}"

print(output)  # Also output to stdout for Feishu
