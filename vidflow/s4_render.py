#!/usr/bin/env python3
# 第4步：按分镜逐张出图（调用你现有的 t2i2_fast.py）
# 用法: s4_render.py [工作目录=~/vidwork/flow] [--force]
import json, os, shutil, subprocess, sys, time

BASE = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/vidwork/flow")
FORCE = "--force" in sys.argv
HOME = os.path.expanduser("~")
PY = os.environ.get("VIDFLOW_PY") or os.path.join(HOME, "comfyui/venv/bin/python")
T2I = os.environ.get("VIDFLOW_T2I") or os.path.join(HOME, "vidwork/t2i2_fast.py")
W = os.environ.get("VIDFLOW_W", "384")
H = os.environ.get("VIDFLOW_H", "384")
OUTDIR = os.path.join(HOME, "vidwork/out")
SHOTS = os.path.join(BASE, "shots")


def main():
    src = os.path.join(BASE, "script.json")
    if not os.path.exists(src):
        print("[s4] 没有 script.json，先跑 s3")
        sys.exit(1)
    if not os.path.exists(T2I):
        print("[s4] 找不到出图脚本: %s" % T2I)
        sys.exit(2)
    js = json.load(open(src, encoding="utf-8"))
    shots = js.get("shots", [])
    if not shots:
        print("[s4] 分镜为空")
        sys.exit(1)
    os.makedirs(SHOTS, exist_ok=True)

    for i, s in enumerate(shots, 1):
        dst = os.path.join(SHOTS, "shot_%02d.png" % i)
        if os.path.exists(dst) and not FORCE:
            print("[s4] 跳过第 %d 镜（已存在）" % i)
            continue
        prompt = s.get("prompt_en") or "cinematic still, soft light"
        print("[s4] 第 %d/%d 镜出图: %s" % (i, len(shots), prompt[:60]))
        before = set(os.listdir(OUTDIR)) if os.path.isdir(OUTDIR) else set()
        t0 = time.time()
        r = subprocess.run([PY, T2I, prompt, W, H], cwd=HOME)
        if r.returncode != 0:
            print("[s4] 出图失败，退出码 %d" % r.returncode)
            sys.exit(3)
        after = set(os.listdir(OUTDIR)) if os.path.isdir(OUTDIR) else set()
        new = [f for f in (after - before) if f.lower().endswith((".png", ".jpg", ".webp"))]
        if not new:
            new = [f for f in after if f.lower().endswith((".png", ".jpg", ".webp"))
                   and os.path.getmtime(os.path.join(OUTDIR, f)) >= t0 - 2]
        if not new:
            print("[s4] 没找到新图，检查 t2i2_fast.py 的输出目录")
            sys.exit(4)
        newest = max(new, key=lambda f: os.path.getmtime(os.path.join(OUTDIR, f)))
        shutil.copyfile(os.path.join(OUTDIR, newest), dst)
        print("[s4]   -> %s" % dst)

    print("[s4] ok  图片在 %s" % SHOTS)


if __name__ == "__main__":
    main()
