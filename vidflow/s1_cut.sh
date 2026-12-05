#!/usr/bin/env bash
# 第1步：抓片段 → 抽音频 → 抽帧
# 用法: s1_cut.sh <原片> [起始秒=0] [时长秒=5] [输出目录=~/vidwork/flow]
set -e
SRC="$1"
START="${2:-0}"
DUR="${3:-5}"
OUT="${4:-$HOME/vidwork/flow}"
FPS="${VIDFLOW_FPS:-6}"

[ -f "$SRC" ] || { echo "[s1] 原片不存在: $SRC"; exit 1; }
mkdir -p "$OUT/frames"

ffmpeg -y -ss "$START" -t "$DUR" -i "$SRC" \
  -c:v libx264 -crf 26 -preset veryfast -pix_fmt yuv420p \
  -c:a aac -b:a 96k "$OUT/in.mp4" >/dev/null 2>&1

ffmpeg -y -i "$OUT/in.mp4" -vn -ar 16000 -ac 1 -c:a pcm_s16le "$OUT/a.wav" >/dev/null 2>&1

ffmpeg -y -i "$OUT/in.mp4" -vf "fps=$FPS" -q:v 3 "$OUT/frames/%03d.jpg" >/dev/null 2>&1

N=$(ls "$OUT/frames" 2>/dev/null | wc -l | tr -d ' ')
echo "[s1] ok  片段=$OUT/in.mp4  音频=$OUT/a.wav  帧=$N 张"
