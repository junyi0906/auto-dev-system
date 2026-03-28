#!/usr/bin/env python3
"""MiniMax TTS 封装 - 阿爪专用语音"""
import sys, os, uuid, subprocess

API_KEY = "sk-api-3hTnG-BtSmpOEeAB3loAyAvkTohk4EKfrpG8WF1hnoY3eKoK4d-KxwEZKgkQk6KhPkDcA_Gq5YZcvyUevjv-LqOizZAMPK6VjVtSa7QEgONHsWsHIzMEzyY"
API_URL = "https://api.minimaxi.com/v1/t2a_v2"

# 默认音色配置
DEFAULT_VOICE = "female-shaonv"
DEFAULT_MODEL = "speech-02-hd"
DEFAULT_SPEED = 1.0
DEFAULT_VOL = 1.0
DEFAULT_PITCH = 0
DEFAULT_EMOTION = "happy"
DEFAULT_SAMPLE_RATE = 32000
DEFAULT_BITRATE = 128000
DEFAULT_FORMAT = "mp3"

def tts(text, voice_id=DEFAULT_VOICE, model=DEFAULT_MODEL, speed=DEFAULT_SPEED,
        vol=DEFAULT_VOL, pitch=DEFAULT_PITCH, emotion=DEFAULT_EMOTION,
        sample_rate=DEFAULT_SAMPLE_RATE, bitrate=DEFAULT_BITRATE,
        output_format="hex", filename=None):
    """调用 MiniMax TTS API，返回音频文件路径"""
    import urllib.request, json

    payload = {
        "model": model,
        "text": text,
        "stream": False,
        "voice_setting": {
            "voice_id": voice_id,
            "speed": speed,
            "vol": vol,
            "pitch": pitch,
            "emotion": emotion
        },
        "audio_setting": {
            "sample_rate": sample_rate,
            "bitrate": bitrate,
            "format": DEFAULT_FORMAT,
            "channel": 1
        },
        "output_format": output_format
    }

    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    import ssl
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    base_resp = data.get("base_resp", {})
    if base_resp.get("status_code") != 0:
        raise Exception(f"TTS API error: {base_resp.get('status_msg')}")

    if output_format == "hex":
        hex_audio = data["data"]["audio"]
        audio_bytes = bytes.fromhex(hex_audio)
    else:
        audio_bytes = data["data"]["audio"]  # already bytes if url mode

    # 保存文件
    if filename is None:
        filename = f"/tmp/tts_{uuid.uuid4().hex}.mp3"
    with open(filename, "wb") as f:
        f.write(audio_bytes)

    return filename, data.get("extra_info", {})

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python3 minimax_tts.py '要说话的文本' [voice_id]")
        sys.exit(1)

    text = sys.argv[1]
    voice_id = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_VOICE

    try:
        filepath, info = tts(text, voice_id=voice_id)
        print(f"OK:{filepath}")
        if info:
            print(f"INFO: {info.get('audio_length',0)/1000:.1f}s, {info.get('audio_size',0)} bytes")
    except Exception as e:
        print(f"ERROR:{e}", file=sys.stderr)
        sys.exit(1)
