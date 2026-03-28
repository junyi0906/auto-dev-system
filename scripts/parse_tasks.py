#!/usr/bin/env python3
import sys, json, random

try:
    data = json.load(sys.stdin)
    tasks = data.get('tasks', [])
    available = [t for t in tasks if t.get('status') == 'open' and t.get('slots_remaining', 0) > 0]

    if not available:
        print("NONE")
    else:
        # Pick task with lowest submission count (highest success chance)
        available.sort(key=lambda x: x.get('submission_count', 999))
        task = available[0]  # pick the one with fewest submissions
        print(task.get('task_id', 'NONE'))
except Exception as e:
    print(f"ERROR:{e}")
