#!/usr/bin/env python3
"""
owner_decision.py — 处理主人决策记录与状态更新
用法：python3 owner_decision.py record <feature_id> <target> <decision> [notes]
       python3 owner_decision.py check <feature_id> <target>
"""
import sys, os, json
from datetime import datetime

AUTODEV = '/Users/mima1234/.openclaw/workspace/.autodev'

def now():
    return datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')

def check_pending(feature_id, target):
    """检查 pending 记录是否存在且状态正确"""
    pending_path = os.path.join(AUTODEV, 'runtime/pending_owner_reviews.json')
    pending = json.load(open(pending_path))
    matching = [r for r in pending.get('pending', [])
                if r.get('feature_id') == feature_id and r.get('target_type') == target]
    if not matching:
        return False, "pending 记录不存在"
    rec = matching[0]
    if rec.get('status') not in ('pending', 'approved'):
        return False, f"pending status={rec.get('status')}"
    if rec.get('test_mode') == True:
        return False, "test_mode=true 不得用于真实流程"
    return True, rec

def record_decision(feature_id, target, decision, notes=None, reflux_node=None):
    """记录主人决策"""
    pending_path = os.path.join(AUTODEV, 'runtime/pending_owner_reviews.json')
    fs_path = os.path.join(AUTODEV, 'runtime/feature_state.json')
    ts = now()
    
    # G26/G27 检查
    ok, rec = check_pending(feature_id, target)
    if not ok:
        print(f"ERROR: {rec} (G26/G27)")
        return False
    
    # 确定目标文件
    if target == 'plan_evalspec':
        decision_file = os.path.join(AUTODEV, 'runtime/owner_plan_evalspec_review.json')
        cfg_update = {'status': 'eval_spec_frozen'}
    elif target == 'final_plan':
        decision_file = os.path.join(AUTODEV, 'runtime/owner_review_decision.json')
        cfg_update = {}
    elif target == 'taskpool_evalspec':
        decision_file = os.path.join(AUTODEV, 'runtime/owner_taskpool_evalspec_review.json')
        cfg_update = {'status': 'eval_spec_frozen'}
    elif target == 'final_taskpool':
        decision_file = os.path.join(AUTODEV, 'runtime/owner_review_decision.json')
        cfg_update = {}
    else:
        print(f"ERROR: unknown target: {target}")
        return False
    
    # 写入决策文件
    decision_record = {
        'feature_id': feature_id,
        'target': target,
        'decision': decision,
        'decided_at': ts,
        'decider': 'owner',
        'notes': notes,
        '回流节点': reflux_node,
        '回流要求': decision if decision in ('major_revision', 'minor_revision') else None,
        'next_step': None
    }
    
    if decision == 'approved':
        if target == 'plan_evalspec':
            decision_record['next_step'] = 'freeze_plan_eval_spec'
        elif target == 'final_plan':
            decision_record['next_step'] = 'generate_taskpool_candidate'
        elif target == 'taskpool_evalspec':
            decision_record['next_step'] = 'freeze_taskpool_eval_spec'
        elif target == 'final_taskpool':
            decision_record['next_step'] = 'enter_execution'
    elif decision in ('major_revision', 'minor_revision'):
        decision_record['回流要求'] = decision
        decision_record['next_step'] = f'reenter闭环_{target}_{decision}'
    elif decision == 'rejected':
        decision_record['next_step'] = 'feature_failed'
    
    json.dump(decision_record, open(decision_file, 'w'), indent=2, ensure_ascii=False)
    print(f"已写入: {decision_file}")
    
    # 更新 pending 记录
    pending = json.load(open(pending_path))
    for r in pending.get('pending', []):
        if r.get('feature_id') == feature_id and r.get('target_type') == target:
            r['status'] = decision
            r['resolved_at'] = ts
            r['owner_decision'] = decision
            r['owner_notes'] = notes
    json.dump(pending, open(pending_path, 'w'), indent=2, ensure_ascii=False)
    print("pending_owner_reviews.json 已更新")
    
    # 更新 feature_state
    fs = json.load(open(fs_path)) if os.path.exists(fs_path) else {}
    fs['feature_id'] = feature_id
    fs['updated_at'] = ts
    
    if target == 'plan_evalspec':
        fs['owner_plan_evalspec_approved'] = (decision == 'approved')
    elif target == 'final_plan':
        fs['owner_plan_approved'] = (decision == 'approved')
        if decision != 'approved':
            fs['pending_owner_feedback'] = decision
    elif target == 'taskpool_evalspec':
        fs['owner_taskpool_evalspec_approved'] = (decision == 'approved')
    elif target == 'final_taskpool':
        fs['owner_taskpool_approved'] = (decision == 'approved')
        if decision != 'approved':
            fs['pending_owner_feedback'] = decision
    
    if decision == 'approved':
        pass  # 下一步由其他脚本处理
    elif decision in ('major_revision', 'minor_revision'):
        fs['status'] = f'{target}_owner_revise_requested'
    elif decision == 'rejected':
        fs['status'] = 'failed'
    
    json.dump(fs, open(fs_path, 'w'), indent=2)
    print(f"feature_state.json 已更新: status={fs.get('status')}")
    
    return True

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python3 owner_decision.py record/check ...")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == 'record' and len(sys.argv) >= 5:
        feature_id = sys.argv[2]
        target = sys.argv[3]
        decision = sys.argv[4]
        notes = sys.argv[5] if len(sys.argv) > 5 else None
        reflux_node = sys.argv[6] if len(sys.argv) > 6 else None
        ok = record_decision(feature_id, target, decision, notes, reflux_node)
        sys.exit(0 if ok else 1)
    
    elif cmd == 'check' and len(sys.argv) >= 4:
        feature_id = sys.argv[2]
        target = sys.argv[3]
        ok, rec = check_pending(feature_id, target)
        if ok:
            print(f"✅ pending 记录验证通过: review_id={rec.get('review_id')}, status={rec.get('status')}")
        else:
            print(f"❌ {rec}")
        sys.exit(0 if ok else 1)
    
    else:
        print(f"用法: python3 owner_decision.py record <fid> <target> <decision> [notes]")
        print(f"       python3 owner_decision.py check <fid> <target>")
        sys.exit(1)
