#!/data/data/com.termux/files/usr/bin/bash
# 智影 worker 看门狗：掉了自动拉起，日志留痕
# 用法：nohup bash ~/vidwork/watchdog.sh >/dev/null 2>&1 &
BASE="https://37narhmesgpa26p6gu.traesite.cn"
LOG="$HOME/vidwork/worker.log"
WD="$HOME/vidwork/watchdog.log"
LOCK="$HOME/vidwork/.wd.lock"

# 单实例：已有看门狗在跑就退出
if [ -f "$LOCK" ]; then
  OLD=$(cat "$LOCK" 2>/dev/null)
  if [ -n "$OLD" ] && kill -0 "$OLD" 2>/dev/null; then
    echo "$(date '+%F %T') 已有看门狗在跑 pid=$OLD，退出" >> "$WD"
    exit 0
  fi
fi
echo $$ > "$LOCK"
echo "$(date '+%F %T') 看门狗启动 pid=$$" >> "$WD"

termux-wake-lock 2>/dev/null

while true; do
  N=$(pgrep -c -f "agent.py" 2>/dev/null)
  [ -z "$N" ] && N=0
  if [ "$N" -eq 0 ]; then
    echo "$(date '+%F %T') worker 不在，拉起" >> "$WD"
    cd "$HOME/vidwork" || exit 1
    nohup python3 -u agent.py --base "$BASE" >> "$LOG" 2>&1 &
    sleep 6
    echo "$(date '+%F %T') 拉起后进程数=$(pgrep -c -f agent.py)" >> "$WD"
  elif [ "$N" -gt 1 ]; then
    echo "$(date '+%F %T') 警告：进程数=$N，可能存在重复，请人工确认" >> "$WD"
  fi
  sleep 45
done
