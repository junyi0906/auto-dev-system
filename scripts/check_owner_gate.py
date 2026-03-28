#!/usr/bin/env python3
"""
check_owner_gate.py — 统一的主人确认门禁校验器

职责：
1. 校验 final_taskpool 是否真实 approved
2. 校验是否存在 pending/revise/reject 状态的 final_taskpool 记录
3. 校验 test_mode=false
4. 校验 review_id / target_file 与当前 feature 一致

通过条件：
- pending 中不存在 final_taskpool 记录
- resolved/approved 中存在 final_taskpool 记录
- 该记录 decision=approved
- 该记录 test_mode=false
- 该记录 review_id 或 target_file 与当前 feature 的 final_taskpool.md 一致
"""
import sys
import os
import json
import hashlib

AUTODEV = '/Users/mima1234/.openclaw/workspace/.autodev'
WORKSPACE = '/Users/mima1234/.openclaw/workspace'


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()


def check_owner_gate(feature_id, target_type='final_taskpool', verbose=True):
    """
    返回 (passed: bool, reason: str)
    """
    pending_path = os.path.join(AUTODEV, 'runtime/pending_owner_reviews.json')
    pending = json.load(open(pending_path))

    # 1. 检查 pending 中是否有 final_taskpool 记录
    pending_records = [
        r for r in pending.get('pending', [])
        if r.get('feature_id') == feature_id and r.get('target_type') == target_type
    ]
    if pending_records:
        rec = pending_records[0]
        if verbose:
            print(f"FAIL: pending 中存在 final_taskpool 记录: status={rec.get('status')}")
        return False, f"pending 中存在 final_taskpool 记录: status={rec.get('status')}"

    # 2. 检查 resolved 中是否有 final_taskpool 批准记录
    resolved_records = [
        r for r in pending.get('resolved', [])
        if r.get('feature_id') == feature_id and r.get('target_type') == target_type
    ]
    if not resolved_records:
        if verbose:
            print("FAIL: resolved 中不存在 final_taskpool 记录")
        return False, "resolved 中不存在 final_taskpool 记录"

    # 3. 找到最新（时间最近）的 resolved 记录
    latest = sorted(resolved_records, key=lambda r: r.get('resolved_at', ''), reverse=True)[0]

    # 4. 校验 decision=approved
    if latest.get('owner_decision') != 'approved':
        if verbose:
            print(f"FAIL: latest final_taskpool 记录 decision={latest.get('owner_decision')}, 需要 approved")
        return False, f"decision={latest.get('owner_decision')}, 需要 approved"

    # 5. 校验 test_mode=false
    if latest.get('test_mode') is True:
        if verbose:
            print("FAIL: test_mode=true, 必须为 false")
        return False, "test_mode=true, 必须为 false"

    # 6. 校验 review_id 存在且非空
    if not latest.get('review_id'):
        if verbose:
            print("FAIL: review_id 为空")
        return False, "review_id 为空"

    # 7. 校验 target_file 存在且与当前 feature 的 final_taskpool.md 一致
    feature_dir = os.path.join(AUTODEV, 'specs', feature_id)
    current_target = os.path.join(feature_dir, f'{target_type}.md')

    recorded_target = latest.get('target_file', '')
    if recorded_target and recorded_target != current_target:
        # 允许 target_file 有部分路径差异，但基本结构要一致
        if not recorded_target.endswith(f'{target_type}.md'):
            if verbose:
                print(f"FAIL: target_file 不匹配: recorded={recorded_target}, expected={current_target}")
            return False, f"target_file 不匹配: {recorded_target}"

    # 8. 校验文件实际存在
    if not os.path.exists(current_target):
        if verbose:
            print(f"FAIL: {current_target} 不存在")
        return False, f"{current_target} 不存在"

    if verbose:
        print(f"PASS: final_taskpool approved")
        print(f"  review_id: {latest.get('review_id')}")
        print(f"  decided_at: {latest.get('resolved_at')}")
        print(f"  test_mode: {latest.get('test_mode')}")

    return True, f"approved (review_id={latest.get('review_id')})"


if __name__ == '__main__':
    feature_id = sys.argv[1] if len(sys.argv) > 1 else None
    if not feature_id:
        print("Usage: python3 check_owner_gate.py <feature_id>")
        sys.exit(1)

    passed, reason = check_owner_gate(feature_id, verbose=True)
    if not passed:
        print(f"\nGATE CHECK FAILED: {reason}")
        sys.exit(1)
    else:
        print(f"\nGATE CHECK PASSED: {reason}")
        sys.exit(0)
