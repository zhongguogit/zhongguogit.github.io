# -*- coding: utf-8 -*-
"""花屏诊断 v2：latent + 单帧解码 + 打印 decode_full.py / wan_t2v.py。只读。"""
import os, sys, glob

HOME = os.path.expanduser("~")

def show_file(path, label, maxlines=200):
    print("\n" + "=" * 60)
    print("FILE:", label, "->", path)
    print("=" * 60)
    if not os.path.exists(path):
        print("  [文件不存在]")
        return
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        print("总行数:", len(lines))
        for i, line in enumerate(lines[:maxlines], 1):
            sys.stdout.write("%4d| %s" % (i, line))
        if len(lines) > maxlines:
            print("... (省略 %d 行)" % (len(lines) - maxlines))
    except Exception as e:
        print("读取失败:", e)

# 1. 列出 vidwork 里的脚本
print("### 1. ~/vidwork 脚本清单 ###")
vd = os.path.join(HOME, "vidwork")
if os.path.isdir(vd):
    for fn in sorted(os.listdir(vd)):
        fp = os.path.join(vd, fn)
        if os.path.isfile(fp):
            print("  %-20s %d bytes" % (fn, os.path.getsize(fp)))

# 2/3. 打印 vidwork 下所有 .py（含你自定义的 decode_slide.py / decode_full.py 等）
pys = sorted(f for f in os.listdir(vd) if f.lower().endswith(".py")) if os.path.isdir(vd) else []
print("将打印 %d 个脚本：%s" % (len(pys), ", ".join(pys)))
for fn in pys:
    show_file(os.path.join(vd, fn), fn)

# 4. latent + 单帧解码
print("\n### 4. latent 与单帧解码 ###")
sys.path.insert(0, os.path.join(HOME, "comfyui", "ComfyUI"))
os.chdir(os.path.join(HOME, "comfyui", "ComfyUI"))
import torch
import safetensors.torch as st
import comfy.cli_args as c
c.args.cpu = True
import comfy.sd

lats = sorted(glob.glob(os.path.join(HOME, "comfyui", "ComfyUI", "output", "WAN_LAT*.latent")))
print("找到 latent 数:", len(lats))
if not lats:
    print("没有 WAN_LAT*.latent"); sys.exit(0)
lat = lats[-1]
print("使用:", os.path.basename(lat), "大小:", os.path.getsize(lat), "bytes")
z = st.load_file(lat)["latent_tensor"].float()
print("latent shape:", tuple(z.shape))
print("latent min/max/mean/std:", round(float(z.min()), 3), round(float(z.max()), 3),
      round(float(z.mean()), 3), round(float(z.std()), 3))
if float(z.std()) < 0.3:
    print(">> latent 几乎是常数/噪声 → 问题在 wan_t2v.py 采样阶段")

vae_path = os.path.join(HOME, "comfyui", "ComfyUI", "models", "vae", "wan21_vae.safetensors")
print("VAE 存在:", os.path.exists(vae_path))
if os.path.exists(vae_path):
    vae = comfy.sd.load_vae_patcher(vae_path).model
    with torch.no_grad():
        one = vae.decode(z[:, :, :1]).float().cpu()
    print("单帧解码 shape:", tuple(one.shape))
    print("单帧 min/max/mean:", round(float(one.min()), 3), round(float(one.max()), 3), round(float(one.mean()), 3))
    import numpy as np
    from PIL import Image
    a = one[0, :, 0].permute(1, 2, 0)
    if float(a.min()) < -0.5:
        a = (a + 1) / 2
    a = a.clamp(0, 1).numpy()
    a = (a * 255).round().astype(np.uint8)
    out = os.path.join(HOME, "storage", "pictures", "diag_frame.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray(a).save(out)
    print("诊断单帧已存:", out, "(打开相册看这张花不花)")

# 5. frames 目录
print("\n### 5. ~/vidwork/frames 清单 ###")
fd = os.path.join(HOME, "vidwork", "frames")
if os.path.isdir(fd):
    fs = sorted(glob.glob(os.path.join(fd, "s*.png")))
    print("干净帧数:", len(fs))
    for f in fs[:3]:
        print("  ", os.path.basename(f), os.path.getsize(f), "bytes")
else:
    print("  frames 目录不存在")

print("\nDONE_DIAG2")

# 同时把屏幕输出存成文件，方便你发我
try:
    report = os.path.join(HOME, "storage", "pictures", "diag_report.txt")
    # 简单重存：无法回溯已打印内容，只标记位置
    print("报告提示：请把上面终端的全部输出截图发我；decode_full.py 内容较长可分多张截。")
except Exception:
    pass
