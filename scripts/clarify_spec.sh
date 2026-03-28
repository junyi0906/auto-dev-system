#!/usr/bin/env bash
# clarify_spec.sh — 澄清 open_questions
#
# 功能：检查 spec.md 的 open_questions，输出澄清结果
# 用法：bash scripts/clarify_spec.sh <feature_id>
set -euo pipefail

# ===== 路径配置 =====
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="$(cd "$SCRIPT_DIR/.." && pwd)"
AUTODEV="$WORKSPACE/.autodev"

FEATURE_ID="${1:-}"
SPEC_DIR="$AUTODEV/specs/$FEATURE_ID"
SPEC="$SPEC_DIR/spec.md"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

if [[ -z "$FEATURE_ID" ]]; then
    echo "[clarify_spec] ERROR: 必须提供 feature_id" >&2
    exit 1
fi

if [[ ! -f "$SPEC" ]]; then
    echo "[clarify_spec] ERROR: spec.md 不存在：$SPEC" >&2
    exit 1
fi

echo "[clarify_spec] 检查 feature：$FEATURE_ID"
echo ""

# 提取 open_questions
OPEN_QS=$(python3 -c "
import re, sys

try:
    with open('$SPEC') as f:
        content = f.read()
except Exception as e:
    print(f'ERROR:{e}')
    sys.exit(0)

# 找 open_questions 部分
match = re.search(r'## open_questions\s*\n(.*?)(?=\n## |\n---|\Z)', content, re.DOTALL | re.IGNORECASE)
if not match:
    print('NONE')
    sys.exit(0)

section = match.group(1)
# 找所有 - [ ] 或 - [ ] xxx 或 * xxx 格式的问题
questions = re.findall(r'^\s*[-*]\s*\[?\s*\]\s*[-:]?\s*(.+)$', section, re.MULTILINE)
for q in questions:
    q = q.strip()
    if q:
        print(q)
" 2>&1 || echo "ERROR")

if [[ "$OPEN_QS" == "NONE" ]]; then
    echo "[clarify_spec] ✅ 无 open_questions，或 section 不存在"
    exit 0
fi

if [[ "$OPEN_QS" == "ERROR" ]]; then
    echo "[clarify_spec] ERROR: 读取 spec.md 失败" >&2
    exit 1
fi

echo "[clarify_spec] 发现 ${#OPEN_QS} 个 open_questions："
echo "$OPEN_QS" | nl -w2 -s'. '
echo ""
echo "[clarify_spec] 💡 请人工回答上述问题，然后："
echo "   1. 更新 spec.md 中的 open_questions"
echo "   2. 更新 checklist.md"
echo "   3. 运行 bash scripts/check_spec.sh $FEATURE_ID"
