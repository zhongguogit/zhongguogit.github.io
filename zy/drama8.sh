#!/data/data/com.termux/files/usr/bin/bash
# 一键短剧 v8 —— 一句话 -> GLM拆分镜+旁白 -> 逐镜云生成 -> Edge-TTS配音+字幕 -> 拼接出厂
# 用法: ZP_TOKEN=xxx bash zy_drama.sh "一句话故事"
T="${ZP_TOKEN:-}"
[ -z "$T" ] && { echo "缺 ZP_TOKEN（export ZP_TOKEN=xxx 后再跑）"; exit 1; }
P="$1"
[ -z "$P" ] && { echo "用法: ZP_TOKEN=xxx bash zy_drama.sh \"一句话故事\""; exit 1; }
command -v ffmpeg >/dev/null || { echo "缺 ffmpeg（pkg install ffmpeg）"; exit 1; }
# 云出片按条计费（约 10 元/条），默认关闭，避免扣成负数
[ "${ZY_ALLOW_PAID:-0}" = "1" ] || { echo "付费云出片已关闭（单条约 10 元）。确需启用：export ZY_ALLOW_PAID=1"; exit 1; }
W="$HOME/vidwork/drama_$(date +%m%d_%H%M)"
mkdir -p "$W"

echo "[1/4] GLM 拆分镜+旁白..."
python3 - "$P" <<'PY' > "$W/req.json"
import json,sys
sys_p='你是短剧分镜师。把用户的话拆成4-6个镜头。只输出JSON对象：{"镜头":["画面描述，给AI画图用，含镜头运动与光影"],"旁白":["每镜一句解说词，口语化，15字以内，与画面同序"]}。镜头与旁白数量一致。'
print(json.dumps({"model":"glm-4-flash","messages":[{"role":"system","content":sys_p},{"role":"user","content":sys.argv[1]}]},ensure_ascii=False))
PY
curl -s --max-time 60 https://open.bigmodel.cn/api/paas/v4/chat/completions \
  -H "Authorization: Bearer $T" -H "Content-Type: application/json" \
  -d @"$W/req.json" -o "$W/glm_raw.json"
python3 - "$W" <<'PY'
import sys,json,re
W=sys.argv[1]
try: c=json.load(open(W+"/glm_raw.json",encoding="utf-8"))["choices"][0]["message"]["content"]
except Exception: c=""
def _strings(x):
    if isinstance(x,str): return [x.strip()] if x.strip() else []
    if isinstance(x,dict):
        out=[]
        for v in x.values(): out+=_strings(v)
        return out
    if isinstance(x,list):
        out=[]
        for v in x: out+=_strings(v)
        return out
    return []
d=None
m=c[c.find("{"):c.rfind("}")+1]
try: d=json.loads(m)
except Exception: d=None
shots=narr=None
if isinstance(d,dict):
    for k in ("镜头","shots","画面"):
        if k in d: shots=_strings(d[k]); break
    for k in ("旁白","narration","解说","词"):
        if k in d: narr=_strings(d[k]); break
if not shots or len(shots)<3:
    shots=_strings(d if isinstance(d,list) else [d])
    shots=[re.sub(r"^[\[\('\"]+|[\]'\")]+$","",s).strip() for s in shots]
    shots=[s for s in shots if len(s)>4][:8]
if not shots or len(shots)<3:
    print("分镜解析失败,原文(前300字):",c[:300]); sys.exit(1)
if not narr or len(narr)<len(shots):
    narr=(narr or [])+shots[len(narr or []):]
narr=narr[:len(shots)]
def _clean(s): return s.replace("'","").replace(":","：").strip()
open(W+"/shots.txt","w",encoding="utf-8").write("\n".join(_clean(s) for s in shots)+"\n")
open(W+"/narr.txt","w",encoding="utf-8").write("\n".join(_clean(s) for s in narr)+"\n")
print("分镜数:",len(shots))
PY
[ $? -ne 0 ] && { echo "拆分镜失败，终止（glm_raw.json 已存 $W 供诊断）"; exit 1; }
N=$(wc -l < "$W/shots.txt")
echo "[2/4] 逐镜生成（共 $N 镜，每镜限时6分钟，失败自动跳过）..."
i=0; : > "$W/rawlist.txt"
while IFS= read -r shot; do
  i=$((i+1)); echo "-- 第 $i/$N 镜: $shot"
  ID=$(python3 - "$shot" "$T" <<'PYEOF'
import sys,json,urllib.request
p,t=sys.argv[1],sys.argv[2]
req=urllib.request.Request("https://open.bigmodel.cn/api/paas/v4/videos/generations",
  data=json.dumps({"model":"cogvideox-flash","prompt":p}).encode(),
  headers={"Authorization":"Bearer "+t,"Content-Type":"application/json"})
try: print(json.load(urllib.request.urlopen(req,timeout=90)).get("id",""))
except Exception as e: print("ERR:"+str(e)[:200])
PYEOF
)
  if [ -z "$ID" ] || [ "${ID#ERR:}" != "$ID" ]; then echo "   提交失败（$ID），跳过本镜"; continue; fi
  OK=0; ST=""
  for t in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18; do
    sleep 20
    ST=$(curl -s --max-time 30 "https://open.bigmodel.cn/api/paas/v4/async-result/$ID" -H "Authorization: Bearer $T")
    echo "$ST" > "$W/poll_${i}_$t.json" 2>/dev/null
    if echo "$ST" | grep -q '"FAIL"'; then echo "   被审核拦截，跳过本镜"; break; fi
    if echo "$ST" | grep -q '"SUCCESS"'; then OK=1; break; fi
    echo "   生成中...($t)"
  done
  if [ "$OK" -ne 1 ]; then echo "   本镜超时，跳过"; continue; fi
  U=$(echo "$ST" | python3 -c '
import sys,json
try:
    d=json.load(sys.stdin)
except Exception:
    print(""); raise SystemExit
try:
    vr = d.get("task_result") or d
    print(vr["video_result"][0]["url"])
except Exception:
    fr=str(d.get("task_result",{}).get("fail_reason") or d.get("task_status") or "?")
    print("REASON:"+fr[:150])')
  if [ -z "$U" ]; then echo "   取址失败，跳过本镜"; continue; fi
  if [ "${U#REASON:}" != "$U" ]; then echo "   未出片（${U#REASON:}），跳过"; continue; fi
  curl -sL --max-time 120 "$U" -o "$W/raw_$i.mp4" && echo "file '$W/raw_$i.mp4'" >> "$W/rawlist.txt"
  echo "   第 $i 镜画面到手"
done < "$W/shots.txt"
if [ ! -s "$W/rawlist.txt" ]; then echo "无一镜成功，检查网络/token（诊断目录 $W）"; exit 1; fi

echo "[3/4] 旁白配音（Edge-TTS 免费）..."
if python3 -m pip show edge-tts >/dev/null 2>&1 || python3 -m pip install -q edge-tts 2>/dev/null; then
  i=0
  while IFS= read -r shot && IFS= read -r vline <&3; do
    i=$((i+1))
    python3 -m edge_tts --voice zh-CN-YunjianNeural --text "$vline" --write-media "$W/vo_$i.mp3" >/dev/null 2>&1 \
      || { echo "   第 $i 镜配音失败，该镜静音"; rm -f "$W/vo_$i.mp3"; }
  done < "$W/shots.txt" 3< "$W/narr.txt"
  echo "配音完成"
else
  echo "edge-tts 不可用，出无声版"
fi

echo "[4/4] 合成出厂（画面+配音+字幕）..."
FONT=$(ls /system/fonts/NotoSansCJK-Regular.ttc /system/fonts/NotoSansSC-Regular.otf /system/fonts/NotoSansSC-Regular.ttf /system/fonts/NotoSansCJKsc-Regular.otf 2>/dev/null | head -1)
i=0; : > "$W/list.txt"
while IFS= read -r shot && IFS= read -r vline <&3; do
  i=$((i+1))
  raw="$W/raw_$i.mp4"
  [ -f "$raw" ] || { echo "-- 第 $i 镜无画面，跳过"; continue; }
  echo "-- 合成第 $i 镜"
  TXT=$(printf '%s' "$vline" | sed "s/[\"':\\\\]//g")
  rm -f "$W/seg_$i.mp4"
  if [ -s "$W/vo_$i.mp3" ] && [ -n "$FONT" ]; then
    ffmpeg -y -loglevel error -i "$raw" -i "$W/vo_$i.mp3" -vf "scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,drawtext=fontfile=$FONT:text='$TXT':fontsize=36:fontcolor=white:box=1:boxcolor=black@0.45:boxborderw=14:x=(w-text_w)/2:y=h-170,fps=25" -map 0:v -map 1:a -c:v libx264 -preset veryfast -crf 23 -c:a aac -ar 44100 -ac 1 -shortest "$W/seg_$i.mp4" 2>/dev/null
  elif [ -s "$W/vo_$i.mp3" ]; then
    ffmpeg -y -loglevel error -i "$raw" -i "$W/vo_$i.mp3" -vf "scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=25" -map 0:v -map 1:a -c:v libx264 -preset veryfast -crf 23 -c:a aac -ar 44100 -ac 1 -shortest "$W/seg_$i.mp4" 2>/dev/null
  else
    ffmpeg -y -loglevel error -i "$raw" -vf "scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=25" -c:v libx264 -preset veryfast -crf 23 -an "$W/seg_$i.mp4" 2>/dev/null
  fi
  if [ -f "$W/seg_$i.mp4" ]; then
    echo "file '$W/seg_$i.mp4'" >> "$W/list.txt"
    echo "   第 $i 镜完成"
  else
    echo "   第 $i 镜合成失败，跳过"
  fi
done < "$W/shots.txt" 3< "$W/narr.txt"
if [ ! -s "$W/list.txt" ]; then echo "合成全败（诊断目录 $W）"; exit 1; fi
OUT="/sdcard/Movies/短剧_$(date +%m%d_%H%M).mp4"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$W/list.txt" -c copy "$OUT" 2>/dev/null
if [ -s "$OUT" ]; then echo "出厂完毕：$OUT"; else echo "拼接失败（诊断目录 $W）"; exit 1; fi
