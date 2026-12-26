#!/data/data/com.termux/files/usr/bin/bash
# zy_long.sh 智影长视频装配器 v0（全部串现成件）
# 用法: bash ~/vidwork/zy_long.sh "文生视频开场提示词"
# 前提: 模板视频在 ~/storage/shared/video/src/，客户参考照在 ~/storage/shared/video/in/faces/
# 依赖: run_swap.sh(11-29定版) + zhipu_t2v.py(云引擎) + ffmpeg(拼接) —— 零新安装
set -e
V="$HOME/storage/shared/video"
OUT="$V/out"
TS=$(date +%m%d_%H%M)
mkdir -p "$OUT"

if [ -z "${ZP_TOKEN:-}" ]; then
  echo "缺 ZP_TOKEN：先执行 export ZP_TOKEN=你的智谱密钥"; exit 1
fi

echo "[1/4] 换脸动作段（src→抽帧→逐帧换脸→合成，11-29定版流程）"
bash ~/vidwork/run_swap.sh
ACT=$(ls -t "$OUT"/成品_*.mp4 2>/dev/null | head -1)
[ -z "$ACT" ] && ACT=$(ls -t "$OUT"/*.mp4 | grep -v 长片 | grep -v zp_ | head -1)
echo "  动作段: $ACT"

echo "[2/4] 文生视频镜头（云引擎约60秒）"
python3 ~/vidwork/zhipu_t2v.py "${1:-金发女特工在蓝黑色背景前举枪瞄准镜头，电影感灯光}" "$OUT"
GEN=$(ls -t "$OUT"/zp_*.mp4 | head -1)
echo "  生成段: $GEN"

echo "[3/4] 统一规格（720x1280 竖屏 25fps，不足补黑边）"
N1="$OUT/n_act.mp4"; N2="$OUT/n_gen.mp4"
ffmpeg -y -loglevel error -i "$ACT" -vf "scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=25,format=yuv420p" -an "$N1"
ffmpeg -y -loglevel error -i "$GEN" -vf "scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=25,format=yuv420p" -an "$N2"

echo "[4/4] 拼接出厂（开场=文生视频 → 主体=换脸动作段）"
printf "file '%s'\nfile '%s'\n" "$N2" "$N1" > "$OUT/list.txt"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$OUT/list.txt" -c copy "$OUT/长片_$TS.mp4"
cp "$OUT/长片_$TS.mp4" /sdcard/Movies/ 2>/dev/null || cp "$OUT/长片_$TS.mp4" "$HOME/storage/movies/" 2>/dev/null || true
echo "[出厂] 长片_$TS.mp4 —— 相册/Movies 可见：开场是文生视频镜头，主体是你的脸演模板动作"
