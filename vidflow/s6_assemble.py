#!/usr/bin/env python3
# 第6步：合成竖屏成片（720x1280，图片+运镜+烧录字幕+配音）
# 用法: s6_assemble.py [工作目录=~/vidwork/flow]
import json, os, shutil, subprocess, sys, tempfile

BASE = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/vidwork/flow")
SHOTS = os.path.join(BASE, "shots")
VOICES = os.path.join(BASE, "voices")
OUT = os.path.join(BASE, "out.mp4")
SRT = os.path.join(BASE, "out.srt")

FONT_CANDIDATES = [
    os.environ.get("VIDFLOW_FONT", ""),
    "/system/fonts/NotoSansCJK-Regular.ttc",
    "/system/fonts/NotoSansCJKsc-Regular.otf",
    "/system/fonts/DroidSansFallback.ttf",
    "/system/fonts/DroidSansChinese.ttf",
]

FONT_SIZE = 38
MAX_CHARS = 14


def pick_font():
    try:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
        if b"drawtext" not in out:
            return None
    except Exception:
        return None
    for f in FONT_CANDIDATES:
        if f and os.path.exists(f):
            return f
    return None


def wrap(text, n=MAX_CHARS, max_lines=3):
    text = (text or "").strip()
    if not text:
        return ""
    lines = [text[i:i + n] for i in range(0, len(text), n)][:max_lines]
    return "\n".join(lines)


def srt_time(t):
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    ss = ("%06.3f" % (t % 60)).replace(".", ",")
    return "%02d:%02d:%s" % (h, m, ss)


def motion(i, dur):
    cx = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    d = max(int(dur * 24), 2)
    motion_mode = os.environ.get("VIDFLOW_MOTION", "in")
    if motion_mode == "out":
        return "zoompan=z='if(eq(on,1),1.20,max(zoom-0.0045,1.0))':%s:d=%d:s=720x1280:fps=24" % (cx, d)
    if motion_mode == "mix":
        mode = i % 3
        if mode == 2:
            return "zoompan=z='if(eq(on,1),1.20,max(zoom-0.0045,1.0))':%s:d=%d:s=720x1280:fps=24" % (cx, d)
        if mode == 0:
            return ("zoompan=z=1.18:x='(iw-iw/zoom)*on/%d':y='ih/2-(ih/zoom/2)'"
                    ":d=%d:s=720x1280:fps=24" % (d, d))
    return "zoompan=z='min(zoom+0.0045,1.20)':%s:d=%d:s=720x1280:fps=24" % (cx, d)


def build_clip(i, img, aud, dur, font, text):
    clip = os.path.join(tempfile.gettempdir(), "vf_clip_%02d.mp4" % i)
    vf = (
        "scale=720:1280:force_original_aspect_ratio=increase,"
        "crop=720:1280,"
        + motion(i, dur)
    )
    cmd = ["ffmpeg", "-y", "-i", img, "-i", aud]
    if font:
        txtfile = os.path.join(tempfile.gettempdir(), "vf_txt_%d.txt" % i)
        open(txtfile, "w", encoding="utf-8").write(wrap(text))
        vf += (
            ",drawtext=fontfile='%s':textfile='%s':fontsize=%d:fontcolor=white"
            ":borderw=3:bordercolor=black:line_spacing=12"
            ":x=(w-text_w)/2:y=h-320" % (font, txtfile, FONT_SIZE)
        )
    vf += ",format=yuv420p"
    cmd += ["-vf", vf, "-map", "0:v", "-map", "1:a",
            "-c:v", "libx264", "-crf", "23", "-preset", "veryfast",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-shortest", clip]
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if r.returncode != 0 or not os.path.exists(clip):
        print("[s6] 第 %d 镜生成失败" % i)
        print(r.stderr.decode("utf-8", "ignore")[-600:])
        sys.exit(3)
    return clip


def main():
    src = os.path.join(BASE, "script.json")
    if not os.path.exists(src):
        print("[s6] 没有 script.json")
        sys.exit(1)
    js = json.load(open(src, encoding="utf-8"))
    shots = [s for s in js.get("shots", []) if s.get("dur")]
    if not shots:
        print("[s6] 分镜没有时长，先跑 s5")
        sys.exit(1)

    font = pick_font()
    if not font:
        print("[s6] 没找到中文字体，字幕将不烧录（只输出 srt）")

    clips = []
    t = 0.0
    srt_lines = []
    for i, s in enumerate(shots, 1):
        img = os.path.join(SHOTS, "shot_%02d.png" % i)
        aud = None
        for ext in ("mp3", "wav"):
            p = os.path.join(VOICES, "v%02d.%s" % (i, ext))
            if os.path.exists(p):
                aud = p
                break
        if not os.path.exists(img) or not aud:
            print("[s6] 第 %d 镜缺图片或配音" % i)
            sys.exit(2)
        d = float(s["dur"])
        dur_text = s.get("voice", "")
        print("[s6] 第 %d/%d 镜合成中 %.2fs" % (i, len(shots), d))
        clips.append((build_clip(i, img, aud, d, font, dur_text), d))
        srt_lines.append("%d\n%s --> %s\n%s\n" % (i, srt_time(t), srt_time(t + d), dur_text))
        t += d

    open(SRT, "w", encoding="utf-8").write("".join(srt_lines))

    listfile = os.path.join(tempfile.gettempdir(), "vf_list.txt")
    with open(listfile, "w", encoding="utf-8") as f:
        for c, _ in clips:
            f.write("file '%s'\n" % c)

    print("[s6] 拼接成片…")
    r = subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listfile,
                        "-c", "copy", "-movflags", "+faststart", OUT],
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if r.returncode != 0 or not os.path.exists(OUT):
        print("[s6] 拼接失败")
        print(r.stderr.decode("utf-8", "ignore")[-600:])
        sys.exit(4)

    for c, _ in clips:
        try:
            os.remove(c)
        except OSError:
            pass

    size = os.path.getsize(OUT) / 1024 / 1024
    print("[s6] ok  成片=%s (%.1fMB，%.1fs)  字幕=%s" % (OUT, size, t, SRT))


if __name__ == "__main__":
    main()
