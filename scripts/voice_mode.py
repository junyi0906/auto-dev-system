#!/usr/bin/env python3
"""语音模式开关控制"""
import os, sys

STATE_FILE = "/tmp/voice_mode.txt"

def get():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return f.read().strip()
    return "off"

def set(mode):
    with open(STATE_FILE, "w") as f:
        f.write(mode)
    print(f"Voice mode: {mode}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(get())
    elif sys.argv[1] == "on":
        set("on")
    elif sys.argv[1] == "off":
        set("off")
    else:
        print("Usage: voice_mode.py [on|off]")
