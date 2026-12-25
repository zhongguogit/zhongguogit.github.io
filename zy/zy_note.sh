#!/data/data/com.termux/files/usr/bin/bash
# 智影记录工具（手机端，无密钥）
# 用法：
#   bash ~/vidwork/zy_note.sh pull    拉回最新状态与改动记录到 Download
#   bash ~/vidwork/zy_note.sh show    只看「下一步」
#   bash ~/vidwork/zy_note.sh check   比对本地与线上是否一致
B=https://zhongguogit.github.io/zy
D="$HOME/storage/downloads"
mkdir -p "$D"

case "${1:-show}" in
  pull)
    curl -fL "$B/status.txt?v=$(date +%s)" -o "$D/status.txt" || exit 1
    curl -fL "$B/changelog.txt?v=$(date +%s)" -o "$D/改动记录.txt" || exit 1
    ls -l "$D/status.txt" "$D/改动记录.txt"
    ;;
  show)
    curl -s "$B/status.txt?v=$(date +%s)" | sed -n '/【下一步/,/【纪律/p'
    ;;
  check)
    for pair in "status.txt:status.txt" "changelog.txt:改动记录.txt"; do
      remote="${pair%%:*}"; local="${pair##*:}"
      a=$(curl -s "$B/$remote?v=$(date +%s)" | sha256sum | cut -c1-16)
      if [ -f "$D/$local" ]; then
        b=$(sha256sum "$D/$local" | cut -c1-16)
      else
        b="本地不存在"
      fi
      if [ "$a" = "$b" ]; then
        echo "$local 一致 $a"
      else
        echo "$local 不一致 线上=$a 本地=$b（跑 pull 更新）"
      fi
    done
    ;;
  todo)
    curl -s "$B/todo.txt?v=$(date +%s)"
    ;;
  page|worker|backend|tool)
    curl -s "$B/log_$1.txt?v=$(date +%s)"
    ;;
  boot)
    curl -s "$B/boot.txt?v=$(date +%s)"
    ;;
  *)
    echo "用法: pull | show | check | boot | todo | page | worker | backend | tool"
    ;;
esac
