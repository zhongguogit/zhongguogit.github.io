#!/bin/bash
# 一键启动：先起 ComfyUI，再起 worker
cd ~/zhongguogit.github.io && git pull -q
cp zy/agent.py ~/vidwork/agent.py 2>/dev/null
cp zy/start.sh ~/vidwork/start.sh 2>/dev/null
chmod +x ~/vidwork/start.sh ~/vidwork/agent.py

# 先查 ComfyUI
if ! curl -s --max-time 3 http://127.0.0.1:8188/system_stats >/dev/null 2>&1; then
  echo "ComfyUI 未运行，启动中..."
  bash ~/vidwork/start.sh
else
  echo "ComfyUI 已就绪"
fi

# 停掉旧 worker
pkill -f "[p]ython.*agent.py" 2>/dev/null; sleep 1

# 起新 worker
cd ~/vidwork || exit 1
BASE="https://37narhmsesgpa26p6gu.traesite.cn"
nohup python3 -u agent.py --base "$BASE" > ~/vidwork/agent.log 2>&1 &
PID=$!
echo "worker 已启动 PID=$PID"
sleep 2
ps aux | grep "[a]gent.py"
