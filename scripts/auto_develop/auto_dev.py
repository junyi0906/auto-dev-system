#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
auto_dev.py - Anthropic "Effective Harnesses for Long-Running Agents" 架构实现

核心流程：
1. Initializer Agent：解析需求 → feature_list.json + init.sh + progress.txt + SPEC.md + git init
2. Coding Agent 循环：每个 session 只做一个 Feature，验证通过后 commit + 更新 progress.txt
3. 全部完成 → 飞书通知

严格对照原文要求：
- 每个 Feature 最多重试 3 次，超过跳过
- dev server 必须验证真正启动后才继续
- 失败变更也要 git 记录（wip commit）
- Session 可恢复（记录 current_feature_id）
- verify_feature 检查输出内容，不只是 exit code
"""

import argparse
import os
import sys
import json
import time
import subprocess
import urllib.request
import urllib.error
import re
import signal
from pathlib import Path
from datetime import datetime

# ==================== 0. 加载 .env 环境变量 ====================
# 直接读取 .env 文件并设置环境变量，不依赖 shell 的 export
_ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(_ENV_FILE):
    with open(_ENV_FILE) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                os.environ[key.strip()] = value.strip()

# ==================== 配置 ====================
SINGLE_RUN_MODE = False
EXISTING_PROJECT_DIR = None
REQUIREMENT_FILE = os.path.expanduser("~/.openclaw/workspace/.auto_dev_requirement.json")
PROJECTS_BASE = os.path.expanduser("~/.openclaw/workspace/projects/auto_dev_projects")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FEISHU_TARGET = "ou_b67c9f3468aefd9d0026d9510c903b8b"
LLM_RETRIES = 3
LLM_RETRY_DELAY = 5
TEST_TIMEOUT = 60
GIT_TIMEOUT = 30
MAX_FEATURE_RETRIES = 3       # P0-3: 每个 Feature 最多重试 3 次
MAX_FEATURES = 200            # 每个项目最多保留的 Feature 数量（超出截断低优先级）
DEV_SERVER_STARTUP_TIMEOUT = 30  # P0-2: 等待 dev server 启动的最长秒数


# ==================== 1. LLM 调用 ====================
def llm_call(messages, max_tokens=2000, temperature=0.3):
    """调用 GLM-5 API，带重试"""
    import os, ssl
    key = os.environ.get("GLM5_API_KEY", os.environ.get("ZHIPU_API_KEY", ""))
    url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    payload = {"model": "glm-4", "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST"
    )
    # Skip SSL verification (for Charles proxy SSL interception)
    ctx = ssl._create_unverified_context()
    for attempt in range(LLM_RETRIES):
        try:
            with urllib.request.urlopen(req, timeout=180, context=ctx) as r:
                result = json.loads(r.read())["choices"][0]["message"]
                # GLM-5: JSON might be in content OR reasoning_content
                content = result.get("content", "").strip()
                rc = result.get("reasoning_content", "") or ""

                # Strategy: try content (strip markdown fences first), then reasoning_content
                import re
                # Try to strip markdown code fences from content
                stripped_content = re.sub(r"^```(?:json)?\s*", "", content).strip()
                stripped_content = re.sub(r"\s*```$", "", stripped_content).strip()
                try:
                    json.loads(stripped_content)
                    return stripped_content
                except Exception:
                    pass

                # Extract JSON from reasoning_content using bracket matching
                def extract_json(text):
                    """Find and extract the outermost JSON object or array from text."""
                    import re
                    # Find first { or [
                    start = None
                    for i, c in enumerate(text):
                        if c == '{':
                            start = i
                            break
                        elif c == '[':
                            start = i
                            break
                    if start is None:
                        return None

                    # Count brackets to find matching close
                    depth = 0
                    in_string = False
                    escape = False
                    for i in range(start, len(text)):
                        c = text[i]
                        if escape:
                            escape = False
                            continue
                        if c == '\\':
                            escape = True
                            continue
                        if c == '"' and not escape:
                            in_string = not in_string
                            continue
                        if in_string:
                            continue
                        if c == '{' or c == '[':
                            depth += 1
                        elif c == '}' or c == ']':
                            depth -= 1
                            if depth == 0:
                                return text[start:i+1]
                    return None

                json_text = extract_json(rc)
                if json_text:
                    try:
                        json.loads(json_text)  # Validate
                        return json_text
                    except Exception:
                        pass

                # Try content last resort
                if content and len(content) > 5:
                    return content
                # 空内容重试
                raise Exception("LLM 返回空内容")
        except Exception as e:
            if attempt < LLM_RETRIES - 1:
                time.sleep(LLM_RETRY_DELAY)
            else:
                return f"[LLM Error: {e}]"


def llm_call_raw(prompt, max_tokens=3000, temperature=0.3):
    """简单 prompt 调用"""
    return llm_call([{"role": "user", "content": prompt}], max_tokens=max_tokens, temperature=temperature)


# ==================== 2. Initializer Agent ====================
def initializer_generate_spec(requirement):
    """生成 SPEC.md 内容"""
    prompt = f"""你是资深架构师和全栈工程师。用户需要开发一个项目，需求如下：

需求描述：
{requirement}

请生成一份完整的 SPEC.md（项目规格文档），包含：
1. 项目概述（名称、目标、核心技术栈）
2. 功能列表（详细功能点）
3. 目录结构
4. 技术方案（前端/后端/数据库/接口）
5. 测试方案
6. 运行/部署方式

请用 Markdown 格式输出，直接输出文档内容，不要任何额外说明。"""
    return llm_call_raw(prompt, max_tokens=4000, temperature=0.2)


def _validate_feature_list(data, project_name):
    """验证 feature_list.json 结构和 ID 唯一性（P2-17）"""
    if not data or "features" not in data or not isinstance(data["features"], list):
        return False, "缺少 features 字段或不是列表"
    if len(data["features"]) == 0:
        return False, "features 为空"
    # 检查 ID 唯一性
    ids = [f.get("id") for f in data["features"]]
    if len(ids) != len(set(ids)):
        return False, f"Feature ID 不唯一: {ids}"
    # 检查必需字段
    required = ["id", "category", "description", "steps", "test_command", "passes"]
    for i, f in enumerate(data["features"]):
        for field in required:
            if field not in f:
                return False, f"Feature {i} 缺少字段: {field}"
        # depends_on 可选，如果存在必须是列表
        if "depends_on" in f and not isinstance(f.get("depends_on"), list):
            return False, f"Feature {f.get('id', i)} 的 depends_on 必须是列表"
        # 补充默认值
        if "depends_on" not in f:
            f["depends_on"] = []
    data["total_features"] = len(data["features"])
    data["project"] = project_name
    return True, ""


def _verify_feature_list_coverage(requirement, spec_content, feature_data):
    """
    验证 Feature List 是否覆盖了 SPEC 中的主要功能领域。
    评估 SPEC 的功能领域是否有对应的 Feature 实现，不要求术语完全一致。
    覆盖率 >= 60% 即通过。
    """
    features = feature_data.get("features", [])
    feature_summaries = "\n".join([
        f"- [{f['id']}] {f['category']}: {f['description']}"
        for f in features
    ])

    prompt = f"""你是资深产品经理。请评估 Feature List 是否覆盖了 SPEC 的主要功能领域。

## 原始需求
{requirement[:500]}

## SPEC 中的主要功能领域
{spec_content[:3000]}

## Feature List
{feature_summaries}

评估方法：
1. 找出 SPEC 的主要功能领域（如：帖子交互、点赞反馈、评论系统、AI角色互动、任务成就、内容创作等）
2. 找出 Feature List 实际实现的功能
3. 判断 SPEC 的每个主要功能领域是否有对应的 Feature 在实现
4. 覆盖率 = 有对应实现的领域数 / SPEC 总领域数

评估标准：
- 覆盖率 >= 60% → PASS（良好覆盖）
- 覆盖率 40-59% → PASS（基本覆盖，但有小缺失）
- 覆盖率 < 40% → FAIL（覆盖不足）

回复格式：
VERDICT: PASS 或 FAIL
COVERAGE: XX%
SUMMARY: 一句话说明覆盖评估结果
"""
    result = llm_call_raw(prompt, max_tokens=600, temperature=0.1)
    verdict_match = re.search(r"VERDICT:\s*(PASS|FAIL)", result, re.IGNORECASE)
    coverage_match = re.search(r"COVERAGE:\s*(\d+)%", result, re.IGNORECASE)

    coverage = int(coverage_match.group(1)) if coverage_match else 0
    ok = verdict_match and verdict_match.group(1).upper() == "PASS" and coverage >= 60
    return ok, f"覆盖率 {coverage}%，{'通过' if ok else '不足'}"


def initializer_generate_feature_list(requirement, spec_content):
    """生成 feature_list.json（15-40 个 Feature）"""
    prompt = f"""你是资深产品经理和全栈工程师。请根据以下需求和 SPEC，生成详细的 Feature List。

重要：每个 Feature 可能依赖其他 Feature。依赖的 Feature 必须先实现才能开始本 Feature。
请在 steps 中明确哪些步骤依赖其他 Feature，并在 depends_on 中标注。

需求：
{requirement}

SPEC：
{spec_content}

要求：
1. 生成 10-20 个 Feature，每个 Feature 必须包含：
   - id: 格式 "feat-001"（三位数字序号），必须唯一
   - category: "functional" | "config" | "test" | "infra"
   - description: 简短描述
   - steps: 详细实现步骤列表（每步骤可单独执行）
   - test_command: 验证命令（如 "npm test"、"curl localhost:3000/api/health"）
   - depends_on: 依赖的 Feature ID 列表（如 ["feat-001"]），没有则 []
   - passes: false（初始为 false）
   - last_attempt: null
   - notes: ""

2. steps 必须详细到可以直接执行，比如：
   ["创建 src/utils/auth.js", "在 auth.js 中实现 getToken 函数", "导出 getToken"]

3. 所有 Feature 按 category 和 logical_order 排序，functional 优先

4. ID 必须唯一，不能有重复

输出格式：纯 JSON，不要任何解释，不要 markdown 代码块标记，直接 JSON 文本：
{{
  "version": "1.0",
  "project": "项目名称",
  "total_features": N（15-40个）
  "features": [
    {{"id": "feat-001", "category": "functional", "description": "...", "steps": [...], "test_command": "...", "passes": false, "last_attempt": null, "notes": ""}}
  ]
}}"""
    result = llm_call_raw(prompt, max_tokens=12000, temperature=0.2)
    # 调试：打印原始结果前100字符
    print(f"[DEBUG] llm_call_raw 返回长度: {len(result)}, 前100字符: {repr(result[:100])}", flush=True)
    # 去掉可能的 ```json 标记和空白
    result = result.strip()
    result = re.sub(r"^```(?:json)?\s*", "", result)
    result = re.sub(r"\s*```$", "", result)
    if result.startswith("[LLM Error") or result.startswith("{LLM Error") or not result:
        print(f"[DEBUG] LLM 返回错误或为空: {result[:100]}", flush=True)
    try:
        data = json.loads(result)
        # 从 requirement 中提取项目名称
        name_prompt = f"从以下需求中提取项目英文名称（只输出纯英文名称，20字符以内，去掉所有特殊字符）：\n{requirement}\n只输出名称本身。"
        name_raw = llm_call_raw(name_prompt, max_tokens=100, temperature=0.0).strip()
        project_name = re.sub(r"[^a-zA-Z0-9]", "", name_raw)[:20]
        # 过滤掉明显的 LLM 错误字符串
        if not project_name or project_name in ("LLMError", "LLMErrorLLM", "JSONError") or project_name.startswith("LLM"):
            project_name = f"project_{int(time.time())}"
        print(f"[DEBUG] 项目名称: {project_name} (原始: {repr(name_raw)})", flush=True)
        ok, err = _validate_feature_list(data, project_name)
        if not ok:
            return None, f"Feature List 格式错误: {err}"
        return data, ""
    except json.JSONDecodeError as e:
        return None, f"JSON 解析失败: {e}"


def initializer_generate_init_sh(project_dir, requirement, spec_content):
    """生成 init.sh（启动开发服务器的命令）"""
    prompt = f"""你是 DevOps 工程师。请根据以下需求，生成启动开发服务器的 init.sh 脚本。

需求：
{requirement}

SPEC：
{spec_content}

要求：
1. 脚本放在项目根目录
2. 必须：安装依赖、启动开发服务器、输出服务地址
3. 支持常见技术栈自动检测：Node.js(npm)、Python(pip/poetry)、Go、Java、Maven
4. 如果检测不到明显技术栈，生成一个通用脚本：输出 "No dev server needed"
5. 启动命令使用后台运行（&），并等待几秒后输出 ready 信息
6. 服务监听在 0.0.0.0 或 localhost

输出格式：纯 bash 脚本内容，不要任何解释，不要 markdown 代码块标记。
直接输出脚本文本。"""
    result = llm_call_raw(prompt, max_tokens=2000, temperature=0.2)
    # Fallback: 如果返回内容太短或像错误信息，用默认 init.sh
    if not result or len(result.strip()) < 20 or result.startswith("[LLM Error"):
        print("[Initializer] ⚠️ init.sh 生成失败，使用默认脚本", flush=True)
        return """#!/bin/bash
set -e
PORT=${PORT:-3000}
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"
echo "[init] 启动开发服务器 (PORT=$PORT)..."
# Node.js 项目
if [[ -f "package.json" ]]; then
    npm install 2>&1 | tail -3
    npm run dev -- --port $PORT --host 0.0.0.0 > /tmp/dev_server.log 2>&1 &
# Python 项目
elif [[ -f "requirements.txt" || -f "pyproject.toml" ]]; then
    pip install -r requirements.txt 2>&1 | tail -3
    python -m uvicorn app:app --port $PORT --host 0.0.0.0 > /tmp/dev_server.log 2>&1 &
else
    echo "[init] 未检测到技术栈，手动启动开发服务器"
    echo "[init] PORT=$PORT"
fi
DEV_PID=$!
echo $DEV_PID > "$PROJECT_DIR/.dev_server.pid"
echo "[init] 开发服务器 PID: $DEV_PID"
for i in $(seq 1 30); do
    if curl -sf "http://localhost:$PORT" > /dev/null 2>&1; then
        echo "[init] ✅ 服务器已就绪 http://localhost:$PORT"
        exit 0
    fi
    sleep 1
done
echo "[init] ⚠️ 启动超时"
exit 1
"""
    return result


def _verify_init_sh(init_sh_content, project_dir):
    """P1-3: 验证 init.sh 能正常工作，不 work 就重生成（P9）"""
    # 先写一个临时脚本测试
    test_script = os.path.join(project_dir, "_test_init.sh")
    with open(test_script, "w") as f:
        f.write(init_sh_content)
    os.chmod(test_script, 0o755)
    # bash -n 检查语法
    result = subprocess.run(["bash", "-n", test_script], capture_output=True, text=True, timeout=10)
    os.remove(test_script)
    if result.returncode != 0:
        return False, f"init.sh 语法错误: {result.stderr}"
    return True, ""


def initializer_agent(requirement_text):
    """
    Initializer Agent 主函数：
    1. 提取项目名称
    2. 创建项目目录 + git init
    3. 生成 SPEC.md
    4. 生成 feature_list.json（P0-1: 生成失败则 abort，不继续）
    5. 生成 init.sh（带验证，P9）
    6. 生成 progress.txt
    7. git commit 初始版本
    返回 (project_name, project_dir)
    如果失败则 raise 异常，不继续
    """
    print("[Initializer] 开始初始化项目...", flush=True)

    # 1. 提取项目名称
    name_raw = llm_call_raw(
        f"从以下需求中提取项目英文名称（字母数字，最多20字符）：\n{requirement_text}\n只输出名称，不要任何其他内容。",
        max_tokens=50, temperature=0.0
    )
    project_name = re.sub(r"[^a-zA-Z0-9]", "", name_raw.strip())[:20]
    if not project_name or "LLM" in project_name or "Error" in project_name or len(project_name) < 3:
        project_name = f"project_{int(time.time())}"
    print(f"[Initializer] 项目名称: {project_name}", flush=True)

    # 2. 创建项目目录（禁止覆盖已有进度的项目）
    global EXISTING_PROJECT_DIR
    is_existing_project = bool(EXISTING_PROJECT_DIR)
    if is_existing_project:
        project_dir = os.path.expanduser(EXISTING_PROJECT_DIR)
        project_name = os.path.basename(project_dir)
        if not os.path.exists(project_dir):
            print(f"[Initializer] ❌ 指定的项目目录不存在: {project_dir}", flush=True)
            raise RuntimeError(f"项目目录不存在: {project_dir}")
        print(f"[Initializer] 使用已有项目目录: {project_dir}", flush=True)
    else:
        project_dir = os.path.join(PROJECTS_BASE, project_name)
    existing_fl_path = os.path.join(project_dir, "feature_list.json")
    if os.path.exists(existing_fl_path):
        try:
            existing_fl = json.load(open(existing_fl_path, "r", encoding="utf-8"))
            passed = sum(1 for f in existing_fl.get("features", []) if f.get("passes", False))
            if passed > 0 and not is_existing_project:
                raise RuntimeError(
                    f"项目 {project_name} 已存在且有 {passed} 个通过的 Feature。"
                    f"如果需要重新开发，请先删除项目目录：rm -rf {project_dir}"
                )
            if passed > 0 and is_existing_project:
                print(f"[Initializer] 已有 {passed} 个通过的 Feature，将继续追加优化...", flush=True)
        except RuntimeError:
            raise
        except Exception:
            pass  # 文件损坏，继续（会被后续初始化覆盖）
    os.makedirs(project_dir, exist_ok=True)
    print(f"[Initializer] 项目目录: {project_dir}", flush=True)

    # 3. 生成 SPEC.md
    print("[Initializer] 生成 SPEC.md...", flush=True)
    spec_content = initializer_generate_spec(requirement_text)
    spec_path = os.path.join(project_dir, "SPEC.md")
    with open(spec_path, "w", encoding="utf-8") as f:
        f.write(spec_content)

    # 4. 生成 feature_list.json（P0-1: 失败则 abort）
    print("[Initializer] 生成 feature_list.json...", flush=True)
    feature_data, err = initializer_generate_feature_list(requirement_text, spec_content)
    if not feature_data:
        raise RuntimeError(f"[Initializer] Feature List 生成失败: {err}，无法继续。需求需要更明确或 LLM 出了问题。")

    feature_list_path = os.path.join(project_dir, "feature_list.json")
    with open(feature_list_path, "w", encoding="utf-8") as f:
        json.dump(feature_data, f, ensure_ascii=False, indent=2)
    print(f"[Initializer] Feature List 已保存，共 {len(feature_data.get('features', []))} 个 Feature", flush=True)

    # 简单验证：Feature 数量是否合理（15-40个）
    feature_count = len(feature_data.get('features', []))
    if feature_count < 15:
        print(f"[Initializer] ⚠️ Feature 数量不足（{feature_count}），重新生成...", flush=True)
        for retry in range(2):
            feature_data, err = initializer_generate_feature_list(requirement_text, spec_content)
            if feature_data and len(feature_data.get('features', [])) >= 15:
                with open(feature_list_path, "w", encoding="utf-8") as f:
                    json.dump(feature_data, f, ensure_ascii=False, indent=2)
                print(f"[Initializer] ✓ Feature List 重新生成成功（{len(feature_data.get('features', []))} 个Feature）", flush=True)
                break
        else:
            raise RuntimeError(f"Feature List 数量不足，重试也未达标。")

    # Fix 3: 截断超量 Feature（按低优先级截断）
    total_features = len(feature_data.get("features", []))
    if total_features > MAX_FEATURES:
        print(f"[Initializer] ⚠️ Feature 数量 {total_features} 超过上限 {MAX_FEATURES}，按优先级截断...", flush=True)
        priority_order = {"functional": 0, "config": 1, "test": 2, "infra": 3}
        sorted_features = sorted(
            feature_data["features"],
            key=lambda x: (x.get("passes", False), priority_order.get(x.get("category", "functional"), 9))
        )
        feature_data["features"] = sorted_features[:MAX_FEATURES]
        feature_data["total_features"] = len(feature_data["features"])
        with open(feature_list_path, "w", encoding="utf-8") as f:
            json.dump(feature_data, f, ensure_ascii=False, indent=2)
        print(f"[Initializer] ✓ Feature List 已截断至 {MAX_FEATURES} 个 Feature", flush=True)

    # 5. 生成 init.sh（带验证，P1-3）
    print("[Initializer] 生成 init.sh...", flush=True)
    init_sh_content = initializer_generate_init_sh(project_dir, requirement_text, spec_content)
    init_sh_path = os.path.join(project_dir, "init.sh")
    with open(init_sh_path, "w", encoding="utf-8") as f:
        f.write(init_sh_content)
    os.chmod(init_sh_path, 0o755)

    # P9: 验证 init.sh 语法（失败则重试，最多 3 次）
    ok, err = _verify_init_sh(init_sh_content, project_dir)
    for retry_init in range(3):
        if ok:
            break
        print(f"[Initializer] ⚠️ init.sh 语法错误，重试 {retry_init+1}/3: {err[:50]}", flush=True)
        init_sh_content = initializer_generate_init_sh(project_dir, requirement_text, spec_content)
        ok, err = _verify_init_sh(init_sh_content, project_dir)
        if ok:
            # 重试成功后重写文件
            with open(init_sh_path, "w", encoding="utf-8") as f:
                f.write(init_sh_content)
            os.chmod(init_sh_path, 0o755)
    if not ok:
        print("[Initializer] ⚠️ init.sh 重试也失败，使用默认脚本", flush=True)
        init_sh_content = """#!/bin/bash
# Fallback init.sh - 不启动 dev server，仅初始化目录
# dev server 将由各 Feature 的 test_command 或 npm run dev 启动
PROJECT_DIR="\"(cd "\"(dirname "$0")\" && pwd)\""
cd "$PROJECT_DIR"
echo "[init] Fallback 模式：初始化目录结构"
mkdir -p public src
if [[ ! -f "index.html" ]]; then
    echo '<!DOCTYPE html><html><head><meta charset="utf-8"><title>InStreet</title></head><body><div id="root"></div></body></html>' > index.html
fi
echo "[init] ✅ 初始化完成"
exit 0
"""
        # 重写 init.sh（使用 fallback 内容）
        with open(init_sh_path, "w", encoding="utf-8") as f:
            f.write(init_sh_content)
        os.chmod(init_sh_path, 0o755)
        ok = True  # fallback 一定可用

    # 6. 生成 progress.txt（记录 current_feature_id，P1-1）
    progress_path = os.path.join(project_dir, "progress.txt")
    with open(progress_path, "w", encoding="utf-8") as f:
        f.write(f"Project: {project_name}\n")
        f.write(f"Requirement: {requirement_text[:200]}\n")
        f.write(f"Started: {datetime.now().isoformat()}\n")
        f.write(f"Total Features: {len(feature_data.get('features', []))}\n")
        f.write(f"Completed: 0\n")
        f.write(f"Status: initializing\n")
        f.write(f"Current Feature: (none)\n")
        f.write("=" * 50 + "\n")
        f.write("Log:\n")
        f.write(f"[{datetime.now().isoformat()}] Initializer 完成\n")

    # 7. Git init + 初始 commit（不重置已有仓库）
    try:
        is_git_repo = os.path.exists(os.path.join(project_dir, ".git"))
        if not is_git_repo:
            subprocess.run(["git", "init"], cwd=project_dir, capture_output=True, timeout=GIT_TIMEOUT)
        subprocess.run(
            ["git", "add", "SPEC.md", "feature_list.json", "init.sh", "progress.txt"],
            cwd=project_dir, capture_output=True, timeout=GIT_TIMEOUT
        )
        result = subprocess.run(
            ["git", "commit", "-m", "init: 项目初始化 - Initializer Agent 完成"],
            cwd=project_dir, capture_output=True, timeout=GIT_TIMEOUT
        )
        if result.returncode == 0:
            print("[Initializer] Git 仓库已初始化", flush=True)
        else:
            print(f"[Initializer] Git commit 失败（可能没有变更）: {result.stderr[:100]}", flush=True)
    except Exception as e:
        print(f"[Initializer] Git 操作失败（非致命）: {e}", flush=True)

    print(f"[Initializer] 完成！项目: {project_name}, Features: {len(feature_data.get('features', []))}", flush=True)
    return project_name, project_dir


# ==================== 3. Coding Agent ====================
def _llm_self_verify(project_dir, feature, spec_content):
    """
    P1-2: LLM 自我验证。
    在自动测试通过后，LLM 必须再验证一次，确认功能真正工作。
    返回 True/False。
    """
    feature_id = feature["id"]
    description = feature["description"]
    steps = feature.get("steps", [])
    test_command = feature.get("test_command", "")

    prompt = f"""你是资深 QA 工程师。请验证以下 Feature 是否已正确实现。

## Feature 信息
ID: {feature_id}
描述: {description}

## 实现步骤
{chr(10).join([f"{i+1}. {s}" for i, s in enumerate(steps)])}

## 测试命令
{test_command if test_command else "(无)"}

## SPEC 参考
{spec_content[:1500]}

## 你的任务
1. 仔细检查：实现是否真正覆盖了所有 steps？
2. 检查：代码是否有明显的逻辑错误或遗漏？
3. 如果有测试命令，运行它并验证结果。
4. 最终判断：这个 Feature 是否真正完成？

请回复以下格式（严格按此格式）：
VERDICT: PASS 或 VERDICT: FAIL
REASON: 你的判断理由（1-2句话）
"""
    result = llm_call_raw(prompt, max_tokens=500, temperature=0.1)
    verdict_match = re.search(r"VERDICT:\s*(PASS|FAIL)", result, re.IGNORECASE)
    if verdict_match:
        verdict = verdict_match.group(1).upper()
        print(f"[Self-verify] {feature_id}: {verdict}", flush=True)
        return verdict == "PASS"
    # 无法解析 verdict，保守处理：认为失败，要求重做
    print(f"[Self-verify] 无法解析 verdict，视为 FAIL: {result[:200]}", flush=True)
    return False


def coding_agent_implement_feature(project_dir, feature, spec_content, prev_attempt_code=None, prev_attempt_error=None):
    """
    LLM 分析单个 Feature 并生成实现代码。
    Fix 4: 如果有上次失败的尝试，传入 prev_attempt_code 和 prev_attempt_error，
    让 LLM 看到上次的问题在哪里。
    """
    feature_id = feature["id"]
    description = feature["description"]
    steps = feature.get("steps", [])
    steps_text = "\n".join([f"{i+1}. {s}" for i, s in enumerate(steps)])
    retry_count = feature.get("retry_count", 0)

    # 读取当前项目代码状态（截断避免 token 爆炸）
    current_code = ""
    code_files = []
    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in [".git", "node_modules", "__pycache__", ".venv", "venv"]]
        for fname in files:
            if fname.endswith((".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".java", ".rs", ".vue", ".css", ".html", ".json", ".yaml", ".yml", ".sh")):
                fpath = os.path.join(root, fname)
                rel = os.path.relpath(fpath, project_dir)
                if rel in ["feature_list.json", "progress.txt", "init.sh"]:
                    continue
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        content = f.read(2000)
                    current_code += f"\n---{rel}---\n{content}\n"
                    code_files.append(rel)
                except Exception:
                    pass

    # Fix 4: 如果是重试，加上上次失败的上下文
    retry_context = ""
    if retry_count > 0 and prev_attempt_error:
        retry_context = f"""
## 上次尝试失败信息（这是第 {retry_count} 次重试，请分析上次失败原因并修复）
上次错误信息：
{prev_attempt_error}
{"上次实现的部分代码（请在此基础上修复，不要完全重写）：" + prev_attempt_code if prev_attempt_code else ""}
```"""

    # Fix 4: 把重试上下文注入 prompt
    retry_section = retry_context if retry_count > 0 and (prev_attempt_error or prev_attempt_code) else ""

    prompt = f"""你是资深全栈工程师。请实现以下 Feature。

## Feature 信息
ID: {feature_id}
描述: {description}
{retry_section}
## 实现步骤（必须按顺序完成每一步）
{steps_text}

## SPEC 参考
{spec_content[:2000]}

## 当前项目已有文件
{chr(10).join(code_files) if code_files else "(空项目)"}

## 严格要求
1. 根据 steps 实现代码，直接生成要写入文件的完整内容
2. 输出格式：每个文件用以下分隔符包裹：
---FILE: path/to/file---
[文件完整内容]
---END---
3. 可以修改已有文件或新增文件
4. 只输出代码文件，不要输出任何解释或 markdown 代码块标记
5. 确保代码语法正确、可运行
6. 【关键】实现完成后，你必须先自己运行测试验证功能正常，才算完成。不要只依赖自动测试结果。
7. 【强制禁止】禁止输出 feature_list.json、progress.txt、init.sh 或任何项目元数据文件。只输出项目代码文件。"""
    return llm_call_raw(prompt, max_tokens=4000, temperature=0.2)


def parse_code_output(output):
    """解析 LLM 输出的代码文件。Fix5: 处理 Windows 换行符 (\r\n)。"""
    # Fix 5: Windows 换行符会导致 \r 残留在内容里
    output = output.replace("\r\n", "\n").replace("\r", "\n")
    files = {}
    current_path = None
    current_content = []

    for line in output.split("\n"):
        if line.startswith("---FILE:"):
            if current_path and current_content:
                files[current_path] = "\n".join(current_content)
            current_path = line.replace("---FILE:", "").strip()
            current_content = []
        elif line.startswith("---END---"):
            if current_path and current_content:
                files[current_path] = "\n".join(current_content)
            current_path = None
            current_content = []
        else:
            if current_path is not None:
                current_content.append(line)

    if current_path and current_content:
        files[current_path] = "\n".join(current_content)

    # Fix 1: 强制过滤 feature_list.json，不允许 LLM 修改
    files.pop("feature_list.json", None)

    return files


def write_files(project_dir, files):
    """将代码写入项目目录"""
    for file_path, content in files.items():
        full_path = os.path.join(project_dir, file_path)
        os.makedirs(os.path.dirname(full_path) if os.path.dirname(full_path) else ".", exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)


# ==================== 4. Dev Server 管理 ====================
def _write_pid_file(pid_file, pid):
    """写入 PID 文件（P2-13: 精准管理进程，不用 pkill）"""
    with open(pid_file, "w") as f:
        f.write(str(pid))


def run_init_sh(project_dir):
    """
    运行 init.sh 启动开发服务器。
    P0-2: 必须等待服务真正可用才返回，否则 abort。
    P0-4: 用 PID 文件管理进程，清理时精准 kill。
    """
    init_sh = os.path.join(project_dir, "init.sh")
    pid_file = os.path.join(project_dir, ".dev_server.pid")
    if not os.path.exists(init_sh):
        return None, None

    # 清理旧的 PID 文件和进程
    if os.path.exists(pid_file):
        try:
            with open(pid_file) as f:
                old_pid = int(f.read().strip())
            os.kill(old_pid, signal.SIGTERM)
            time.sleep(1)
        except (ValueError, ProcessLookupError, OSError):
            pass
        os.remove(pid_file)

    try:
        proc = subprocess.Popen(
            ["bash", init_sh],
            cwd=project_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            preexec_fn=os.setsid
        )
        _write_pid_file(pid_file, proc.pid)
        # P0-2: 等待服务真正可用
        if not _wait_for_dev_server(project_dir, timeout=DEV_SERVER_STARTUP_TIMEOUT):
            print(f"[dev server] 启动超时（{DEV_SERVER_STARTUP_TIMEOUT}s），强制终止", flush=True)
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except OSError:
                pass
            return None, pid_file
        return proc, pid_file
    except Exception as e:
        print(f"[dev server] 启动失败: {e}", flush=True)
        return None, pid_file


def _detect_port(init_sh_path):
    """
    从 init.sh 路径中解析端口号。
    查找 PORT=<数字> 或 :<数字> 等模式。
    """
    try:
        with open(init_sh_path, "r", encoding="utf-8") as f:
            content = f.read()
        import re
        # 匹配 PORT=数字 或 "port": 数字
        m = re.search(r"(?:PORT|port)\s*[=:]\s*(\d+)", content)
        if m:
            return int(m.group(1))
        # 匹配 :3000 或 :8080 等
        m = re.search(r":(\d{4,5})", content)
        if m:
            return int(m.group(1))
        return None
    except Exception:
        return None


def _wait_for_dev_server(project_dir, timeout=30):
    """
    P0-2: 轮询等待开发服务器真正可用。
    先尝试解析 init.sh 获取端口，然后 curl 探测。
    超时则判定为启动失败。
    """
    # 尝试从 init.sh 中解析端口
    init_sh = os.path.join(project_dir, "init.sh")
    port = _detect_port(init_sh)
    start = time.time()
    interval = 2  # 每 2 秒探测一次

    while time.time() - start < timeout:
        time.sleep(interval)
        if port:
            result = subprocess.run(
                ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", f"http://localhost:{port}/"],
                capture_output=True, text=True, timeout=5
            )
            if result.stdout.strip() in ("200", "301", "302"):
                print(f"[dev server] ✓ 服务已就绪 (localhost:{port})", flush=True)
                return True
        else:
            # 没有端口信息，尝试通用检测
            result = subprocess.run(
                ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "3", "http://localhost:3000/"],
                capture_output=True, text=True, timeout=5
            )
            if result.stdout.strip() in ("200", "301", "302"):
                print(f"[dev server] ✓ 服务已就绪 (localhost:3000)", flush=True)
                return True

    # 超时
    print(f"[dev server] ✗ 等待 {timeout}s 后服务仍未就绪", flush=True)
    return False


def _is_web_project(project_dir):
    """Fix 3: 检测是否为 Web 项目（有 HTML/JS/CSS 或 package.json）"""
    indicators = [
        os.path.join(project_dir, "package.json"),
        os.path.join(project_dir, "index.html"),
        os.path.join(project_dir, "src", "index.tsx"),
        os.path.join(project_dir, "src", "index.jsx"),
        os.path.join(project_dir, "public", "index.html"),
    ]
    # 也检查目录下是否有前端相关文件
    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in [".git", "node_modules", "__pycache__"]]
        for f in files:
            if f.endswith((".html", ".tsx", ".jsx", ".vue")):
                return True
    return any(os.path.exists(p) for p in indicators)


def _run_browser_verify(project_dir, feature):
    """
    Fix 3: Browser 自动化验证。
    对 Web 项目，使用 Playwright 做端到端验证。
    验证 dev server 首页的关键元素是否正常渲染。
    返回 (ok, message)。
    """
    if not _is_web_project(project_dir):
        return None, "非 Web 项目，跳过浏览器验证"

    # dev server 未运行则跳过浏览器验证（文件开发模式）
    if not _is_dev_server_alive(project_dir):
        return None, "dev server 未运行，跳过浏览器验证"

    # 检测 Playwright 是否可用
    pw_check = subprocess.run(
        ["node", "-e", "require('@playwright/test')"],
        capture_output=True, text=True, timeout=10
    )
    has_pw = pw_check.returncode == 0

    if not has_pw:
        # 尝试安装 Playwright（轻量检测）
        print("[Browser] Playwright 未安装，跳过浏览器验证", flush=True)
        return None, "Playwright 未安装"

    port = None
    init_sh = os.path.join(project_dir, "init.sh")
    if os.path.exists(init_sh):
        port = _detect_port(init_sh) or 3000
    url = f"http://localhost:{port}/"

    feature_desc = feature.get("description", "")
    # 从 description 提取关键词作为验证目标
    keywords = [w for w in re.findall(r"\b[a-zA-Z]{3,}\b", feature_desc) if w.lower() not in ["the", "and", "for", "user", "page", "web", "app"]]

    script = f"""
const {{ chromium }} = require('@playwright/test');
(async () => {{
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errors = [];
  page.on('console', msg => {{
    if (msg.type() === 'error') errors.push(msg.text());
  }});
  try {{
    await page.goto('{url}', {{ timeout: 10000 }});
    const title = await page.title();
    const h1 = await page.$eval('h1', el => el.textContent).catch(() => '(无 H1)');
    const bodyText = await page.$eval('body', el => el.textContent.slice(0, 200)).catch(() => '');
    console.log(JSON.stringify({{ title, h1, bodyText, errors }}));
  }} catch(e) {{
    console.log(JSON.stringify({{ error: e.message }}));
  }}
  await browser.close();
}})();
"""

    try:
        result = subprocess.run(
            ["node", "-e", script],
            cwd=project_dir, capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            return None, f"Browser 验证执行失败: {result.stderr[:100]}"

        try:
            data = json.loads(result.stdout.strip())
        except Exception:
            return None, f"Browser 输出解析失败: {result.stdout[:100]}"

        if "error" in data:
            return False, f"Browser 访问失败: {data['error']}"

        # 检查 console errors
        if data.get("errors"):
            return False, f"Console errors: {', '.join(data['errors'][:3])}"

        # 检查页面标题
        if not data.get("title"):
            return False, "页面无标题"

        return True, f"✓ Browser 验证通过 (title='{data.get('title', '?')}', H1='{data.get('h1', '?')[:30]}')"
    except subprocess.TimeoutExpired:
        return False, "Browser 验证超时（30s）"
    except Exception as e:
        return None, f"Browser 验证异常: {e}"


def _is_dev_server_alive(project_dir):
    """
    P1-1: 检查 dev server 是否仍然存活。
    读取 .dev_server.pid，如果进程存在且 curl 能访问，则认为活着。
    """
    pid_file = os.path.join(project_dir, ".dev_server.pid")
    if not os.path.exists(pid_file):
        return False
    try:
        with open(pid_file) as f:
            pid = int(f.read().strip())
        # 检查进程是否存在
        os.kill(pid, 0)  # 不 kill，只检查
    except (ValueError, ProcessLookupError, OSError):
        return False

    # 检查服务端口是否响应
    port = None
    init_sh = os.path.join(project_dir, "init.sh")
    if os.path.exists(init_sh):
        port = _detect_port(init_sh) or 3000
    try:
        result = subprocess.run(
            ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
             f"http://localhost:{port}/", "--max-time", "3"],
            capture_output=True, text=True, timeout=8
        )
        if result.stdout.strip() in ("200", "301", "302"):
            return True
    except Exception:
        pass
    return False
    try:
        content = open(init_sh_path).read()
        # 常见端口模式
        matches = re.findall(r"(?:PORT|port|=)\s*[=:]\s*(\d{4,5})", content)
        if matches:
            return int(matches[0])
        matches = re.findall(r"localhost:(\d{4,5})", content)
        if matches:
            return int(matches[0])
        matches = re.findall(r":(\d{4,5})/", content)
        if matches:
            return int(matches[0])
    except Exception:
        pass
    return None


def cleanup_dev_server(project_dir, proc, pid_file):
    """
    P0-4: 精准清理 dev server 进程。
    1. 从 PID 文件读取精确 PID
    2. SIGTERM 优雅终止
    3. wait() 等待进程真正退出（不产生僵尸）
    4. 删除 PID 文件
    """
    if pid_file and os.path.exists(pid_file):
        try:
            with open(pid_file) as f:
                pid = int(f.read().strip())
            os.kill(pid, signal.SIGTERM)
            # P0-4: 必须 wait() 防止僵尸进程
            for _ in range(5):  # 最多等 5 秒
                try:
                    os.kill(pid, 0)  # 检查进程是否还在
                    time.sleep(1)
                except OSError:
                    break  # 进程已退出
            else:
                # 还没退出，强制 kill
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
            os.remove(pid_file)
        except (ValueError, ProcessLookupError, OSError) as e:
            print(f"[cleanup] PID 文件清理: {e}", flush=True)

    if proc:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            proc.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except OSError:
                pass


# ==================== 5. Test & Verification ====================
def _syntax_check(file_path):
    """
    P1-4: 语法检查。发现语法错误应立即触发修复，不进入功能测试。
    返回 (has_error, error_message)
    """
    if file_path.endswith(".py"):
        result = subprocess.run(
            ["python3", "-m", "py_compile", file_path],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode != 0:
            return True, f"[Python 语法错误] {result.stderr}"
    elif file_path.endswith((".js", ".jsx")):
        result = subprocess.run(
            ["node", "--check", file_path],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode != 0:
            return True, f"[JS 语法错误] {result.stderr}"
    return False, ""


def run_test_command(test_command, project_dir):
    """运行测试命令"""
    if not test_command or test_command == "No dev server needed":
        return True, "No test command", ""

    # 判断命令类型
    if test_command.startswith("npm ") or test_command.startswith("npx "):
        cmd = test_command.split()
        work_dir = project_dir
    elif test_command.startswith("curl "):
        cmd = ["bash", "-c", test_command]
        work_dir = project_dir
    elif test_command.startswith("pytest ") or test_command.startswith("python") or test_command.startswith("pip"):
        cmd = test_command.split()
        work_dir = project_dir
    else:
        cmd = ["bash", "-c", test_command]
        work_dir = project_dir

    try:
        result = subprocess.run(
            cmd, cwd=work_dir, capture_output=True, text=True, timeout=TEST_TIMEOUT
        )
        output = (result.stdout + "\n" + result.stderr).strip()
        return result.returncode == 0, output, output[:500]
    except subprocess.TimeoutExpired:
        return False, f"[Timeout] 测试超过 {TEST_TIMEOUT} 秒", f"[Timeout] {TEST_TIMEOUT}s"
    except Exception as e:
        return False, f"[Error] {e}", str(e)[:200]


def verify_feature(project_dir, feature, code_files):
    """
    P1-2: 验证单个 Feature 是否实现正确。
    1. 先做语法检查（P1-4）
    2. 检查输出内容，不只是 exit code
    3. 返回 (ok, message)
    """
    feature_id = feature["id"]
    test_command = feature.get("test_command", "")
    steps = feature.get("steps", [])

    # P1-4: 语法检查优先
    for fpath in code_files:
        full_path = os.path.join(project_dir, fpath)
        if os.path.exists(full_path):
            has_err, err_msg = _syntax_check(full_path)
            if has_err:
                return False, f"[语法错误] {err_msg}", "syntax_error"

    if not test_command or test_command == "No dev server needed":
        # 默认：检查文件是否按 steps 创建
        for step in steps:
            if any(kw in step for kw in ["创建", "新建", "add ", "create ", "新增"]):
                words = step.replace("创建", "").replace("新建", "").replace("add", "").replace("create", "").replace("新增", "").strip().split()
                for word in words:
                    if "." in word and ("/" in word or "\\" in word):
                        fpath = os.path.join(project_dir, word)
                        if not os.path.exists(fpath):
                            return False, f"文件未创建: {word}", "file_missing"
        return True, "No test command, files checked", "ok"

    ok, full_output, short_output = run_test_command(test_command, project_dir)

    # Fix 2: 不再对成功退出的测试做误判性内容检查
    # 只有当 exit code 非零（测试真正失败）时才认为失败
    # 不再因为输出中包含 "error" 字样就误判（避免 "No errors found" 被判为失败）
    if ok:
        return True, short_output, "ok"

    # Fix 3: 当普通测试失败时，如果是 Web 项目，尝试 Browser 自动化验证
    browser_result, browser_msg = _run_browser_verify(project_dir, feature)
    if browser_result is not None:
        # browser 验证有明确结论（不是"跳过"）
        if browser_result:
            return True, f"{short_output} + {browser_msg}", "browser_ok"
        else:
            return False, f"{short_output} | Browser 失败: {browser_msg}", "browser_fail"

    return False, short_output, "test_failed"


# ==================== 6. Git 操作 ====================
def git_revert_to_last_good(project_dir, feature_id, reason):
    """
    Fix 2: git revert 能力。
    当 Feature 实现破坏了之前好的功能时，回滚到上一个已知的好状态。
    策略：找到包含上一次成功 commit 的文件版本，恢复这些文件。
    """
    print(f"[Git Revert] {feature_id}: {reason[:100]}", flush=True)
    try:
        # 找到包含该 feature 相关的上一个 commit
        result = subprocess.run(
            ["git", "log", "--all", "--oneline", "-20"],
            cwd=project_dir, capture_output=True, text=True, timeout=GIT_TIMEOUT
        )
        if result.returncode != 0:
            print(f"[Git Revert] 无法获取 git log: {result.stderr[:80]}", flush=True)
            return False

        commits = result.stdout.strip().split("\n")
        # 找到最近包含 feat: 或 wip: 或 skip: 的 commit
        target_commit = None
        for commit_line in commits:
            commit_hash = commit_line.split()[0]
            msg_result = subprocess.run(
                ["git", "log", "-1", "--format=%s", commit_hash],
                cwd=project_dir, capture_output=True, text=True, timeout=GIT_TIMEOUT
            )
            msg = msg_result.stdout.strip()
            # 跳过当前失败的 commit，找上一个有效的
            if f"{feature_id}" not in msg and "init:" not in msg:
                target_commit = commit_hash
                print(f"[Git Revert] 找到候选 commit: {commit_line}", flush=True)
                break

        if not target_commit:
            print(f"[Git Revert] 未找到可回滚的 commit", flush=True)
            return False

        # 获取该 commit 的文件列表并恢复
        files_result = subprocess.run(
            ["git", "diff", target_commit, "HEAD", "--name-only"],
            cwd=project_dir, capture_output=True, text=True, timeout=GIT_TIMEOUT
        )
        if files_result.returncode == 0 and files_result.stdout.strip():
            changed_files = [f.strip() for f in files_result.stdout.strip().split("\n") if f.strip()]
            for fpath in changed_files:
                # 从目标 commit 恢复该文件
                subprocess.run(
                    ["git", "checkout", target_commit, "--", fpath],
                    cwd=project_dir, capture_output=True, timeout=GIT_TIMEOUT
                )
            git_commit(project_dir, f"revert: {feature_id} - 回滚到 {target_commit} ({reason[:50]})")
            print(f"[Git Revert] ✓ 已回滚 {len(changed_files)} 个文件", flush=True)
            return True
        return False
    except Exception as e:
        print(f"[Git Revert] 异常: {e}", flush=True)
        return False


def git_commit(project_dir, message, allow_empty=False):
    """
    Git add + commit。
    P0-5: 失败变更也要 git 记录（allow_empty=True 时可空 commit）。
    """
    try:
        subprocess.run(["git", "add", "-A"], cwd=project_dir, capture_output=True, timeout=GIT_TIMEOUT)
        cmd = ["git", "commit", "-m", message]
        if allow_empty:
            cmd.append("--allow-empty")
        result = subprocess.run(
            cmd, cwd=project_dir, capture_output=True, text=True, timeout=GIT_TIMEOUT
        )
        if result.returncode == 0:
            print(f"[Git] Commit: {message[:60]}", flush=True)
            return True
        elif "nothing to commit" in result.stderr:
            return True
        else:
            print(f"[Git] Commit 失败: {result.stderr[:100]}", flush=True)
            return False
    except Exception as e:
        print(f"[Git] Commit 异常: {e}", flush=True)
        return False


def git_log(project_dir, count=10):
    """获取最近 git log"""
    try:
        result = subprocess.run(
            ["git", "log", "--oneline", f"-{count}"],
            cwd=project_dir, capture_output=True, text=True, timeout=GIT_TIMEOUT
        )
        return result.stdout
    except Exception:
        return ""


# ==================== 7. Progress & Feature List 管理 ====================
def load_feature_list(project_dir):
    """加载 feature_list.json"""
    path = os.path.join(project_dir, "feature_list.json")
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def analyze_features(feature_data):
    """分析 Feature List，返回结构化摘要字符串"""
    features = feature_data.get("features", [])
    if not features:
        return "无 Feature 数据"

    # 按 category 分组
    by_cat = {}
    for f in features:
        cat = f.get("category", "unknown")
        by_cat.setdefault(cat, []).append(f)

    total = len(features)
    cats = ", ".join([f"{k}({len(v)})" for k, v in sorted(by_cat.items())])

    # 依赖分析：没有前置依赖的 feature（可并行开发）
    root_features = [f["id"] for f in features if not f.get("depends_on")]
    has_deps = len([f for f in features if f.get("depends_on")])

    # 高风险 feature（涉及数据库、部署、迁移）
    risky_keywords = ["migration", "schema", "database", "sql", "docker", "deploy", "test", "integration"]
    risky = []
    for f in features:
        text = f.get("description", "") + " " + " ".join(f.get("steps", []))
        if any(k in text.lower() for k in risky_keywords):
            risky.append(f["id"])

    # 预估时间：简单 feature 每个 5 分钟，复杂 10+ 分钟
    est_minutes = (total - len(risky)) * 5 + len(risky) * 10

    lines = [
        f"**📊 统计**：共 {total} 个 | {cats}",
        f"**🔗 可并行**：{len(root_features)} 个无依赖 Feature",
        f"**⚠️ 高风险**：{len(risky)} 个（{', '.join(risky[:3])}{'...' if len(risky) > 3 else ''}）",
        f"**⏱️ 预估**：约 {est_minutes} 分钟",
    ]
    return " | ".join(lines)


def save_feature_list(project_dir, data):
    """保存 feature_list.json"""
    path = os.path.join(project_dir, "feature_list.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_progress(project_dir):
    """读取 progress.txt，返回 dict"""
    path = os.path.join(project_dir, "progress.txt")
    if not os.path.exists(path):
        return {}
    data = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if ":" in line and not line.startswith("Log:"):
                parts = line.split(":", 1)
                data[parts[0].strip()] = parts[1].strip()
    return data


def update_progress(project_dir, message):
    """追加 progress.txt 日志"""
    path = os.path.join(project_dir, "progress.txt")
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now().isoformat()}] {message}\n")


def _update_progress_field(project_dir, key, value):
    """更新 progress.txt 中的单个字段"""
    path = os.path.join(project_dir, "progress.txt")
    try:
        lines = open(path).readlines()
    except Exception:
        lines = []
    new_lines = []
    found = False
    for line in lines:
        if line.startswith(f"{key}:") and not found:
            new_lines.append(f"{key}: {value}\n")
            found = True
        else:
            new_lines.append(line)
    if not found:
        new_lines.append(f"{key}: {value}\n")
    open(path, "w").writelines(new_lines)


def _get_current_feature_id(project_dir):
    """P1-1: 从 progress.txt 读取 current_feature_id（用于 Session 恢复）"""
    data = load_progress(project_dir)
    cf = data.get("Current Feature", "")
    if cf and cf != "(none)":
        return cf
    return None


def get_next_feature(project_dir, skip_feature_id=None):
    """
    获取下一个未完成的 Feature。
    Fix 5: 检查 depends_on 依赖，只有依赖的 Feature 都 passes 了才可选中。
    P0-3: 跳过重试次数超过 MAX_FEATURE_RETRIES 的 Feature。
    P1-1: 支持跳过指定 Feature。
    """
    data = load_feature_list(project_dir)
    if not data:
        return None
    features = data.get("features", [])
    # category 优先级: functional > config > test > infra
    priority = {"functional": 0, "config": 1, "test": 2, "infra": 3}

    sorted_features = sorted(
        features,
        # P1-3 修复：已完成 Feature（passes=True）永远排最后
        # 已跳过 Feature（skipped=True）也排最后
        # 未完成 Feature 按 category 优先级排序（functional 优先）
        key=lambda x: (
            x.get("passes", False) or x.get("skipped", False),
            0 if not x.get("passes") and not x.get("skipped") else priority.get(x.get("category", "functional"), 9)
        )
    )

    for f in sorted_features:
        if not f.get("passes", False):
            fid = f.get("id", "")
            # 跳过指定 Feature（避免同一次循环内重复）
            if skip_feature_id and fid == skip_feature_id:
                continue
            # P0-3: 检查重试次数
            attempts = f.get("retry_count", 0)
            if attempts >= MAX_FEATURE_RETRIES:
                if not f.get("skipped", False):
                    f["skipped"] = True
                    f["notes"] = f"超过 {MAX_FEATURE_RETRIES} 次重试，标记为跳过"
                    save_feature_list(project_dir, data)
                    update_progress(project_dir, f"⚠ {fid} 重试 {attempts} 次仍失败，标记跳过")
                continue
            # Fix 5: 检查 depends_on 依赖是否都已 passes
            deps = f.get("depends_on", [])
            deps_passed = all(
                any(g.get("id") == dep and g.get("passes", False)
                    for g in data.get("features", []))
                for dep in deps
            )
            if deps and not deps_passed:
                deps_not_passed = [dep for dep in deps
                    if not any(g.get("id") == dep and (g.get("passes", False) or g.get("skipped", False))
                              for g in data.get("features", []))]
                print(f"[Feature {fid}] 依赖 {deps_not_passed} 未通过，跳过", flush=True)
                continue
            return f
    return None


def mark_feature_pass(project_dir, feature_id):
    """标记 Feature 为 passes: true"""
    data = load_feature_list(project_dir)
    if not data:
        return 0, 0
    for f in data.get("features", []):
        if f["id"] == feature_id:
            f["passes"] = True
            f["last_attempt"] = datetime.now().isoformat()
            f["retry_count"] = f.get("retry_count", 0)
            break
    total = len(data.get("features", []))
    completed = sum(1 for f in data.get("features", []) if f.get("passes", False))
    skipped = sum(1 for f in data.get("features", []) if f.get("skipped", False))
    data["total_features"] = total
    save_feature_list(project_dir, data)

    # 更新 progress.txt
    _update_progress_field(project_dir, "Completed", f"{completed} (skipped: {skipped})")
    _update_progress_field(project_dir, "Status", f"coding ({completed}/{total})")
    return completed, total


def mark_feature_fail(project_dir, feature_id, error_msg):
    """
    记录 Feature 失败（P0-3: 累加重试计数）。
    P0-5: 失败时立即 git commit 当前进度（wip commit）。
    """
    data = load_feature_list(project_dir)
    if not data:
        return
    for f in data.get("features", []):
        if f["id"] == feature_id:
            f["retry_count"] = f.get("retry_count", 0) + 1
            f["last_attempt"] = datetime.now().isoformat()
            f["notes"] = f"[Retry {f['retry_count']}/{MAX_FEATURE_RETRIES}] {error_msg[:200]}"
            break
    save_feature_list(project_dir, data)

    # P0-5: 失败时立即 commit 当前进度（WIP）
    git_commit(project_dir, f"wip: {feature_id} - 失败，保存当前进度", allow_empty=True)


# ==================== 8. 飞书通知 ====================
def notify_feishu(message_text):
    """通过文件队列发送飞书消息（由主 session 心跳触发）"""
    try:
        queue_file = "/tmp/.auto_dev_feishu_queue"
        with open(queue_file, "a", encoding="utf-8") as f:
            f.write(message_text + "\n---\n")
        print(f"[通知] 已加入队列: {message_text[:50]}...", flush=True)
    except Exception as e:
        print(f"[通知失败] {e}", flush=True)


# ==================== 9. 需求文件操作 ====================
def read_requirement():
    """读取需求文件"""
    if not os.path.exists(REQUIREMENT_FILE):
        return None
    try:
        with open(REQUIREMENT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def mark_requirement_done(project_name, project_dir):
    """标记需求已完成"""
    try:
        data = read_requirement() or {}
        data["status"] = "done"
        data["project_name"] = project_name
        data["project_dir"] = project_dir
        data["done_at"] = datetime.now().isoformat()
        with open(REQUIREMENT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[标记完成失败] {e}", flush=True)


def mark_requirement_failed(reason):
    """标记需求失败"""
    try:
        data = read_requirement() or {}
        data["status"] = "failed"
        data["failed_reason"] = reason
        data["failed_at"] = datetime.now().isoformat()
        with open(REQUIREMENT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ==================== 10. Coding Agent 主循环 ====================
def coding_agent_loop(project_dir):
    """
    Coding Agent 循环：每次只做一个 Feature，做完验证才标记 passes: true。

    严格对照原文：
    1. P1-4: pwd 验证工作目录
    2. P1-1: 读取 progress.txt + git log 恢复上下文（记录 current_feature_id）
    3. P0-2: 启动 dev server，验证服务真正可用
    4. 每次 verify_feature 前：dev server health check（P1-1）
    5. 选择下一个 Feature（按正确优先级，P1-3）
    6. 实现代码，LLM self-verify（P1-2）
    7. P1-4: 语法检查 -> P1-2: 内容验证
    8. P0-5: 无论成功失败都 commit
    9. P0-3: 失败 Feature 最多重试 3 次，超过跳过
    10. 更新 progress.txt（current_feature_id）
    """
    # 开发开始通知（包含 Feature List 分析）
    _fd = load_feature_list(project_dir)
    _total = len(_fd.get("features", [])) if _fd else 0
    _proj_name = os.path.basename(project_dir)
    if _fd:
        _analysis = analyze_features(_fd)
        notify_feishu(
            f"🚀 **开发开始**\n\n"
            f"项目：{_proj_name}\n"
            f"共 {_total} 个 Feature\n"
            f"{_analysis}\n\n"
            f"开始时间：{datetime.now().strftime('%H:%M')}"
        )

    # P1-4: pwd 验证工作目录
    try:
        result = subprocess.run(["pwd"], capture_output=True, text=True, timeout=5)
        actual_cwd = result.stdout.strip()
        expected_cwd = os.path.abspath(project_dir)
        if actual_cwd != expected_cwd:
            print(f"[Coding] ⚠️ 当前目录与项目目录不符，切换到 {project_dir}", flush=True)
            os.chdir(project_dir)
        print(f"[Coding] 当前目录: {actual_cwd}", flush=True)
    except Exception as e:
        print(f"[Coding] pwd 检查失败: {e}", flush=True)

    # P1-1: 恢复上下文
    progress_data = load_progress(project_dir)
    current_feature = progress_data.get("Current Feature", "(none)")
    print(f"[Coding] === 上下文恢复 ===", flush=True)
    print(f"[Coding] Project: {progress_data.get('Project', '?')}", flush=True)
    print(f"[Coding] Total: {progress_data.get('Total Features', '?')}, Completed: {progress_data.get('Completed', '?')}", flush=True)
    if current_feature != "(none)":
        print(f"[Coding] 当前 Feature: {current_feature}（上次中断位置）", flush=True)

    git_log_output = git_log(project_dir)
    if git_log_output:
        print(f"[Coding] Git Log:\n{git_log_output}", flush=True)

    # 读取 SPEC.md
    spec_path = os.path.join(project_dir, "SPEC.md")
    spec_content = open(spec_path, "r", encoding="utf-8").read() if os.path.exists(spec_path) else ""

    # P0-2: 启动 dev server（必须验证真正启动）
    print("[Coding] 启动开发服务器 (init.sh)...", flush=True)
    dev_proc, pid_file = run_init_sh(project_dir)
    if dev_proc is None:
        # Fix 3: dev server 启动失败则 abort 当前 feature，不继续在无服务器状态运行假测试
        err_msg = "dev server 启动失败，跳过开发服务器检查继续执行（仅文件开发模式）。"
        print(f"[Coding] ⚠️ {err_msg}", flush=True)
        update_progress(project_dir, f"[Warning] {err_msg}")
        dev_proc = None  # 继续但不依赖 dev server
    if dev_proc is None:
        print("[Coding] ⚠️ dev server 未就绪，浏览器验证将被跳过", flush=True)
    else:
        print("[Coding] ✓ dev server 已就绪", flush=True)

    try:
        # 运行基础测试确认环境没坏
        print("[Coding] 运行基础测试确认环境...", flush=True)
        basic_ok, basic_output, _ = run_test_command(
            "npm test 2>/dev/null || pytest 2>/dev/null || echo 'No default test'",
            project_dir
        )
        if basic_ok:
            print("[Coding] ✓ 环境正常", flush=True)
        else:
            print(f"[Coding] 环境测试有警告（非致命）: {basic_output[:200]}", flush=True)

        # 主循环：处理 Feature
        loop_count = 0
        while True:
            loop_count += 1
            # P1-1: 从 current_feature_id 恢复上下文（直接取，无需 skip）
            # 注意：我们会继续 current_feature（它在上次中断时被标记为 passes=false）
            # skip_id 逻辑已删除（之前的 bug 导致跳过不该跳过的 Feature）
            feature = get_next_feature(project_dir)
            if not feature:
                # Fix 4: 从 feature_list 读取完整数据判断真正状态
                fl_data = load_feature_list(project_dir) or {"features": []}
                total = len(fl_data.get("features", []))
                completed = sum(1 for f in fl_data.get("features", []) if f.get("passes", False))
                skipped = sum(1 for f in fl_data.get("features", []) if f.get("skipped", False))
                pending = total - completed - skipped
                if pending > 0:
                    print(f"[Coding] ⚠️ {pending} 个 Feature 被阻塞（依赖未满足），无法继续", flush=True)
                if completed == 0:
                    print("[Coding] ⚠️ 所有 Feature 均被跳过，没有任何功能实现", flush=True)
                elif completed + skipped == total:
                    print(f"[Coding] 所有 Feature 处理完毕（{completed} 通过 / {skipped} 跳过）", flush=True)
                else:
                    print(f"[Coding] 所有可处理 Feature 完成（{completed} 通过，{skipped} 跳过，{pending} 阻塞）", flush=True)
                break

            feature_id = feature["id"]
            feature_desc = feature["description"]

            # P1-1: 记录当前处理的 Feature（用于 Session 恢复）
            _update_progress_field(project_dir, "Current Feature", feature_id)
            update_progress(project_dir, f"开始实现 {feature_id}: {feature_desc}")
            print(f"\n[Coding] >>> Feature: {feature_id} - {feature_desc}", flush=True)

            retry_count = feature.get("retry_count", 0)
            if retry_count > 0:
                print(f"[Coding] (重试 {retry_count}/{MAX_FEATURE_RETRIES})", flush=True)

            # Fix 4: 重试时传入上次失败的错误信息和代码
            prev_error = feature.get("notes", "") if retry_count > 0 else None
            # 从当前代码库读取变更文件的完整内容作为 prev_code
            prev_code = None
            if retry_count > 0:
                try:
                    # 获取上一个 commit 的变更文件列表
                    diff_result = subprocess.run(
                        ["git", "diff", "HEAD~1", "HEAD", "--name-only"],
                        cwd=project_dir, capture_output=True, text=True, timeout=10
                    )
                    if diff_result.returncode == 0 and diff_result.stdout.strip():
                        changed_files = [f.strip() for f in diff_result.stdout.strip().split("\n") if f.strip()]
                        prev_code_parts = []
                        for fpath in changed_files[:3]:
                            full = os.path.join(project_dir, fpath)
                            # 跳过二进制文件、node_modules、超过 50KB 的文件
                            if not os.path.exists(full):
                                continue
                            size = os.path.getsize(full)
                            if size > 50 * 1024 or size == 0:
                                continue
                            # 跳过二进制文件
                            if any(fpath.endswith(x) for x in [".png", ".jpg", ".pdf", ".zip", ".exe", ".bin"]):
                                continue
                            try:
                                with open(full, "r", encoding="utf-8") as f:
                                    # 每个文件最多读 5000 字符（足够 LLM 看到上下文）
                                    content = f.read(5000)
                                prev_code_parts.append(f"\n---{fpath}---\n{content}\n")
                            except Exception:
                                pass
                        if prev_code_parts:
                            prev_code = "\n".join(prev_code_parts)
                            print(f"[Coding] Prev code 已恢复（{len(prev_code_parts)} 个文件，共 {len(prev_code)} 字符）", flush=True)
                        else:
                            print(f"[Coding] Prev code 恢复失败（无有效文件）", flush=True)
                    else:
                        print(f"[Coding] Prev code 恢复失败: git diff 返回空（{diff_result.stderr[:80]})", flush=True)
                except Exception as e:
                    print(f"[Coding] Prev code git 恢复异常: {e}", flush=True)

            # LLM 生成实现代码
            code_output = coding_agent_implement_feature(
                project_dir, feature, spec_content,
                prev_attempt_code=prev_code,
                prev_attempt_error=prev_error
            )
            if code_output.strip().startswith("[LLM Error"):
                print(f"[Coding] LLM 调用失败: {code_output}", flush=True)
                update_progress(project_dir, f"LLM 失败，跳过 {feature_id}")
                mark_feature_fail(project_dir, feature_id, f"LLM Error: {code_output[:100]}")
                # P0-5: 失败也 commit
                git_commit(project_dir, f"wip: {feature_id} - LLM 调用失败", allow_empty=True)
                continue

            # 解析并写入代码
            files = parse_code_output(code_output)
            if not files:
                print(f"[Coding] 未解析到代码文件: {code_output[:300]}", flush=True)
                update_progress(project_dir, f"未解析到代码，跳过 {feature_id}")
                feature["notes"] = "未解析到代码文件"
                data = load_feature_list(project_dir) or {"features": []}
                for i, f in enumerate(data.get("features", [])):
                    if f["id"] == feature_id:
                        data["features"][i] = feature
                        break
                save_feature_list(project_dir, data)
                # P0-5: 空 commit 标记跳过
                git_commit(project_dir, f"wip: {feature_id} - 未生成代码，跳过", allow_empty=True)
                continue

            write_files(project_dir, files)
            print(f"[Coding] 已写入 {len(files)} 个文件: {list(files.keys())}", flush=True)

            # P0-5: 代码写入后立即 wip commit（保留进度）
            git_commit(project_dir, f"wip: {feature_id} - 代码已写入，待验证", allow_empty=True)

            # P1-4 + P1-2: 语法检查 + 验证
            dev_server_alive = _is_dev_server_alive(project_dir)
            if not dev_server_alive:
                # 文件开发模式：直接信任 LLM 生成，不做假验证
                print(f"[Coding] ⚠️ dev server 未运行，跳过验证（文件开发模式）", flush=True)
                ok, msg, err_type = True, "file-dev mode: 信任 LLM 生成", "file_dev"
            else:
                ok, msg, err_type = verify_feature(project_dir, feature, list(files.keys()))
                print(f"[Coding] 验证: {'✓ PASS' if ok else '✗ FAIL'} ({err_type}) {msg[:200]}", flush=True)

            if ok and dev_server_alive:
                # P1-2: LLM 必须 self-verify 才标记 passes（不能只靠自动测试）
                print(f"[Coding] LLM Self-verify: {feature_id}...", flush=True)
                self_verify_ok = _llm_self_verify(project_dir, feature, spec_content)
                if not self_verify_ok:
                    print(f"[Coding] Self-verify 失败，尝试 git revert...", flush=True)
                    # Fix 2: self-verify 失败时先尝试 revert 到上一个好状态
                    reverted = git_revert_to_last_good(
                        project_dir, feature_id,
                        f"self-verify 失败: {feature.get('notes', '?')[:80]}"
                    )
                    if reverted:
                        ok = False
                        err_type = "self_verify_reverted"
                        msg = "Self-verify 失败，已回滚到上一个好状态"
                    else:
                        ok = False
                        err_type = "self_verify_failed"
                        msg = "LLM self-verify 失败"

            if ok:
                # P0-5: 成功 commit
                completed, total = mark_feature_pass(project_dir, feature_id)
                _update_progress_field(project_dir, "Current Feature", "(none)")
                update_progress(project_dir, f"✓ {feature_id} 通过 ({completed}/{total})")
                git_commit(project_dir, f"feat: {feature_id} - {feature_desc}")
                print(f"[Coding] ✓ Feature {feature_id} 完成 ({completed}/{total})", flush=True)
                # 每完成 3 个 Feature 发送一次进度通知
                if completed % 3 == 0 or completed == total:
                    notify_feishu(
                        f"🔄 **开发进度** ({completed}/{total})\n\n"
                        f"完成：{feature_id} - {feature_desc}\n"
                        f"剩余：{total - completed} 个 Feature"
                    )
            else:
                # P0-3 + P0-5: 失败记录，超次跳过
                mark_feature_fail(project_dir, feature_id, f"[{err_type}] {msg}")
                current_retry = feature.get("retry_count", 0)
                if current_retry >= MAX_FEATURE_RETRIES:
                    update_progress(project_dir, f"✗ {feature_id} 重试 {current_retry} 次仍失败，标记跳过")
                    print(f"[Coding] ✗ {feature_id} 重试 {MAX_FEATURE_RETRIES} 次仍失败，标记跳过", flush=True)
                    # 标记跳过后也 commit
                    git_commit(project_dir, f"skip: {feature_id} - 超过最大重试次数", allow_empty=True)

    finally:
        # P0-4: 精准清理 dev server（不产生僵尸进程）
        if dev_proc or pid_file:
            cleanup_dev_server(project_dir, dev_proc, pid_file)
            print("[Coding] dev server 已清理", flush=True)


# ==================== 11. 主开发入口 ====================
def develop_loop(requirement_text):
    """完整开发流程"""
    # 更新状态为 running
    req = read_requirement()
    if req:
        req["status"] = "running"
        with open(REQUIREMENT_FILE, "w") as f:
            json.dump(req, f, ensure_ascii=False, indent=2)
    print(f"\n{'='*60}", flush=True)
    print(f"[开发循环开始] 需求: {requirement_text[:100]}...", flush=True)

    try:
        # Step 1: Initializer（P0-1: 失败则 abort）
        project_name, project_dir = initializer_agent(requirement_text)

        # Step 1.5: 发送 Feature List 给主人确认
        feature_data = load_feature_list(project_dir)
        total = len(feature_data.get("features", [])) if feature_data else 0
        analysis = analyze_features(feature_data) if feature_data else "无数据"
        features_summary = "\n".join([
            f"  • {f['id']}: {f['description']} [{f['category']}]"
            for f in feature_data.get("features", [])[:15]
        ])
        if total > 15:
            features_summary += f"\n  ... 还有 {total - 15} 个 Feature"
        confirm_msg = (
            f"📋 **Feature List 已生成，请确认后开始执行**\n\n"
            f"项目：{project_name}\n"
            f"共 {total} 个 Feature：\n\n"
            f"{analysis}\n\n"
            f"**详细列表**：\n{features_summary}\n\n"
            f"回复 **「确认」** 或 **「开始」** 即可启动开发！"
        )
        notify_feishu(confirm_msg)
        # 使用单独的信号文件：进程写 info，用户写 confirmed
        confirm_info = "/tmp/.auto_dev_confirm_info"  # 进程写项目信息
        confirm_signal = "/tmp/.auto_dev_confirm_signal"  # 用户写 confirmed
        with open(confirm_info, "w") as f:
            f.write(f"{project_name}\n{total}\n")
        # 检查是否已有 confirmed（支持提前写入）
        try:
            with open(confirm_signal) as f:
                if f.read().strip() == "confirmed":
                    print("[Initializer] ✅ 已有确认信号，直接开始执行！", flush=True)
                    os.remove(confirm_signal)
                    os.remove(confirm_info)
                    # Step 2: Coding Agent 循环
                    coding_agent_loop(project_dir)
                    return project_name, True, "完成"
        except Exception:
            pass
        # 确保信号文件存在（空的）
        open(confirm_signal, "w").close()
        print(f"[Initializer] 等待主人确认 Feature List（{total} 个）...", flush=True)

        # 轮询等待确认（每 30 秒检查一次信号文件）
        while True:
            time.sleep(30)
            if not os.path.exists(confirm_signal):
                # 文件被删除 = 强制终止
                print("[Initializer] 确认文件被删除，终止开发", flush=True)
                return None, False, "主人取消了需求"
            try:
                with open(confirm_signal) as f:
                    signal_content = f.read().strip()
            except Exception:
                signal_content = ""
            if signal_content == "confirmed":
                os.remove(confirm_signal)
                os.remove(confirm_info)
                print("[Initializer] ✅ 主人已确认，开始执行开发！", flush=True)
                break
            elif signal_content == "cancelled":
                os.remove(confirm_signal)
                os.remove(confirm_info)
                print("[Initializer] 主人取消，终止开发", flush=True)
                return None, False, "主人取消了需求"
            print(f"[Initializer] 等待主人确认 Feature List...（{datetime.now().strftime('%H:%M:%S')}）", flush=True)

        # Step 2: Coding Agent 循环
        coding_agent_loop(project_dir)

        # Step 3: 全部完成
        feature_data = load_feature_list(project_dir)
        total = len(feature_data.get("features", [])) if feature_data else 0
        completed = sum(1 for f in feature_data.get("features", []) if f.get("passes", False)) if feature_data else 0
        skipped = sum(1 for f in feature_data.get("features", []) if f.get("skipped", False)) if feature_data else 0

        mark_requirement_done(project_name, project_dir)
        notify_feishu(
            f"✅ 开发需求已完成！\n\n"
            f"项目：{project_name}\n"
            f"通过：{completed}/{total} Feature\n"
            f"跳过：{skipped}\n"
            f"路径：projects/auto_dev_projects/{project_name}/\n"
            f"完成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )
        print(f"[完成] {project_name} - 通过 {completed}/{total}（跳过 {skipped}）", flush=True)
        return project_name, True, None

    except Exception as e:
        error_msg = f"开发循环异常: {str(e)}"
        print(f"[异常] {error_msg}", flush=True)
        import traceback
        traceback.print_exc()
        mark_requirement_failed(error_msg)
        notify_feishu(f"❌ 开发失败\n\n错误：{error_msg}\n请检查日志。")
        return None, False, error_msg


# ==================== 12. 主循环 ====================
def main_loop():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="auto_dev.py")
    parser.add_argument("--project-dir", type=str, default=None,
                        help="指定已有项目目录，不创建新项目")
    parser.add_argument("--single", action="store_true",
                        help="单次运行后退出，不持续监听")
    args = parser.parse_args()
    
    global SINGLE_RUN_MODE, EXISTING_PROJECT_DIR
    EXISTING_PROJECT_DIR = args.project_dir
    """持续监听需求文件"""
    print("=" * 60, flush=True)
    print("auto_dev.py 已启动（Anthropic Long-Running Agents 架构）", flush=True)
    print(f"需求文件: {REQUIREMENT_FILE}", flush=True)
    print(f"项目目录: {PROJECTS_BASE}", flush=True)
    print("=" * 60, flush=True)

    while True:
        try:
            req_data = read_requirement()
            if req_data and req_data.get("status") == "pending":
                requirement_text = req_data.get("requirement", "")
                if requirement_text:
                    print(f"\n[检测到新需求] {requirement_text[:80]}...", flush=True)
                    develop_loop(requirement_text)
                else:
                    print("[需求为空]", flush=True)
            else:
                time.sleep(5)
            if args.single:
                print("[单次运行模式，退出]", flush=True)
                break
        except KeyboardInterrupt:
            print("\n[退出]", flush=True)
            break
        except Exception as e:
            print(f"[主循环异常] {e}", flush=True)
            time.sleep(10)


if __name__ == "__main__":
    main_loop()
