#!/usr/bin/env bash
# 一条命令跑完整条链路：原片 → 5 秒片段 → 文本 → 分镜 → 图 → 配音 → 成片
# 用法: flow.sh <原片> [起始秒=0] [时长秒=5]
set -e
SRC="$1"
START="${2:-0}"
DUR="${3:-5}"
HERE="$(cd "$(dirname "$0")" && pwd)"
BASE="${VIDFLOW_BASE:-$HOME/vidwork/flow}"
PY="${VIDFLOW_PY:-$HOME/comfyui/venv/bin/python}"
[ -x "$PY" ] || PY="$(command -v python3)"

echo "========== 1/6 抓片段 =========="
bash "$HERE/s1_cut.sh" "$SRC" "$START" "$DUR" "$BASE"

echo "========== 2/6 语音转文本 =========="
if ! bash "$HERE/s2_asr.sh" "$BASE"; then
  echo "[flow] 转文本没成功。可以手工把文本写进 $BASE/transcript.txt 后重跑："
  echo "  VIDFLOW_SKIP_ASR=1 bash $HERE/flow.sh \"$SRC\" $START $DUR"
  [ "${VIDFLOW_SKIP_ASR:-0}" = "1" ] || exit 2
fi

echo "========== 3/6 改写分镜 =========="
"$PY" "$HERE/s3_rewrite.py" "$BASE"

echo "========== 4/6 逐镜出图（最慢，勿中断） =========="
"$PY" "$HERE/s4_render.py" "$BASE"

echo "========== 5/6 配音 =========="
"$PY" "$HERE/s5_voice.py" "$BASE"

echo "========== 6/6 合成 =========="
"$PY" "$HERE/s6_assemble.py" "$BASE"

echo
echo "[flow] 全部完成：$BASE/out.mp4  （脚本 $BASE/script.json）"
