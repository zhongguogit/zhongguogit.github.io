#!/usr/bin/env bash
# 一键发版：改版本号 → 提交 → 推送 → 等线上生效 → 报状态
# 用法：export GHP_TOKEN=你的令牌
#       ./ship.sh "提交说明" game/index.html map/index.html
set -u

if [ -z "${GHP_TOKEN:-}" ]; then
  echo "先运行：export GHP_TOKEN=你的GitHub令牌"
  exit 1
fi

MSG="${1:-日常更新}"
shift || true
FILES=("$@")
if [ ${#FILES[@]} -eq 0 ]; then
  FILES=(game/index.html)
fi

REPO="zhongguogit/zhongguogit.github.io"
V="$(date +%Y%m%d%H%M)"

for f in "${FILES[@]}"; do
  if [ ! -f "$f" ]; then echo "找不到 $f"; exit 1; fi
  perl -pi -e "s/var V='[^']*'/var V='$V'/" "$f" 2>/dev/null || sed -i "s/var V='[^']*'/var V='$V'/" "$f"
done

git add "${FILES[@]}"
git -c user.name="zhongguogit" -c user.email="3923833208@qq.com" commit -m "$MSG" >/dev/null || echo "（没有新改动，只重打版本）"
git push "https://$GHP_TOKEN@github.com/$REPO.git" main || { echo "推送失败，检查令牌和网络"; exit 1; }
echo "已推送，版本 $V，等线上生效…"

for i in $(seq 1 15); do
  sleep 8
  ok=1
  for f in "${FILES[@]}"; do
    dir="$(dirname "$f")"
    [ "$dir" = "." ] && url="https://zhongguogit.github.io/$f?z=$V" || url="https://zhongguogit.github.io/$dir/?z=$V"
    code="$(curl -s -o /dev/null -w '%{http_code}' "$url")"
    [ "$code" = "200" ] || ok=0
  done
  if [ "$ok" = "1" ]; then
    echo "上线完成：版本 $V"
    for f in "${FILES[@]}"; do
      dir="$(dirname "$f")"
      [ "$dir" = "." ] && echo "  https://zhongguogit.github.io/$f" || echo "  https://zhongguogit.github.io/$dir/"
    done
    exit 0
  fi
  echo "  第 $i 次检查，还在构建…"
done

echo "已推送，但 2 分钟内线上没刷新，稍后自己再刷一次。"
exit 0
