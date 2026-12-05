#!/usr/bin/env python3
# 第5步：逐镜配音（edge-tts；不可用时自动生成等长静音，先跑通流程）
# 用法: s5_voice.py [工作目录=~/vidwork/flow]
import json, os, shutil, subprocess, sys

BASE = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/vidwork/flow")
HOME = os.path.expanduser("~")
VOICE = os.environ.get("VIDFLOW_VOICE", "zh-CN-YunxiNeural")
VOICES = os.path.join(BASE, "voices")
PY = os.environ.get("VIDFLOW_PY") or os.path.join(HOME, "comfyui/venv/bin/python")


def edge_bin():
    for c in (os.path.join(HOME, "comfyui/venv/bin/edge-tts"), shutil.which("edge-tts")):
        if c and os.path.exists(c):
            return c
    return None


def dur_of(path):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", path], text=True).strip()
        return max(0.8, float(out))
    except Exception:
        return 0.0


def silence(path, seconds):
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
         "-t", "%.2f" % seconds, "-c:a", "libmp3lame", "-q:a", "6", path],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def main():
    src = os.path.join(BASE, "script.json")
    if not os.path.exists(src):
        print("[s5] 没有 script.json，先跑 s3")
        sys.exit(1)
    js = json.load(open(src, encoding="utf-8"))
    shots = js.get("shots", [])
    os.makedirs(VOICES, exist_ok=True)
    bin_ = edge_bin()
    if not bin_:
        print("[s5] 没装 edge-tts（可选），本轮用静音占位。安装：%s -m pip install edge-tts" % PY)

    total = 0.0
    for i, s in enumerate(shots, 1):
        text = s.get("voice", "").strip()
        mp3 = os.path.join(VOICES, "v%02d.mp3" % i)
        ok = os.path.exists(mp3) and os.path.getsize(mp3) > 1024
        if not ok and bin_ and text:
            r = subprocess.run([bin_, "--voice", VOICE, "--text", text,
                                "--write-media", mp3],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            ok = r.returncode == 0 and os.path.exists(mp3)
        if not ok:
            sec = max(1.6, min(8.0, len(text) * 0.22))
            silence(mp3, sec)
            print("[s5] 第 %d 镜用静音占位 %.1fs" % (i, sec))
        d = dur_of(mp3) or 2.0
        d = max(1.2, min(9.0, d))
        s["dur"] = round(d, 2)
        total += d
        print("[s5] 第 %d 镜 %.2fs" % (i, d))

    js["total"] = round(total, 2)
    json.dump(js, open(src, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("[s5] ok  总时长 %.1fs" % total)
    if total > 75:
        print("[s5] 提示：总时长偏长，建议减少镜头数或精简旁白")


if __name__ == "__main__":
    main()
