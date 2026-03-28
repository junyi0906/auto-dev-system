#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
auto_dev_v2 - 需求驱动的自动化开发系统

三阶段流程：
1. Analyzer（需求分析）— 主动提问，搞清楚需求，一次问一个问题
2. Planner（制定计划）— 基于清晰需求制定开发计划，用户确认后执行
3. Coder（自动执行）— 按计划自动执行任务，无需中间确认

不跳过任何阶段，每个阶段有明确退出条件。
"""

import os, sys, json, time, subprocess, ssl, urllib.request, re
from pathlib import Path
from datetime import datetime

# ==================== .env 加载 ====================
_ENV_FILE = os.path.expanduser("~/.openclaw/workspace/.env")
if os.path.exists(_ENV_FILE):
    with open(_ENV_FILE) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                os.environ[key.strip()] = value.strip()

# ==================== 配置 ====================
REQUIREMENT_FILE = os.path.expanduser("~/.openclaw/workspace/.auto_dev_requirement.json")
PROJECTS_BASE = os.path.expanduser("~/.openclaw/workspace/projects/auto_dev_projects")
LLM_RETRIES = 3
LLM_TIMEOUT = 120


# ==================== LLM 调用 ====================
def llm_call(messages, max_tokens=2000, temperature=0.3):
    key = os.environ.get("GLM5_API_KEY", os.environ.get("ZHIPU_API_KEY", ""))
    url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    payload = {"model": "glm-4", "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST"
    )
    ctx = ssl._create_unverified_context()
    last_error = ""
    for attempt in range(LLM_RETRIES):
        try:
            with urllib.request.urlopen(req, timeout=LLM_TIMEOUT, context=ctx) as r:
                result = json.loads(r.read())["choices"][0]["message"]
                content = result.get("content", "").strip()
                if content:
                    return content
                rc = result.get("reasoning_content", "") or ""
                for match in re.finditer(r'\{[\s\S]*\}', rc):
                    try:
                        parsed = json.loads(match.group())
                        return json.dumps(parsed)
                    except:
                        pass
                return rc if rc else "[LLM Error: 空响应]"
        except Exception as e:
            last_error = str(e)
            if attempt < LLM_RETRIES - 1:
                time.sleep(5)
    return f"[LLM Error: {last_error}]"


# ==================== 状态管理 ====================
def load_req():
    if os.path.exists(REQUIREMENT_FILE):
        with open(REQUIREMENT_FILE) as f:
            return json.load(f)
    return None


def save_req(data):
    data["updated_at"] = datetime.now().isoformat()
    with open(REQUIREMENT_FILE, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ==================== 分析维度（优化版）====================
# 每个维度：
# - id: 唯一标识
# - condition(req_data): 是否需要问这个维度（动态判断）
# - generate_question(req_data, answered): 基于上下文生成具体问题
# - extract_answer(question, user_answer, req_data): 从回答中提取信息





# ==================== 维度判断函数 ====================
def _has_context_in_requirement(req):
    """判断需求中是否已经包含项目背景信息"""
    text = req.get("requirement", "") + " " + req.get("project_dir", "")
    signals = ["~/", "目录", "已有代码", "现有项目", "在", "代码在", "项目在", "位于", "路径"]
    return any(s in text for s in signals) and req.get("project_dir", "")


def _has_scope_in_requirement(req):
    """判断需求中是否已经明确范围"""
    text = req.get("requirement", "")
    signals = ["核心是", "主要是", "要实现", "要添加", "功能是", "包括", "包含", "新增", "修改"]
    return any(s in text for s in signals)


def _has_tech_stack_in_requirement(req):
    """判断需求中是否已提及技术栈"""
    text = req.get("requirement", "")
    signals = ["python", "node", "react", "typescript", "postgresql", "redis", "java", "go", "rust", "vue", "api", "数据库"]
    return sum(1 for s in signals if s.lower() in text.lower()) >= 2


def _has_criteria_in_requirement(req):
    """判断需求中是否已有验收标准"""
    text = req.get("requirement", "")
    signals = ["通过", "验证", "可用", "完成", "必须", "应该", "达到", "标准"]
    return sum(1 for s in signals if s in text) >= 2


def _has_constraints_in_requirement(req):
    """判断需求中是否已有约束条件"""
    text = req.get("requirement", "")
    signals = ["不能", "不要", "必须兼容", "保持", "限制", "约束", "破坏", "不影响"]
    return any(s in text for s in signals)


def _gen_project_context_q(req, answered):
    """生成项目背景问题"""
    project_dir = req.get("project_dir", "")
    if project_dir and os.path.exists(project_dir):
        structure = analyze_project_structure(project_dir)
        return (
            f"📁 **项目背景确认**\n\n"
            f"项目路径：`{project_dir}`\n\n"
            f"现有结构：\n```\n{structure}\n```\n\n"
            f"请确认：\n"
            f"1. 这个结构是否准确？\n"
            f"2. 本次需求涉及哪些目录/模块？\n"
            f"3. 现有代码有什么需要注意的地方？"
        )
    return (
        "📍 **项目背景**\n\n"
        "请描述一下项目情况：\n"
        "1. 代码在哪个目录？\n"
        "2. 现有代码的主要技术栈是什么？\n"
        "3. 有哪些主要模块？"
    )


def _gen_tech_stack_q(req, answered):
    """生成技术栈问题"""
    # 如果需求中提到了一些技术，但不完整
    text = req.get("requirement", "")
    mentioned = [s for s in ["Python", "Node", "React", "TypeScript", "PostgreSQL", "Redis", "API"]
                 if s.lower() in text.lower()]
    if mentioned:
        return (
            f"我注意到需求中提到了：{', '.join(mentioned)}\n\n"
            f"请确认完整的技术栈：\n"
            f"1. 后端语言和框架？\n"
            f"2. 前端语言和框架？\n"
            f"3. 数据库？\n"
            f"4. 其他重要的库或服务？"
        )
    return (
        "📍 **技术栈确认**\n\n"
        "这个项目用什么技术栈？\n"
        "1. 后端：语言 + 框架\n"
        "2. 前端：语言 + 框架\n"
        "3. 数据库\n"
        "4. 其他（缓存、队列等）"
    )


# ==================== 答案提取函数 ====================
def _extract_project_context(question, answer, req):
    # 提取目录路径
    path_match = re.search(r'[`"\'"]?(/[\w\-./]+)[`"\'"]?', answer)
    if path_match:
        path = path_match.group(1).strip()
        if os.path.exists(os.path.expanduser(path)):
            req["project_dir"] = os.path.expanduser(path)
    return answer


def _extract_requirement_scope(question, answer, req):
    return answer


def _extract_tech_stack(question, answer, req):
    # 从回答中提取技术栈信息，存入结构化字段
    tech_stack = {}
    if "python" in answer.lower(): tech_stack["backend"] = "Python"
    if "node" in answer.lower(): tech_stack["backend"] = "Node.js"
    if "react" in answer.lower(): tech_stack["frontend"] = "React"
    if "typescript" in answer.lower(): tech_stack["frontend"] = "TypeScript"
    if "postgresql" in answer.lower() or "postgres" in answer.lower(): tech_stack["database"] = "PostgreSQL"
    if "redis" in answer.lower(): tech_stack["cache"] = "Redis"
    if tech_stack:
        req["tech_stack"] = tech_stack
    return answer


def _extract_criteria(question, answer, req):
    req["success_criteria"] = answer
    return answer


def _extract_constraints(question, answer, req):
    if "无" in answer or "没有" in answer or "暂无" in answer:
        req["constraints"] = "无特殊约束"
        return "无特殊约束"
    req["constraints"] = answer
    return answer


# ==================== 飞书通知 ====================
def notify_feishu(message_text):
    queue_file = "/tmp/.auto_dev_feishu_queue"
    try:
        with open(queue_file, "a") as f:
            f.write(message_text + "\n---\n")
        print(f"[通知] 已加入队列: {message_text[:60]}", flush=True)
    except Exception as e:
        print(f"[通知失败] {e}", flush=True)


# ==================== 阶段一：需求分析（Analyzer）====================
def analyzer_phase(req_data):
    """
    分析阶段：动态决定下一个要问的问题，直到所有必要维度都已明确。
    """
    requirement_text = req_data.get("requirement", "")

    # 找出所有需要问的维度
    needed = [d for d in DIMENSIONS if d["condition"](req_data)]

    # 找出已回答的维度
    answered_ids = {item["id"] for item in req_data.get("qa_log", [])}
    pending = [d for d in needed if d["id"] not in answered_ids]

    if not pending:
        # 所有必要维度都已明确 → 生成摘要，进入计划阶段
        summary = generate_requirement_summary(req_data)
        req_data["requirement_summary"] = summary
        req_data["phase"] = "planner"
        req_data["status"] = "planning"
        save_req(req_data)

        summary_msg = (
            f"📋 **需求摘要**\n\n"
            f"{summary}\n\n"
            f"如果以上摘要准确，回复 **「确认需求」** 进入制定计划阶段。\n"
            f"如果有问题，告诉我哪里需要修正。"
        )
        notify_feishu(summary_msg)
        return "planning", req_data

    # 选择下一个要问的维度（第一个 pending）
    dim = pending[0]

    # 生成具体问题
    answered_items = req_data.get("qa_log", [])
    question = dim["generate_question"](req_data, answered_items)

    # 保存当前状态（等待用户回答）
    req_data["pending_dimension"] = dim["id"]
    req_data["pending_question"] = question
    req_data["phase"] = "analyzer"
    req_data["status"] = "analyzing"
    save_req(req_data)

    print(f"[Analyzer] 发送问题 [{dim['id']}]: {question[:60]}", flush=True)
    return "analyzing", req_data


def process_analyzer_answer(req_data, answer):
    """
    处理用户对分析问题的回答。
    """
    dim_id = req_data.get("pending_dimension", "")
    question = req_data.get("pending_question", "")

    if not dim_id:
        print("[Analyzer] 警告：没有待回答的问题", flush=True)
        return analyzer_phase(req_data)

    # 找到维度定义
    dim = next((d for d in DIMENSIONS if d["id"] == dim_id), None)
    if not dim:
        return analyzer_phase(req_data)

    # 提取答案（可能更新 req_data 的结构化字段）
    extracted = dim["extract"](question, answer, req_data)

    # 记录问答
    qa_log = req_data.get("qa_log", [])
    qa_log.append({
        "id": dim_id,
        "label": dim["label"],
        "question": question,
        "answer": answer,
        "extracted": extracted,
        "asked_at": datetime.now().isoformat()
    })
    req_data["qa_log"] = qa_log
    req_data["pending_dimension"] = None
    req_data["pending_question"] = None
    save_req(req_data)

    # 继续分析下一个问题
    return analyzer_phase(req_data)


def generate_requirement_summary(req_data):
    """根据问答生成需求摘要"""
    qa_log = req_data.get("qa_log", [])
    requirement_text = req_data.get("requirement", "")
    project_dir = req_data.get("project_dir", "")
    tech_stack = req_data.get("tech_stack", {})
    success_criteria = req_data.get("success_criteria", "")
    constraints = req_data.get("constraints", "")

    # 收集结构化答案
    answers = {}
    for item in qa_log:
        answers[item["id"]] = item.get("extracted", item.get("answer", ""))

    prompt = f"""基于以下信息，生成一份简洁的需求摘要。

原始需求：
{requirement_text}

项目路径：{project_dir or "未指定"}

问答分析：
{json.dumps(qa_log, ensure_ascii=False, indent=2)}

技术栈：{json.dumps(tech_stack, ensure_ascii=False)}
验收标准：{success_criteria}
约束条件：{constraints}

请用中文生成需求摘要，格式如下：
- **项目**：项目名称或路径
- **核心目标**：一句话描述核心要做什么
- **涉及范围**：具体涉及哪些模块或功能
- **技术栈**：使用的技术（从问答中提取）
- **验收标准**：必须完成什么才能算完成
- **可选范围**：如果时间紧可以省略的部分
- **风险提示**：可能遇到的问题

直接输出摘要，不要有多余的格式。"""
    result = llm_call([{"role": "user", "content": prompt}], max_tokens=1500, temperature=0.2)
    if result.startswith("[LLM Error"):
        # Fallback：手动拼接摘要
        scope = answers.get("requirement_scope", requirement_text)
        return (
            f"**项目**：{project_dir or '未指定'}\n"
            f"**核心目标**：{scope[:100]}\n"
            f"**技术栈**：{json.dumps(tech_stack) if tech_stack else '未明确'}\n"
            f"**验收标准**：{success_criteria[:100] if success_criteria else '未明确'}\n"
            f"**约束条件**：{constraints}"
        )
    return result


def analyze_project_structure(project_dir):
    """分析项目目录结构"""
    structure_lines = []
    try:
        for root, dirs, files in os.walk(project_dir):
            dirs[:] = [d for d in dirs if d not in ["node_modules", ".git", "__pycache__", ".venv", "venv", ".venv", ".pytest_cache", "dist", "build", ".tox"]]
            level = root.replace(project_dir, "").count(os.sep)
            if level < 3:
                indent = "  " * level
                folder_name = os.path.basename(root)
                structure_lines.append(f"{indent}{folder_name}/")
    except Exception as e:
        return f"（无法分析：{e}）"
    return "\n".join(structure_lines[:40])


# ==================== 阶段二：制定计划（Planner）====================
def planner_phase(req_data):
    """计划阶段：基于清晰的需求，制定开发计划。"""
    requirement_summary = req_data.get("requirement_summary", "")
    requirement_text = req_data.get("requirement", "")
    project_dir = req_data.get("project_dir", "")
    tech_stack = req_data.get("tech_stack", {})
    success_criteria = req_data.get("success_criteria", "")
    constraints = req_data.get("constraints", "")

    existing_arch = ""
    if project_dir and os.path.exists(project_dir):
        structure = analyze_project_structure(project_dir)
        existing_arch = f"## 现有项目结构\n```\n{structure}\n```\n\n"

    plan_prompt = f"""你是一个资深架构师。基于以下清晰的需求，制定一份开发计划。

{existing_arch}## 需求摘要
{requirement_summary}

## 原始需求
{requirement_text}

## 技术栈
{json.dumps(tech_stack, ensure_ascii=False, indent=2)}

## 验收标准
{success_criteria}

## 约束条件
{constraints}

请制定开发计划，格式如下：

## 开发计划

### 架构分析
- 现有架构是什么样的（从项目结构推断）
- 本次改动涉及哪些模块

### 任务拆解
将开发拆解为5-15个具体任务，每个任务格式：
- **任务N：名称**
  描述：
  涉及文件/模块：
  验收标准（怎么算完成）：
  预估难度（简单/中等/复杂）：

### 执行顺序
先做什么，后做什么，为什么这样排序

### 风险点
可能遇到什么问题
"""
    result = llm_call([{"role": "user", "content": plan_prompt}], max_tokens=4000, temperature=0.2)
    if result.startswith("[LLM Error]"):
        notify_feishu(f"[Planner] 计划生成失败：{result}")
        return "planning", req_data

    tasks = parse_tasks_from_plan(result)

    req_data["raw_plan"] = result
    req_data["plan"] = {"text": result, "tasks": tasks}
    req_data["phase"] = "planner"
    req_data["status"] = "plan_pending"
    save_req(req_data)

    plan_msg = (
        f"📐 **开发计划（待确认）**\n\n"
        f"{result}\n\n"
        f"共 {len(tasks)} 个任务\n\n"
        f"回复 **「确认」** 开始执行，\n"
        f"回复 **「修改计划」** 告诉我需要改什么。"
    )
    notify_feishu(plan_msg)
    return "planning", req_data


def parse_tasks_from_plan(plan_text):
    tasks = []
    pattern = r'\*\*任务(\d+)[:：]\s*([^\n]+)\*\*'
    matches = re.findall(pattern, plan_text)
    for num, name in matches:
        tasks.append({
            "id": f"task-{num.zfill(2)}",
            "title": name.strip(),
            "status": "pending",
            "attempts": 0,
            "result": None
        })
    return tasks


# ==================== 阶段三：自动执行（Coder）====================
def coder_phase(req_data):
    """执行阶段：按计划顺序自动执行任务。"""
    tasks = req_data.get("plan", {}).get("tasks", [])
    project_name = req_data.get("project_name", "project")
    project_dir = req_data.get("project_dir", "")
    requirement_summary = req_data.get("requirement_summary", "")
    raw_plan = req_data.get("plan", {}).get("text", "")
    completed = 0
    failed = 0
    total = len(tasks)

    notify_feishu(
        f"🚀 **开始执行计划**\n\n"
        f"项目：{project_name}\n"
        f"共 {total} 个任务\n"
        f"开始时间：{datetime.now().strftime('%H:%M')}"
    )

    for i, task in enumerate(tasks):
        task_title = task["title"]

        req_data["current_task"] = task["id"]
        req_data["current_task_index"] = i + 1
        save_req(req_data)

        print(f"\n[Coder] >>> 任务 {i+1}/{total}: {task_title}", flush=True)

        task_result = execute_task(task, project_dir, requirement_summary, raw_plan)

        if task_result["status"] == "success":
            completed += 1
            task["status"] = "success"
            task["result"] = task_result
            if completed % 3 == 0 or completed == total:
                notify_feishu(
                    f"🔄 **执行进度** ({completed}/{total})\n\n"
                    f"完成：{task_title}\n"
                    f"成功：{completed} | 失败：{failed}"
                )
        else:
            failed += 1
            task["status"] = "failed"
            task["result"] = task_result
            notify_feishu(
                f"⚠️ **任务失败** {i+1}/{total}\n\n"
                f"任务：{task_title}\n"
                f"原因：{task_result.get('error', '?')}\n"
                f"继续执行下一个..."
            )

        req_data["plan"]["tasks"] = tasks
        save_req(req_data)

    req_data["status"] = "done"
    req_data["completed_at"] = datetime.now().isoformat()
    save_req(req_data)

    report = generate_report(req_data, completed, failed)
    notify_feishu(report)
    return "done", req_data


def execute_task(task, project_dir, requirement_summary, raw_plan):
    """执行单个任务"""
    task_title = task["title"]

    # 从 raw_plan 提取当前任务的详细描述
    task_pattern = rf'\*\*任务\w+[:：]\s*{re.escape(task_title)}\*\*'
    task_section = ""
    for m in re.finditer(task_pattern, raw_plan):
        start = m.start()
        next_m = re.search(r'\*\*任务\d+', raw_plan[start+1:])
        end = start + 1 + next_m.start() if next_m else start + 500
        task_section = raw_plan[start:end]
        break

    context = f"""## 任务
{task_title}

## 任务详情
{task_section}

## 需求背景
{requirement_summary}

## 项目目录
{project_dir}

请完成这个任务。
输出你创建/修改的文件路径和内容，格式：
```file:文件路径
文件内容
```

如果需要执行命令，在最后说明。
直接输出代码和命令，不要有多余的解释。"""

    result = llm_call([{"role": "user", "content": context}], max_tokens=4000, temperature=0.2)
    if result.startswith("[LLM Error]"):
        return {"status": "failed", "error": result}

    files = parse_code_blocks(result)
    if not files:
        return {"status": "failed", "error": "未解析到代码文件"}

    written = []
    for filepath, content in files.items():
        full_path = os.path.join(project_dir, filepath) if project_dir else filepath
        try:
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
            written.append(filepath)
        except Exception as e:
            print(f"[Coder] 写入失败 {filepath}: {e}", flush=True)

    return {
        "status": "success" if written else "failed",
        "written": written,
        "llm_output": result[:300]
    }


def parse_code_blocks(text):
    files = {}
    pattern = r'```(?:\w+:)?([^\n]+?)\n([\s\S]*?)```'
    for match in re.finditer(pattern, text):
        filepath = match.group(1).strip().replace("file:", "").strip()
        content = match.group(2)
        if filepath and content.strip():
            files[filepath] = content
    return files


def generate_report(req_data, completed, failed):
    tasks = req_data.get("plan", {}).get("tasks", [])
    project_name = req_data.get("project_name", "?")
    started = req_data.get("created_at", "?")[:16]
    finished = datetime.now().isoformat()[:16]

    task_lines = [f"{'✅' if t['status']=='success' else '❌'} {t['id']}: {t['title']}" for t in tasks]

    all_written = []
    for t in tasks:
        r = t.get("result", {})
        if r.get("written"):
            all_written.extend(r["written"])

    report = (
        f"## ✅ 开发报告\n\n"
        f"**项目**：{project_name}\n"
        f"**时间**：{started} → {finished}\n"
        f"**完成情况**：{completed}/{len(tasks)} 任务成功\n\n"
        f"### 任务状态\n" + "\n".join(task_lines) + "\n\n"
        f"### 代码变更\n"
    )
    if all_written:
        unique = list(dict.fromkeys(all_written))[:30]
        report += "\n".join([f"- {f}" for f in unique])
        if len(all_written) > 30:
            report += f"\n... 还有 {len(all_written)-30} 个文件"
    else:
        report += "（无代码变更）"

    if failed:
        report += "\n\n### ⚠️ 失败任务\n"
        for t in tasks:
            if t["status"] == "failed":
                report += f"- {t['title']}：{t.get('result',{}).get('error','?')}\n"

    report += "\n---\n*由 auto_dev_v2 自动生成*"
    return report


# ==================== 主入口 ====================
DIMENSIONS = [
    {
        "id": "project_context",
        "label": "项目背景",
        "condition": lambda req: not _has_context_in_requirement(req),
        "generate_question": _gen_project_context_q,
        "extract": _extract_project_context,
    },
    {
        "id": "requirement_scope",
        "label": "需求范围",
        "condition": lambda req: not _has_scope_in_requirement(req),
        "generate_question": lambda req, _: (
            "请具体描述一下这个需求：\n"
            "1. 这是新增功能、功能修改、还是重构？\n"
            "2. 核心要解决什么问题？\n"
            "3. 涉及哪些模块或文件？"
        ),
        "extract": _extract_requirement_scope,
    },
    {
        "id": "tech_stack",
        "label": "技术栈",
        "condition": lambda req: not _has_tech_stack_in_requirement(req),
        "generate_question": _gen_tech_stack_q,
        "extract": _extract_tech_stack,
    },
    {
        "id": "success_criteria",
        "label": "验收标准",
        "condition": lambda req: not _has_criteria_in_requirement(req),
        "generate_question": lambda req, _: (
            "怎么算「完成」？请列出具体的验收标准：\n"
            "比如：\n"
            "  - 哪些功能必须可用？\n"
            "  - 需要通过什么验证？\n"
            "  - 有没有性能要求？"
        ),
        "extract": _extract_criteria,
    },
    {
        "id": "constraints",
        "label": "约束条件",
        "condition": lambda req: not _has_constraints_in_requirement(req),
        "generate_question": lambda req, _: (
            "有没有什么约束条件需要注意？\n"
            "比如：\n"
            "  - 不能改哪些现有代码？\n"
            "  - 必须兼容什么版本？\n"
            "  - 有安全或性能要求？\n"
            "如果没有特别限制，直接回复「无」即可。"
        ),
        "extract": _extract_constraints,
    },
]

def main_loop():
    """主循环：根据当前状态决定下一步"""
    print("auto_dev_v2 启动", flush=True)

    while True:
        req_data = load_req()
        if not req_data:
            print("[ERROR] 未找到需求文件", flush=True)
            break

        status = req_data.get("status", "")
        phase = req_data.get("phase", "analyzer")

        print(f"[状态] phase={phase} status={status}", flush=True)

        if status in ("done", "failed"):
            print("[完成] 开发流程已结束", flush=True)
            break

        if status == "analyzing" or phase == "analyzer":
            dim_id = req_data.get("pending_dimension", "")
            question = req_data.get("pending_question", "")
            if question:
                dim_label = next((d["label"] for d in DIMENSIONS if d["id"] == dim_id), dim_id)
                print(f"\n📍 **需求分析 - {dim_label}**\n")
                print(question)
                print()
            else:
                _, req_data = analyzer_phase(req_data)
                question = req_data.get("pending_question", "")
                if question:
                    dim_id = req_data.get("pending_dimension", "")
                    dim_label = next((d["label"] for d in DIMENSIONS if d["id"] == dim_id), dim_id)
                    print(f"\n📍 **需求分析 - {dim_label}**\n")
                    print(question)
                    print()
            break

        if status == "planning" or phase == "planner":
            if status == "plan_pending":
                print("[Planner] 等待用户确认计划", flush=True)
                break
            else:
                print("[Planner] 生成开发计划...", flush=True)
                _, req_data = planner_phase(req_data)
                break

        if status == "executing" or phase == "coder":
            print("[Coder] 开始执行...", flush=True)
            _, req_data = coder_phase(req_data)
            break

        if status == "pending":
            req_data["status"] = "analyzing"
            req_data["phase"] = "analyzer"
            req_data["created_at"] = datetime.now().isoformat()
            req_data["qa_log"] = []
            save_req(req_data)
            continue  # 继续循环进入 analyzing 分支

        print(f"[未知状态] phase={phase} status={status}，等待处理", flush=True)
        break

    print("[主循环结束]", flush=True)


if __name__ == "__main__":
    main_loop()
