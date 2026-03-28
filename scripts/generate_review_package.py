#!/usr/bin/env python3
"""
generate_review_package.py — 生成主人审查包（含 spec.md + 上游原文）

4类审查包的最小上下文集：
  plan_evalspec:    spec.md + plan_eval_spec.md + review_summary.md + key_risks.md + decision_template.md
  final_plan:       spec.md + plan_eval_spec.md + final_plan.md + review_summary.md + key_risks.md + decision_template.md
  taskpool_evalspec: spec.md + final_plan.md + taskpool_eval_spec.md + review_summary.md + key_risks.md + decision_template.md
  final_taskpool:   spec.md + final_plan.md + taskpool_eval_spec.md + final_taskpool.md + review_summary.md + key_risks.md + decision_template.md
"""
import sys, os, json, shutil

AUTODEV = '/Users/mima1234/.openclaw/workspace/.autodev'
WORKSPACE = '/Users/mima1234/.openclaw/workspace'

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def copy_if_exists(src, dst):
    if os.path.exists(src):
        shutil.copy2(src, dst)
        return True
    return False

def listdir_files(dir_path):
    if not os.path.exists(dir_path):
        return []
    return [f for f in os.listdir(dir_path) if os.path.isfile(os.path.join(dir_path, f))]

def write_review_summary(path, feature_id, ts, target_type, options, upstream_files):
    with open(f'{path}/review_summary.md', 'w') as f:
        f.write(f"""# 审查包

## 审查目标

**feature**: `{feature_id}`
**本次确认对象**: `{target_type}.md`
**提交时间**: `{ts}`

## 决策选项

{options}

## 原文文件清单（本次确认所依据的所有文件）

""")
        for fname, label in upstream_files:
            f.write(f"- `{fname}` — {label}\n")
        f.write(f"""
## 系统状态

- `test_mode`: false（真实主人确认）
- `pending_owner_reviews.json`: 已写入有效记录

""")

def write_key_risks(path):
    with open(f'{path}/key_risks.md', 'w') as f:
        f.write("# 关键风险\n\n（由 AI 评估器识别）\n\n")

def write_decision_template(path, feature_id, target_type, ts):
    with open(f'{path}/decision_template.md', 'w') as f:
        f.write(f"""# 主人决策模板

feature：{feature_id}
确认对象：{target_type}.md
提交时间：{ts}

请回复：
- **approved** — 批准，继续下一步
- **revise + 具体要求** — 要求修改后重新提交
- **rejected + 原因** — 拒绝，feature 终止

---

当前系统状态：`waiting_owner_{target_type}_review`
后续脚本已停机，等待您的决议。
""")

def make_review_dir(feature_dir, review_id):
    d = os.path.join(feature_dir, 'owner_reviews', review_id)
    ensure_dir(d)
    return d

def get_upstream_files(feature_id, target_type, feature_dir):
    """返回 [(filename, label), ...] 列表，定义每类 review package 的最小上下文集"""
    spec = os.path.join(feature_dir, 'spec.md')
    files = []

    if target_type == 'plan_evalspec':
        files = [
            (spec, '原始需求文档（spec.md）'),
            (os.path.join(feature_dir, 'plan_eval_spec.md'), '方案评估标准（plan_eval_spec.md）'),
        ]
    elif target_type == 'final_plan':
        files = [
            (spec, '原始需求文档（spec.md）'),
            (os.path.join(feature_dir, 'plan_eval_spec.md'), '方案评估标准（plan_eval_spec.md）'),
            (os.path.join(feature_dir, 'final_plan.md'), '最终方案（final_plan.md）'),
        ]
    elif target_type == 'taskpool_evalspec':
        files = [
            (spec, '原始需求文档（spec.md）'),
            (os.path.join(feature_dir, 'final_plan.md'), '最终方案（final_plan.md）'),
            (os.path.join(feature_dir, 'taskpool_eval_spec.md'), '任务池评估标准（taskpool_eval_spec.md）'),
        ]
    elif target_type == 'final_taskpool':
        files = [
            (spec, '原始需求文档（spec.md）'),
            (os.path.join(feature_dir, 'final_plan.md'), '最终方案（final_plan.md）'),
            (os.path.join(feature_dir, 'taskpool_eval_spec.md'), '任务池评估标准（taskpool_eval_spec.md）'),
            (os.path.join(feature_dir, 'final_taskpool.md'), '最终任务池（final_taskpool.md）'),
        ]
    return files

def validate_upstream_files(upstream_files):
    """检查所有上游文件是否存在，缺失则报错"""
    missing = []
    for path, label in upstream_files:
        if not os.path.exists(path):
            missing.append(f"{label}: {path}")
    if missing:
        print("ERROR: 以下文件缺失，无法生成完整 review package:", file=sys.stderr)
        for m in missing:
            print(f"  - {m}", file=sys.stderr)
        print("GATE FAILED: review package 不完整，不得写入 pending 记录", file=sys.stderr)
        sys.exit(1)

def gen_review_package(feature_id, target_type, feature_dir, ts):
    """生成完整 review package（含 spec.md + 所有上游文件）"""
    rid = f'{target_type}-{ts.replace(":", "").replace("-", "")}'
    rdir = make_review_dir(feature_dir, rid)

    # 获取上游文件列表（用于写入 review_summary.md 和复制）
    upstream_files_def = get_upstream_files(feature_id, target_type, feature_dir)

    # 门禁：检查所有上游文件是否存在
    upstream_paths_labels = [(p, l) for p, l in upstream_files_def]
    validate_upstream_files(upstream_paths_labels)

    # 复制所有上游文件到 review package
    copied = []
    for src_path, label in upstream_files_def:
        fname = os.path.basename(src_path)
        dst = os.path.join(rdir, fname)
        shutil.copy2(src_path, dst)
        copied.append(fname)

    # 复制 plan_rounds 或 taskpool_rounds（如存在）
    if target_type in ('final_plan', 'final_taskpool'):
        rounds_dir = os.path.join(feature_dir, 'plan_rounds' if target_type == 'final_plan' else 'taskpool_rounds')
        if os.path.exists(rounds_dir):
            dst_rounds = os.path.join(rdir, os.path.basename(rounds_dir))
            shutil.copytree(rounds_dir, dst_rounds, dirs_exist_ok=True)

    # 生成 markdown 文件
    options_map = {
        'plan_evalspec': '- **APPROVED** — 批准，冻结评估标准\n- **REVISE** — 要求修改\n- **REJECTED** — 拒绝',
        'final_plan': '- **APPROVED** — 批准，进入任务池层\n- **MAJOR_REVISION** — 重大修改，重走完整闭环\n- **MINOR_REVISION** — 小修改\n- **REJECTED** — 拒绝',
        'taskpool_evalspec': '- **APPROVED** — 批准，冻结评估标准\n- **REVISE** — 要求修改\n- **REJECTED** — 拒绝',
        'final_taskpool': '- **APPROVED** — 批准，进入执行层\n- **MAJOR_REVISION** — 重大修改\n- **MINOR_REVISION** — 小修改\n- **REJECTED** — 拒绝',
    }
    options = options_map.get(target_type, '')

    # upstream_files for summary: (path, label) -> just filenames for display
    display_files = [(os.path.basename(p), l) for p, l in upstream_files_def]

    write_review_summary(rdir, feature_id, ts, target_type, options, display_files)
    write_key_risks(rdir)
    write_decision_template(rdir, feature_id, target_type, ts)

    print(f'REVIEW_ID={rid}')
    print(f'REVIEW_DIR={rdir}')
    print(f'FILES_COPIED={",".join(copied)}')
    return rid, rdir

def update_waiting_state(feature_id, ts, review_id, review_dir, target_type):
    """更新 feature_state.json 和 pending_owner_reviews.json"""
    fs_path = os.path.join(AUTODEV, 'runtime/feature_state.json')
    pending_path = os.path.join(AUTODEV, 'runtime/pending_owner_reviews.json')

    # feature_state
    fs = json.load(open(fs_path)) if os.path.exists(fs_path) else {}
    fs['feature_id'] = feature_id
    fs['status'] = f'waiting_owner_{target_type}_review'
    fs['updated_at'] = ts
    json.dump(fs, open(fs_path, 'w'), indent=2, ensure_ascii=False)

    # pending_owner_reviews
    pending = json.load(open(pending_path))

    # target file path
    target_file_map = {
        'plan_evalspec': 'plan_eval_spec.md',
        'final_plan': 'final_plan.md',
        'taskpool_evalspec': 'taskpool_eval_spec.md',
        'final_taskpool': 'final_taskpool.md',
    }
    target_file = os.path.join(AUTODEV, 'specs', feature_id, target_file_map.get(target_type, ''))

    pending['pending'].append({
        'review_id': review_id,
        'feature_id': feature_id,
        'target_type': target_type,
        'target_file': target_file,
        'review_package_dir': review_dir,
        'summary_file': os.path.join(review_dir, 'review_summary.md'),
        'status': 'pending',
        'test_mode': False,
        'created_at': ts,
        'resolved_at': None,
        'owner_decision': None,
        'owner_notes': None,
        '回流要求': None
    })
    json.dump(pending, open(pending_path, 'w'), indent=2, ensure_ascii=False)

    print(f'[generate_review_package] pending 记录已写入: {review_id}')
    print(f'[generate_review_package] 系统状态: waiting_owner_{target_type}_review')

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == 'gen_plan_evalspec' and len(sys.argv) >= 5:
        autodev, feature_id, ts = sys.argv[2], sys.argv[3], sys.argv[4]
        feature_dir = os.path.join(autodev, 'specs', feature_id)
        rid, rdir = gen_review_package(feature_id, 'plan_evalspec', feature_dir, ts)
        update_waiting_state(feature_id, ts, rid, rdir, 'plan_evalspec')

    elif cmd == 'gen_final_plan' and len(sys.argv) >= 5:
        autodev, feature_id, ts = sys.argv[2], sys.argv[3], sys.argv[4]
        feature_dir = sys.argv[5] if len(sys.argv) > 5 else os.path.join(autodev, 'specs', feature_id)
        rid, rdir = gen_review_package(feature_id, 'final_plan', feature_dir, ts)
        update_waiting_state(feature_id, ts, rid, rdir, 'final_plan')

    elif cmd == 'gen_taskpool_evalspec' and len(sys.argv) >= 5:
        autodev, feature_id, ts = sys.argv[2], sys.argv[3], sys.argv[4]
        feature_dir = os.path.join(autodev, 'specs', feature_id)
        rid, rdir = gen_review_package(feature_id, 'taskpool_evalspec', feature_dir, ts)
        update_waiting_state(feature_id, ts, rid, rdir, 'taskpool_evalspec')

    elif cmd == 'gen_final_taskpool' and len(sys.argv) >= 5:
        autodev, feature_id, ts = sys.argv[2], sys.argv[3], sys.argv[4]
        feature_dir = sys.argv[5] if len(sys.argv) > 5 else os.path.join(autodev, 'specs', feature_id)
        rid, rdir = gen_review_package(feature_id, 'final_taskpool', feature_dir, ts)
        update_waiting_state(feature_id, ts, rid, rdir, 'final_taskpool')

    else:
        print(__doc__)
        sys.exit(1)
