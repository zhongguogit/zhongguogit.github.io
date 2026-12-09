#!/bin/bash
# 智影 · ComfyUI 本地启动
# 必须离线、CPU 模式，Termux 手机环境
cd ~/comfyui/ComfyUI || exit 1
pkill -f "python main.py" 2>/dev/null
nohup env \
  OMP_NUM_THREADS=1 \
  MKL_NUM_THREADS=1 \
  OPENBLAS_NUM_THREADS=1 \
  HF_HUB_OFFLINE=1 \
  TRANSFORMERS_OFFLINE=1 \
  ~/comfyui/venv/bin/python main.py \
  --cpu --disable-smart-memory --listen 127.0.0.1 \
  > ~/vidwork/server_log.txt 2>&1 &
echo "ComfyUI 启动中，PID=$!"
sleep 2
