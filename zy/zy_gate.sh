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
  # 时序校验：欠条必须在上一个提交里已经存在，不许事后补账
  prev_log="$(git show HEAD:zy/log.txt 2>/dev/null || true)"
  today="@$(date +%Y-%m-%d)"
  # 注意：这里不能用 printf | grep -q。pipefail 下 grep -q 提前退出会让 printf 收到
  # SIGPIPE（141），整条管道被判成失败，正常的欠条会被误判成「事后补账」。
  if grep -qF -- "$today" <<< "$prev_log" || grep -qF -- '|todo|' <<< "$prev_log"; then
    exit 0
  fi
  echo ""
  echo "✗ 提交被拦下：记录是事后补的，顺序不对。"
  echo ""
  echo "  宪法第三条要求：先写欠条并单独提交，再改内容。"
  echo "  上一个提交里的 zy/log.txt 既没有 $today 条目，也没有任何 |todo| 欠条。"
  echo ""
  echo "  照做即可放行："
  echo "    1) 先写欠条："
  echo "       cat >> zy/log.txt <<'EOF2'"
  echo "       @$(date +%Y-%m-%d)|tool|todo|这次要改什么"
  echo "       起因/改法/验收"
  echo "       EOF2"
  echo "    2) 单独提交欠条：git add zy/log.txt && git commit -m '欠条：xxx'"
  echo "    3) 再改内容、把欠条状态改成 done，然后提交"
  echo ""
  exit 1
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
