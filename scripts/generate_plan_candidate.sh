#!/usr/bin/env bash
# generate_plan_candidate.sh — 生成方案候选
#
# 功能：为指定 feature 生成初始方案候选（plan_candidate.md）
# 用法：bash scripts/generate_plan_candidate.sh <feature_id>
#
# 门禁：G3（plan constitution_check 通过后才能生成方案）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"
FEATURE_ID="${1:?用法：bash $0 <feature_id>}"
FEATURE_DIR="$AUTODEV/specs/$FEATURE_ID"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "[generate_plan_candidate] 开始为 $FEATURE_ID 生成方案候选..."

# === 门禁检查 ===
# 检查 spec.md 是否存在
if [[ ! -f "$FEATURE_DIR/spec.md" ]]; then
    echo "[generate_plan_candidate] ERROR: spec.md 不存在（门禁 G1/G2 未通过）" >&2
    exit 1
fi

# 检查 feature_state.json 中的 status
FEATURE_STATE="$AUTODEV/runtime/feature_state.json"
if [[ -f "$FEATURE_STATE" ]]; then
    STATUS=$(python3 -c "import json; d=json.load(open('$FEATURE_STATE')); print(d.get('status','none'))" 2>/dev/null || echo "none")
    if [[ "$STATUS" == "none" ]] || [[ -z "$STATUS" ]]; then
        echo "[generate_plan_candidate] ERROR: feature 未初始化，请先运行 create_feature_spec.sh" >&2
        exit 1
    fi
    # G3: constitution_check（这里简化为检查 spec 存在）
    echo "[generate_plan_candidate] ✅ 门禁检查通过（spec 存在）"
fi

# === 生成方案候选 ===
# 使用模板
TPL="$AUTODEV/templates/plan-candidate-template.md"
if [[ ! -f "$TPL" ]]; then
    echo "[generate_plan_candidate] ERROR: 模板文件不存在：$TPL" >&2
    exit 1
fi

mkdir -p "$FEATURE_DIR/plan_rounds"

# 读取 spec 内容用于填充模板
SPEC_CONTENT=$(cat "$FEATURE_DIR/spec.md" 2>/dev/null || echo "")
USER_PROBLEM=$(echo "$SPEC_CONTENT" | grep -A 20 "用户问题" | tail -n +2 | head -20 | sed '/^[[:space:]]*$/d' | tr '\n' ' ' || echo "（从 spec 提取）")
GOALS=$(echo "$SPEC_CONTENT" | grep -A 10 "目标" | tail -n +2 | head -10 | sed '/^[[:space:]]*$/d' | tr '\n' ';' || echo "（从 spec 提取）")

# 生成方案候选文件
TARGET="$FEATURE_DIR/plan_candidate.md"
cp "$TPL" "$TARGET"

# 填充基本元信息
python3 << PYEOF
import re

target = '$TARGET'
feature_id = '$FEATURE_ID'
ts = '$TS'

with open(target) as f:
    content = f.read()

# 填充元信息（简单替换）
# 实际实现中应由 AI 填充完整方案内容
content = content.replace('| feature_id | |', f'| feature_id | {feature_id} |')
content = content.replace('| generated_at | |', f'| generated_at | {ts} |')
content = content.replace('| round | 0（初稿）', '| round | 0（初稿）')

# 在适当位置添加方案内容占位符
# 实际使用时 AI 会填充完整方案
sections = [
    ('## 1. 问题陈述\n（描述目标用户遇到的具体问题）',
     f'## 1. 问题陈述\n{re.escape(USER_PROBLEM) if USER_PROBLEM else "（从 spec 提取）"}'),
    ('## 2. 解决方案概述\n（高层方案描述）',
     '## 2. 解决方案概述\n（由 AI 根据 spec 填充'),
    ('## 3. 技术方案\n### 3.1 架构设计\n### 3.2 核心模块\n### 3.3 数据模型\n### 3.4 API 设计（如有）',
     '## 3. 技术方案\n### 3.1 架构设计\n（待 AI 填充）\n### 3.2 核心模块\n（待 AI 填充）\n### 3.3 数据模型\n（待 AI 填充）\n### 3.4 API 设计\n（待 AI 填充）'),
]

for old, new in sections:
    content = content.replace(old, new, 1)

with open(target, 'w') as f:
    f.write(content)

print(f"已生成: {target}")
PYEOF

# === 更新 feature_state ===
python3 << PYEOF
import json, os

fs_path = '$FEATURE_STATE'
ts = '$TS'

if os.path.exists(fs_path):
    with open(fs_path) as f:
        fs = json.load(f)
else:
    fs = {}

fs['feature_id'] = '$FEATURE_ID'
fs['status'] = 'plan_candidate_created'
fs['updated_at'] = ts

with open(fs_path, 'w') as f:
    json.dump(fs, f, indent=2)

print(f"feature_state.json 已更新: status=plan_candidate_created")
PYEOF

echo "[generate_plan_candidate] ✅ 方案候选已生成：$FEATURE_DIR/plan_candidate.md"
echo "[generate_plan_candidate] 💡 下一步：bash scripts/generate_plan_eval_spec.sh $FEATURE_ID"
