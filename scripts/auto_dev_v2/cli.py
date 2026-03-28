#!/usr/bin/env python3
# auto_dev_v2 CLI - 与 auto_dev_v2 主逻辑交互的命令行接口
"""
用法：
  python3 cli.py start "<需求描述>"          # 开始新需求
  python3 cli.py ask "<用户回答>"            # 回答分析问题
  python3 cli.py confirm                     # 确认计划
  python3 cli.py status                      # 查看当前状态
  python3 cli.py run                         # 运行（推进状态机一步）
"""
import sys
import os
import json

sys.path.insert(0, os.path.dirname(__file__))
import auto_dev_v2 as ad

REQUIREMENT_FILE = os.path.expanduser("~/.openclaw/workspace/.auto_dev_requirement.json")


def cmd_status():
    req = ad.load_req()
    if not req:
        print("没有进行中的需求")
        return
    print(f"状态: {req.get('phase', '?')} / {req.get('status', '?')}")
    print(f"需求: {req.get('requirement', '')[:80]}")

    if req.get("status") == "analyzing":
        dim_idx = req.get("current_dimension", 0)
        q = req.get("pending_question", "（未知）")
        print(f"\n当前问题（第 {dim_idx+1}/{len(ad.ANALYSIS_DIMENSIONS)} 步）：")
        print(f"  {q}")
        answered = len(req.get("qa_log", []))
        print(f"已回答: {answered}/{len(ad.ANALYSIS_DIMENSIONS)}")

    elif req.get("status") == "plan_pending":
        print(f"\n{req.get('plan', {}).get('text', '（无计划）')[:300]}...")
        print(f"\n任务数: {len(req.get('plan', {}).get('tasks', []))}")


def cmd_start(requirement_text):
    if not requirement_text:
        print("错误：需要提供需求描述")
        return

    # 尝试确定项目目录
    project_dir = ""
    # 查找需求中提到的路径
    import re
    path_match = re.search(r'~/[\w\-]+', requirement_text)
    if path_match:
        candidate = os.path.expanduser(path_match.group())
        if os.path.exists(candidate):
            project_dir = candidate

    data = {
        "requirement": requirement_text,
        "status": "pending",
        "phase": "analyzer",
        "project_dir": project_dir,
        "qa_log": [],
        "current_dimension": 0,
        "created_at": ad.datetime.now().isoformat()
    }
    ad.save_req(data)
    print(f"需求已创建: {requirement_text[:60]}...")
    print(f"项目目录: {project_dir or '（未指定）'}")

    # 立即运行分析
    ad.main_loop()


def cmd_answer(answer_text):
    req = ad.load_req()
    if not req:
        print("没有进行中的需求")
        return
    if req.get("status") != "analyzing":
        print(f"当前不在分析阶段，状态是: {req.get('status')}")
        return

    print(f"收到回答: {answer_text[:60]}...")
    _, req = ad.process_analyzer_answer(req, answer_text)
    print("已处理，进入下一步")


def cmd_confirm():
    req = ad.load_req()
    if not req:
        print("没有进行中的需求")
        return
    if req.get("status") != "plan_pending":
        print(f"当前不在计划确认阶段，状态是: {req.get('status')}")
        return

    print("确认计划，开始执行...")
    req["status"] = "executing"
    req["phase"] = "coder"
    ad.save_req(req)
    ad.main_loop()


def cmd_run():
    ad.main_loop()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "start":
        requirement = sys.argv[2] if len(sys.argv) > 2 else ""
        cmd_start(requirement)
    elif cmd == "ask":
        answer = sys.argv[2] if len(sys.argv) > 2 else ""
        cmd_answer(answer)
    elif cmd == "confirm":
        cmd_confirm()
    elif cmd == "status":
        cmd_status()
    elif cmd == "run":
        cmd_run()
    else:
        print(__doc__)
