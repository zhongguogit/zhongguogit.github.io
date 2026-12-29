#!/usr/bin/env bash
# 智影提交闸门：改东西必须先写记录。
# 安装：bash zy/zy_gate.sh install
# 卸载：rm .git/hooks/pre-commit
set -uo pipefail

SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ "${1:-}" = "install" ]; then
  ROOT="$(cd "$SELF_DIR/.." && pwd)"
  mkdir -p "$ROOT/.git/hooks"
  cat > "$ROOT/.git/hooks/pre-commit" <<EOF
#!/usr/bin/env bash
exec bash "$SELF_DIR/zy_gate.sh" check
EOF
  chmod +x "$ROOT/.git/hooks/pre-commit"
  echo "已安装闸门：$ROOT/.git/hooks/pre-commit"
  exit 0
fi

[ "${1:-}" = "check" ] || { echo "用法：bash zy/zy_gate.sh install | check"; exit 0; }

root="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0
cd "$root" || exit 0

staged="$(git diff --cached --name-only)"
[ -z "$staged" ] && exit 0

# 只关心 zy/ 下的内容改动（记录类文件与图片除外）
risky="$(printf '%s\n' "$staged" \
  | grep -E '^zy/' \
  | grep -vE '^zy/(log\.txt|changelog\.txt|status\.txt|todo\.txt|log_[a-z]+\.txt)$' \
  | grep -viE '\.(png|jpg|jpeg|webp|gif|ico)$' || true)"

[ -z "$risky" ] && exit 0

# 允许的例外：log.txt 本身在本次提交里
if printf '%s\n' "$staged" | grep -qx 'zy/log.txt'; then
  exit 0
fi

echo ""
echo "✗ 提交被拦下：改了内容，但没有先写记录。"
echo ""
echo "  本次涉及："
printf '%s\n' "$risky" | sed 's/^/    /'
echo ""
echo "  规则（宪法第三条 + 第十一条）：任何改动必须先追加 zy/log.txt，"
echo "  格式：@日期|分类|状态|标题  （分类 page/worker/backend/tool/decision/fault）"
echo ""
echo "  照做即可放行："
echo "    cat >> zy/log.txt <<'EOF'"
echo "    @$(date +%Y-%m-%d)|tool|done|本次改了什么"
echo "    正文：为什么改、改成什么、影响范围"
echo "    EOF"
echo "    git add zy/log.txt && git commit ..."
echo ""
exit 1
