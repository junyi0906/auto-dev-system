#!/usr/bin/env python3
"""
llm_call.py — MiniMax LLM 调用封装
用法：python3 scripts/llm_call.py <system_prompt> <user_prompt> [model] [max_tokens]
"""
import sys, os, json, urllib.request, urllib.error, ssl

API_KEY = os.environ.get("MINIMAX_API_KEY", "")
API_BASE = "https://api.minimaxi.com/v1"
DEFAULT_MODEL = "MiniMax-M2.7-Highspeed"
MAX_TOKENS = 8192
TEMPERATURE = 0.3

def llm_call(system_prompt: str, user_prompt: str, model: str = DEFAULT_MODEL,
             max_tokens: int = MAX_TOKENS, temperature: float = TEMPERATURE) -> str:
    """调用 MiniMax LLM，返回文本内容"""
    api_key = API_KEY
    if not api_key:
        # Fallback: try to read from .env
        env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    if line.startswith("MINIMAX_API_KEY="):
                        api_key = line.split("=", 1)[1].strip()
                        break
    if not api_key:
        raise RuntimeError("MINIMAX_API_KEY not found")

    ctx = ssl._create_unverified_context()

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "max_tokens": max_tokens,
        "temperature": temperature
    }

    req = urllib.request.Request(
        f"{API_BASE}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, context=ctx, timeout=120) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            return result["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8") if e.fp else ""
        raise RuntimeError(f"HTTP {e.code}: {error_body}")
    except Exception as e:
        raise RuntimeError(f"LLM call failed: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python3 llm_call.py <system_prompt> <user_prompt> [model] [max_tokens]")
        sys.exit(1)

    system_prompt = sys.argv[1]
    user_prompt = sys.argv[2]
    model = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_MODEL
    max_tokens = int(sys.argv[4]) if len(sys.argv) > 4 else MAX_TOKENS

    try:
        result = llm_call(system_prompt, user_prompt, model, max_tokens)
        print(result)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
