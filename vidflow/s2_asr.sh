#!/usr/bin/env bash
# 第2步：语音转文本（whisper.cpp，本地跑）
# 用法: s2_asr.sh [工作目录=~/vidwork/flow]
set -e
BASE="${1:-$HOME/vidwork/flow}"
WAV="$BASE/a.wav"
OUT="$BASE/transcript"

BIN=""
for c in \
  "$HOME/whisper.cpp/build/bin/whisper-cli" \
  "$HOME/whisper.cpp/build/bin/main" \
  "$HOME/whisper.cpp/main"; do
  [ -x "$c" ] && BIN="$c" && break
done

MODEL="${WHISPER_MODEL:-$HOME/whisper.cpp/models/ggml-base.bin}"

if [ ! -f "$WAV" ]; then echo "[s2] 没有音频，先跑 s1"; exit 1; fi
if [ -z "$BIN" ]; then
  echo "[s2] 没找到 whisper.cpp，先编译："
  echo "  pkg install cmake git -y"
  echo "  git clone --depth 1 https://github.com/ggerganov/whisper.cpp ~/whisper.cpp"
  echo "  cd ~/whisper.cpp && cmake -B build && cmake --build build -j4"
  exit 2
fi
if [ ! -f "$MODEL" ]; then
  echo "[s2] 没有模型，先下载："
  echo "  bash ~/whisper.cpp/models/download-ggml-model.sh base"
  exit 2
fi

"$BIN" -m "$MODEL" -f "$WAV" -l zh -osrt -otxt -of "$OUT" --no-prints >/dev/null 2>&1 || \
"$BIN" -m "$MODEL" -f "$WAV" -l zh -osrt -otxt -of "$OUT" >/dev/null 2>&1

[ -s "$OUT.txt" ] || { echo "[s2] 识别失败，没有产出文本"; exit 3; }
echo "[s2] ok  字幕=$OUT.srt  文本=$OUT.txt"
