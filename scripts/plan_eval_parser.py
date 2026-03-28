#!/usr/bin/env python3
"""
plan_eval_parser.py — 解析方案评估 LLM 输出，生成轮次报告，更新 runtime 状态
"""
import sys, os, json, re

FEATURE_ID = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('FEATURE_ID', '')
ROUND = sys.argv[2] if len(sys.argv) > 2 else os.environ.get('ROUND', '1')
TS = sys.argv[3] if len(sys.argv) > 3 else os.environ.get('TS', '')
FEATURE_DIR = sys.argv[4] if len(sys.argv) > 4 else os.environ.get('FEATURE_DIR', '')
WORKSPACE = sys.argv[5] if len(sys.argv) > 5 else os.environ.get('WORKSPACE', '/Users/mima1234/.openclaw/workspace')

result_file = '/tmp/plan_eval_result_{}_r{}.json'.format(FEATURE_ID, ROUND)
report_dir = os.path.join(FEATURE_DIR, 'plan_rounds')
os.makedirs(report_dir, exist_ok=True)
report_path = os.path.join(report_dir, 'round-{:02d}.md'.format(int(ROUND)))

with open(result_file) as f:
    raw = f.read().strip()

# Extract JSON from markdown code block (handle <think>...</think> CoT markers)
if '```json' in raw:
    parts = re.split(r'```json', raw, maxsplit=1)
    if len(parts) > 1:
        raw = parts[1]
        parts2 = re.split(r'```', raw, maxsplit=1)
        if len(parts2) > 0:
            raw = parts2[0]
elif '```' in raw:
    parts = re.split(r'```', raw, maxsplit=1)
    if len(parts) > 1:
        raw = parts[1]
        nl_pos = raw.find('\n')
        if nl_pos >= 0:
            raw = raw[nl_pos+1:]

try:
    eval_data = json.loads(raw)
except Exception as e:
    eval_data = {
        "eval_result": "partial",
        "issues": [],
        "summary": {"total": 0, "critical": 0, "major": 0, "minor": 0},
        "evaluator_notes": "JSON解析失败: " + str(e)[:100]
    }

eval_result = str(eval_data.get('eval_result', 'partial'))

# Normalize issues from all possible sources
raw_issues = []
raw_issues.extend(eval_data.get('issues', []) or [])
raw_issues.extend(eval_data.get('critical_issues', []) or [])
raw_issues.extend(eval_data.get('major_issues', []) or [])
raw_issues.extend(eval_data.get('minor_issues', []) or [])

issues = []
for item in raw_issues:
    if isinstance(item, str):
        parts = item.split(':', 1)
        issue_id = parts[0].strip()
        desc = parts[1].strip() if len(parts) > 1 else item
        if issue_id.upper().startswith('CRIT') or issue_id.upper().startswith('CR-') or issue_id.upper().startswith('HF-'):
            severity = 'critical'
        elif issue_id.upper().startswith('MAJ') or issue_id.upper().startswith('MJ-'):
            severity = 'major'
        elif issue_id.upper().startswith('MIN'):
            severity = 'minor'
        else:
            severity = 'minor'
        issues.append({'issue_id': issue_id, 'severity': severity, 'description': desc})
    elif isinstance(item, dict):
        issues.append(item)

# Normalize summary
summary_raw = eval_data.get('summary', {})
if isinstance(summary_raw, str):
    summary = {
        "total": len(issues),
        "critical": eval_data.get('critical', len([i for i in issues if i.get('severity') == 'critical'])),
        "major": eval_data.get('major', len([i for i in issues if i.get('severity') == 'major'])),
        "minor": eval_data.get('minor', len([i for i in issues if i.get('severity') == 'minor'])),
    }
    summary_str = summary_raw
elif isinstance(summary_raw, dict):
    summary = {
        "total": summary_raw.get('total', len(issues)),
        "critical": summary_raw.get('critical', len([i for i in issues if i.get('severity') == 'critical'])),
        "major": summary_raw.get('major', len([i for i in issues if i.get('severity') == 'major'])),
        "minor": summary_raw.get('minor', len([i for i in issues if i.get('severity') == 'minor'])),
    }
    summary_str = json.dumps(summary_raw)
else:
    summary = {"total": len(issues), "critical": 0, "major": 0, "minor": 0}
    summary_str = "{}"

# Fall back to top-level counts if issues don't match
if summary['critical'] == 0 and eval_data.get('critical'):
    summary['critical'] = eval_data.get('critical')
if summary['major'] == 0 and eval_data.get('major'):
    summary['major'] = eval_data.get('major')
if summary['minor'] == 0 and eval_data.get('minor'):
    summary['minor'] = eval_data.get('minor')
summary['total'] = len(issues)

notes = str(eval_data.get('evaluator_notes', summary_str))
round_no = int(ROUND)
hard_fails = eval_data.get('hard_fail_triggered', []) or []

report = """# 第{round_no}轮方案评估记录

**feature_id**：{feature_id}
**评估时间**：{ts}
**评估者**：Plan Evaluator（MiniMax-M2.7-Highspeed AI）
**轮次类型**：{round_type}

---

## 评估摘要

- 评估结果：**{eval_result_upper}**
- 发现问题数：{issue_count}（critical: {critical}, major: {major}, minor: {minor}）
{hf_line}

---

## 问题清单

### Critical
""".format(
    round_no=round_no,
    feature_id=FEATURE_ID,
    ts=TS,
    round_type='终审轮 9' if round_no == 9 else '普通评估轮 ' + str(round_no),
    eval_result_upper=eval_result.upper(),
    eval_result=eval_result,
    issue_count=len(issues),
    critical=summary['critical'],
    major=summary['major'],
    minor=summary['minor'],
    hf_line="- Hard Fail 触发：" + ", ".join(hard_fails) if hard_fails else ""
)

for issue in [i for i in issues if i.get('severity') == 'critical']:
    report += "1. **[" + issue.get('issue_id', 'C?') + "]** " + issue.get('description', '') + "\n"

report += """
### Major
"""
for issue in [i for i in issues if i.get('severity') == 'major']:
    report += "1. **[" + issue.get('issue_id', 'M?') + "]** " + issue.get('description', '') + "\n"

report += """
### Minor
"""
for issue in [i for i in issues if i.get('severity') == 'minor']:
    report += "1. **[" + issue.get('issue_id', 'S?') + "]** " + issue.get('description', '') + "\n"

report += """

## 评估详情

""" + notes + """

---

## 下一步

"""
if eval_result == 'pass':
    report += "- 评估通过：进入第" + str(round_no+1) + "轮或终审\n"
elif eval_result == 'partial':
    report += "- 评估部分通过：生成器需修复 major 问题后进入第" + str(round_no+1) + "轮\n"
else:
    report += "- 评估未通过：生成器需修复 critical/major 问题后进入第" + str(round_no+1) + "轮\n"

with open(report_path, 'w') as f:
    f.write(report)

# Update runtime state
fs_path = os.path.join(WORKSPACE, '.autodev/runtime/feature_state.json')
cfg_path = os.path.join(WORKSPACE, '.autodev/runtime/plan_eval_config.json')
ledger_path = os.path.join(WORKSPACE, '.autodev/runtime/plan_issue_ledger.json')

def update_json(path, updater):
    if os.path.exists(path):
        with open(path) as f:
            data = json.load(f)
    else:
        data = {}
    updater(data)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

update_json(fs_path, lambda d: d.update({
    'feature_id': FEATURE_ID,
    'status': 'plan_eval_round_' + str(round_no),
    'plan_round': round_no,
    'updated_at': TS
}))

update_json(cfg_path, lambda d: d.update({
    'feature_id': FEATURE_ID,
    'current_round': round_no,
    'status': 'evaluating',
    'last_updated': TS,
    'round_history': d.get('round_history', []) + [{
        'round': round_no,
        'issues_count': len(issues),
        'rewritten': eval_result != 'pass',
        'approved': eval_result == 'pass',
        'timestamp': TS,
        'eval_result': eval_result,
        'hard_fail_triggered': hard_fails,
        'report_path': report_path
    }]
}))

update_json(ledger_path, lambda d: d.update({
    'feature_id': FEATURE_ID,
    'round': round_no,
    'issues': d.get('issues', []) + issues,
    'summary': {
        'total': len(d.get('issues', []) + issues),
        'open': len(d.get('issues', []) + issues),
        'resolved': 0,
        'critical': summary['critical'],
        'major': summary['major'],
        'minor': summary['minor']
    },
    'last_updated': TS
}))

print("REPORT_PATH=" + report_path)
print("EVAL_RESULT=" + eval_result)
print("ISSUE_COUNT=" + str(len(issues)))
print("HARD_FAIL=" + ','.join(hard_fails) if hard_fails else "HARD_FAIL=none")
print("runtime_updated")
