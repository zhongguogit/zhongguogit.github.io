# -*- coding: utf-8 -*-
"""花屏诊断：检查 latent 和解码输出是否正常。只读，不改任何文件。"""
import os, sys, glob
sys.path.insert(0, os.path.expanduser("~/comfyui/ComfyUI"))
os.chdir(os.path.expanduser("~/comfyui/ComfyUI"))
import torch
import safetensors.torch as st
import comfy.cli_args as c
c.args.cpu = True
import comfy.sd

lats = sorted(glob.glob(os.path.expanduser("~/comfyui/ComfyUI/output/WAN_LAT*.latent")))
print("找到 latent 数:", len(lats))
if not lats:
    print("没有 WAN_LAT*.latent，无法诊断"); sys.exit(1)
lat = lats[-1]
print("使用:", lat, "大小:", os.path.getsize(lat), "bytes")
z = st.load_file(lat)["latent_tensor"].float()
print("latent shape:", tuple(z.shape))
print("latent min/max/mean/std:", float(z.min()), float(z.max()), float(z.mean()), float(z.std()))
# 正常 Wan latent 数值范围大约在 -20 ~ 20，std 大约 2~5。如果 std 极小(<0.5)或为 0 → latent 是空/噪声
if float(z.std()) < 0.3:
    print("!! latent 几乎是常数/噪声，问题在 wan_t2v.py 采样阶段（模型没跑出来）")

vae_path = os.path.expanduser("~/comfyui/ComfyUI/models/vae/wan21_vae.safetensors")
print("VAE 存在:", os.path.exists(vae_path), "大小:", os.path.getsize(vae_path) if os.path.exists(vae_path) else 0)
vae = comfy.sd.load_vae_patcher(vae_path).model
print("VAE 加载完成，开始解码单帧...")
with torch.no_grad():
    one = vae.decode(z[:, :, :1]).float().cpu()
print("单帧解码 shape:", tuple(one.shape))
print("单帧 min/max/mean:", float(one.min()), float(one.max()), float(one.mean()))
# 正常 VAE 输出在 -1~1 左右。如果 min/max 极大或全 0 → VAE/维度不对
if abs(float(one.max())) < 0.05 or abs(float(one.min())) < 0.05:
    print("!! 解码输出接近全 0，VAE 或 latent 维度不匹配")
import numpy as np
from PIL import Image
a = one[0, :, 0].permute(1, 2, 0)
if float(a.min()) < -0.5:
    a = (a + 1) / 2
a = a.clamp(0, 1).numpy()
a = (a * 255).round().astype(np.uint8)
out = os.path.expanduser("~/storage/pictures/diag_frame.png")
Image.fromarray(a).save(out)
print("诊断帧已保存到:", out)
print("DONE_DIAG")
