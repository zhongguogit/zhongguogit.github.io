#!/usr/bin/env bash
# 智影记录发布器：分类 -> 推送 -> 逐文件校验线上指纹。
# 用法：ZY_PAT=xxx bash /workspace/publish.sh "本次改动说明"
# 源文件只有 /workspace/log.txt（条目格式 @日期|分类|状态|标题）与 /workspace/status.txt。
set -euo pipefail
R=/workspace/.pages3
[ -z "${ZY_PAT:-}" ] && { echo "缺 ZY_PAT（只从环境变量读，不写进文件）"; exit 1; }

python3 /workspace/zylog.py
cp /workspace/status.txt "$R/zy/status.txt"
cp /workspace/log.txt "$R/zy/log.txt"
cp /workspace/zylog.py "$R/zy/zylog.py"
cp /workspace/publish.sh "$R/zy/publish.sh"
cp /workspace/guide.txt "$R/zy/guide.txt"; cp /workspace/dispatch.txt "$R/zy/dispatch.txt"; cp /workspace/boot.txt "$R/zy/boot.txt"; cp /workspace/open.txt "$R/zy/open.txt"; cp /workspace/AGENTS.md "$R/AGENTS.md"
cp /workspace/constitution.txt "$R/zy/constitution.txt"
cp /workspace/map.txt "$R/zy/map.txt"
cp /workspace/repair.txt "$R/zy/repair.txt"
cp /workspace/partners.txt "$R/zy/partners.txt"
cd "$R"
git add AGENTS.md zy/status.txt zy/changelog.txt zy/todo.txt zy/log_*.txt zy/zy_note.sh zy/boot.txt zy/log.txt zy/zylog.py zy/publish.sh zy/guide.txt zy/constitution.txt zy/app.html zy/docs/*.txt zy/map.txt zy/repair.txt zy/partners.txt zy/dispatch.txt zy/open.txt
if git diff --cached --quiet; then
  echo "无内容变化"
else
  git -c user.name=zy -c user.email=zy@local commit -m "${1:-更新记录}" -q
fi
git push "https://x-access-token:${ZY_PAT}@github.com/zhongguogit/zhongguogit.github.io.git" main

for f in status.txt changelog.txt todo.txt; do
  ok=0
  for i in 1 2 3 4 5 6 7 8; do
    sleep 10
    a=$(curl -s "https://zhongguogit.github.io/zy/$f?v=$RANDOM" | sha256sum | cut -c1-16)
    b=$(sha256sum "$R/zy/$f" | cut -c1-16)
    if [ "$a" = "$b" ]; then echo "$f 线上已同步 $a"; ok=1; break; fi
  done
  [ "$ok" = "1" ] || { echo "$f 80秒未同步，Pages 部署可能失败，需重试"; exit 1; }
done
echo "发布完成并已验证"
