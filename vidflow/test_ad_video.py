#!/usr/bin/env python3
# 测试：用 AnimateDiff-Lightning 生成一小段动态视频（256x256，8 帧）
# 用法: test_ad_video.py ["提示词"] [帧数=8] [宽=256] [高=256]
import json, os, subprocess, sys, time, urllib.parse, urllib.request

PROMPT = sys.argv[1] if len(sys.argv) > 1 else "a young woman walking in a courtyard, cinematic"
FRAMES = int(sys.argv[2]) if len(sys.argv) > 2 else 8
W = int(sys.argv[3]) if len(sys.argv) > 3 else 256
H = int(sys.argv[4]) if len(sys.argv) > 4 else 256

SRV = "http://127.0.0.1:8188"
CKPT = "dreamshaper_8.safetensors"
MOTION = "animatediff_lightning_4step_comfyui.safetensors"
OUTDIR = os.path.expanduser("~/vidwork/flow/ad_test")
NEG = "blurry, low quality, watermark, text"


def post(path, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(SRV + path, data=data, headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def get(path):
    return json.loads(urllib.request.urlopen(SRV + path, timeout=60).read())


def build():
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": CKPT}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"text": PROMPT, "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["1", 1]}},
        "4": {"class_type": "EmptyLatentImage",
              "inputs": {"width": W, "height": H, "batch_size": FRAMES}},
        "5": {"class_type": "ADE_AnimateDiffLoaderGen1",
              "inputs": {"model": ["1", 0], "model_name": MOTION, "beta_schedule": "autoselect"}},
        "6": {"class_type": "KSampler",
              "inputs": {"model": ["5", 0], "positive": ["2", 0], "negative": ["3", 0],
                         "latent_image": ["4", 0], "seed": int(time.time()) % 999999,
                         "steps": 4, "cfg": 1.5, "sampler_name": "lcm",
                         "scheduler": "normal", "denoise": 1.0}},
        "7": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["1", 2]}},
        "8": {"class_type": "SaveImage", "inputs": {"images": ["7", 0], "filename_prefix": "adtest"}},
    }


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    try:
        r = post("/prompt", {"prompt": build()})
    except Exception as e:
        print("[ad] 提交失败：%s" % e)
        print("[ad] 确认 ComfyUI 服务在 8188 端口运行，且已装 AnimateDiff-Evolved 节点")
        sys.exit(1)
    pid = r.get("prompt_id")
    print("[ad] 已提交 %s，帧数 %d，%dx%d，等待…" % (pid, FRAMES, W, H))
    t0 = time.time()
    while True:
        time.sleep(5)
        h = get("/history/%s" % pid)
        if pid in h:
            break
        el = int(time.time() - t0)
        print("[ad] 已等 %d 分 %d 秒" % (el // 60, el % 60))
        if el > 3600:
            print("[ad] 超时")
            sys.exit(2)
    outs = h[pid].get("outputs", {})
    print("[ad] 节点输出：%s" % list(outs.keys()))
    files = []
    for node in outs.values():
        for im in node.get("images", []):
            files.append(im)
    if not files:
        print("[ad] 没有拿到图片，看服务端日志")
        sys.exit(3)
    for i, im in enumerate(files, 1):
        q = urllib.parse.urlencode({"filename": im["filename"],
                                    "subfolder": im.get("subfolder", ""),
                                    "type": im.get("type", "output")})
        dst = os.path.join(OUTDIR, "f_%03d.png" % i)
        with urllib.request.urlopen(SRV + "/view?" + q, timeout=120) as resp, open(dst, "wb") as f:
            f.write(resp.read())
    print("[ad] 存了 %d 帧到 %s" % (len(files), OUTDIR))

    mp4 = os.path.join(OUTDIR, "ad_test.mp4")
    ff = ["ffmpeg", "-y", "-framerate", "8", "-i", os.path.join(OUTDIR, "f_%03d.png"),
          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", mp4]
    r = subprocess.run(ff, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if r.returncode != 0:
        print("[ad] 合成 mp4 失败：%s" % r.stderr.decode("utf-8", "ignore")[-300:])
        sys.exit(4)
    print("[ad] ok  视频=%s" % mp4)


if __name__ == "__main__":
    main()
