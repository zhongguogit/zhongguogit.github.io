#!/usr/bin/env python3
"""
智影 · 手机端轮询出片（最小版）

用法：
  测试（沙箱里用假图假视频）：
    python3 agent.py --mock --base http://127.0.0.1:8000 --token zhiying888

  手机真实出片（Termux）：
    termux-wake-lock
    python3 agent.py --base https://你的后端地址 --token 你的ADMIN_TOKEN

真实模式依赖（与作战手册一致）：
  ~/vidwork/wan_t2v.py  ~/vidwork/d2.py  ~/vidwork/make_mp4.py  ~/vidwork/start.sh
  ~/vidwork/t2i2.py
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error
import urllib.parse

HOME = os.path.expanduser("~")
VIDWORK = os.path.join(HOME, "vidwork")
COMFY_OUT = os.path.join(HOME, "comfyui", "ComfyUI", "output")
PICTURES = os.path.join(HOME, "storage", "pictures")
PY = os.path.join(HOME, "comfyui", "venv", "bin", "python")

NEG = "lowres, worst quality, blurry, bad anatomy, watermark, text"
ZP_TOKEN = os.environ.get("ZP_TOKEN", "")  # 智谱云引擎令牌（只在手机本地 export，不进仓库）


def _pick_tmp():
    """选一个真正可写的临时目录（Android/termux 没有 /tmp，直接写会报 Errno 2）"""
    cands = [os.environ.get("TMPDIR"), tempfile.gettempdir(), VIDWORK, HOME, "."]
    for d in cands:
        if not d:
            continue
        try:
            os.makedirs(d, exist_ok=True)
            probe = os.path.join(d, ".zy_probe")
            with open(probe, "w") as f:
                f.write("x")
            os.remove(probe)
            return d
        except Exception:
            continue
    return "."


TMP = _pick_tmp()

# 模板商店 v0：配方模板（提示词协议：【模板:键】客户内容）
TEMPLATES = {
    "koubo":  {"name": "口播讲解", "shots": 1,
               "tpl": "一位{main}面对镜头自信讲解，口型清晰，眼神交流，柔和棚灯，中近景，简洁背景，专业口播视频"},
    "sanjing": {"name": "三镜小剧", "shots": 3, "tpl": "{main}"},
    "kongbu": {"name": "恐怖氛围", "shots": 1,
               "tpl": "恐怖悬疑氛围：{main}，昏暗走廊，冷色调，烟雾弥漫，手持镜头轻微晃动，电影感"},
}


def http_json(url, payload=None, token=None, timeout=30):
    data = None
    headers = {"Content-Type": "application/json",
               "Cache-Control": "no-cache, no-store",
               "Pragma": "no-cache"}
    if token:
        headers["X-Token"] = token
    if payload is not None:
        data = json.dumps(payload).encode()
    else:
        # GET 加时间戳，绕开 CDN 缓存的旧 404
        sep = "&" if "?" in url else "?"
        url = "%s%st=%.0f" % (url, sep, time.time())
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode()
            if not raw or not raw.strip():
                return None
            return json.loads(raw)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None


def run(cmd, cwd=None, check=True):
    print("  $", " ".join(cmd), flush=True)
    p = subprocess.run(cmd, cwd=cwd)
    if check and p.returncode != 0:
        raise RuntimeError("命令失败(%d): %s" % (p.returncode, " ".join(cmd)))
    return p.returncode


def newest(pattern_dir, prefix, exts):
    try:
        files = [
            os.path.join(pattern_dir, f)
            for f in os.listdir(pattern_dir)
            if f.startswith(prefix) and f.lower().endswith(exts)
        ]
    except FileNotFoundError:
        return None
    if not files:
        return None
    return max(files, key=os.path.getmtime)


def mock_image(order_id):
    out = os.path.join(TMP, "zy_%s.png" % order_id)
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x2f6feb:s=384x384",
         "-frames:v", "1", "-update", "1", out])
    return out, "png"


def mock_video(order_id):
    out = os.path.join(TMP, "zy_%s.mp4" % order_id)
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x111827:s=256x256:d=3",
         "-r", "12", "-pix_fmt", "yuv420p", out])
    return out, "mp4"



def ensure_server():
    if wait_server(2):
        return
    start_sh = os.path.join(VIDWORK, "start.sh")
    if not os.path.exists(start_sh):
        raise RuntimeError("找不到 " + start_sh)
    print("  启动 ComfyUI 服务器…", flush=True)
    subprocess.Popen(["bash", start_sh], cwd=VIDWORK,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not wait_server(240):
        raise RuntimeError("ComfyUI 服务器未在 4 分钟内就绪")

def real_image(order_id, prompt):
    ensure_server()
    script = os.path.join(VIDWORK, "t2i2.py")
    if not os.path.exists(script):
        raise RuntimeError("找不到 " + script)
    run([PY, "-u", script, prompt, "384", "384"])
    newest_png = newest(COMFY_OUT, "t2i2_", (".png",))
    if not newest_png:
        raise RuntimeError("没有找到新出的 t2i2_*.png")
    try:
        os.makedirs(PICTURES, exist_ok=True)
        dst = os.path.join(PICTURES, "zy_%s.png" % order_id)
        with open(newest_png, "rb") as f:
            data = f.read()
        with open(dst, "wb") as f:
            f.write(data)
        print("  已复制到", dst, flush=True)
    except Exception as e:
        print("  复制相册失败（不影响交付）:", e, flush=True)
    return newest_png, "png"


def wait_server(timeout=240):
    url = "http://127.0.0.1:8088/"
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(5)
    return False


def real_video(order_id, prompt):
    start_sh = os.path.join(VIDWORK, "start.sh")
    if os.path.exists(start_sh):
        print("  启动 ComfyUI 服务器…", flush=True)
        subprocess.Popen(["bash", start_sh], cwd=VIDWORK,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not wait_server():
            raise RuntimeError("ComfyUI 服务器未在 4 分钟内就绪")

    run([PY, "-u", os.path.join(VIDWORK, "wan_t2v.py"),
         prompt, NEG, "256", "256", "9", "20"], cwd=VIDWORK)

    run(["pkill", "-f", "main.py"], check=False)
    time.sleep(3)
    run([PY, "-u", os.path.join(VIDWORK, "d2.py")], cwd=VIDWORK)
    run([PY, "-u", os.path.join(VIDWORK, "make_mp4.py")], cwd=VIDWORK)

    src = os.path.join(PICTURES, "wan.mp4")
    if not os.path.exists(src):
        raise RuntimeError("没有找到 " + src)
    dst = os.path.join(TMP, "zy_%s.mp4" % order_id)
    with open(src, "rb") as f:
        data = f.read()
    with open(dst, "wb") as f:
        f.write(data)
    return dst, "mp4"


def cloud_video(order_id, prompt):
    """智谱 Flash 免费云视频（cogvideox-flash，永久 0 元）。失败返回 None，由本地车间兜底。

    默认启用：Flash 官方定价 $0，不消耗赠送额度、不扣余额。
    只要手机上 export 了 ZP_TOKEN 就能调。
    """
    agnes = os.environ.get("AGNES_API_KEY", "").strip()
    if not agnes:
        try:
            _kp = os.path.expanduser("~/vidwork/.agnes_key")
            if os.path.exists(_kp):
                agnes = open(_kp, encoding="utf-8").read().strip()
        except Exception:
            pass
    if agnes:
        script = os.path.join(VIDWORK, "agnes_t2v.py")
        token_env = {"AGNES_API_KEY": agnes}
    elif ZP_TOKEN:
        script = os.path.join(VIDWORK, "zhipu_t2v.py")
        token_env = {"ZP_TOKEN": ZP_TOKEN}
    else:
        return None
    if not os.path.exists(script):
        return None
    outdir = os.path.join(VIDWORK, "cloud")
    try:
        env = dict(os.environ, **token_env)
        p = subprocess.run([sys.executable, "-u", script, prompt, outdir],
                           capture_output=True, text=True, timeout=900, env=env)
        done = [l for l in (p.stdout or "").splitlines() if l.startswith("[完成]")]
        if not done:
            print("  云引擎未出片:", (p.stdout or "")[-200:], (p.stderr or "")[-200:], flush=True)
            return None
        src = done[-1].split()[1]
        dst = os.path.join(TMP, "zy_%s.mp4" % order_id)
        with open(src, "rb") as f:
            data = f.read()
        with open(dst, "wb") as f:
            f.write(data)
        print("  云引擎出片:", src, flush=True)
        return dst, "mp4"
    except Exception as e:
        print("  云引擎异常:", e, flush=True)
        return None


def cloud_image(order_id, prompt):
    """免费云出图（Pollinations，零费用、无需令牌）。失败返回 None，由本地车间兜底。

    原来的智谱 cogview 按张计费（约 2 元/张），欠费会扣成负数，已停用。
    """
    if os.environ.get("ZY_ALLOW_PAID", "0") == "1":
        r = _zhipu_image(order_id, prompt)
        if r is not None:
            return r
    try:
        url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
               + "?width=1024&height=1024&nologo=true&seed=%d" % int(time.time()))
        out = os.path.join(TMP, "zy_%s.png" % order_id)
        urllib.request.urlretrieve(url, out)
        if not os.path.exists(out) or os.path.getsize(out) < 1000:
            print("  免费出图失败：文件为空", flush=True)
            return None
        print("  免费云出图:", out, flush=True)
        return out, "png"
    except Exception as e:
        print("  免费出图异常:", e, flush=True)
        return None


def _zhipu_image(order_id, prompt):
    """旧付费通道（cogview，约 2 元/张），仅在 ZY_ALLOW_PAID=1 时使用。"""
    if not ZP_TOKEN:
        return None
    try:
        body = json.dumps({"model": "cogview-3-flash", "prompt": prompt}).encode()
        req = urllib.request.Request(
            "https://open.bigmodel.cn/api/paas/v4/images/generations",
            data=body,
            headers={"Authorization": "Bearer " + ZP_TOKEN, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read().decode())
        url = (data.get("data") or [{}])[0].get("url")
        if not url:
            print("  云引擎未出图:", json.dumps(data, ensure_ascii=False)[:200], flush=True)
            return None
        out = os.path.join(TMP, "zy_%s.png" % order_id)
        urllib.request.urlretrieve(url, out)
        print("  云引擎出图:", out, flush=True)
        return out, "png"
    except Exception as e:
        print("  云引擎异常:", e, flush=True)
        return None


def parse_template(prompt):
    """提示词协议：【模板:koubo】客户内容 → (模板键, 客户内容)"""
    if prompt.startswith("【模板:") and "】" in prompt:
        key = prompt[4:].split("】", 1)[0].strip()
        body = prompt.split("】", 1)[1].strip()
        return key, body
    return "", prompt


def _fallback_split(story, n):
    """LLM 不可用时的本地拆镜：按标点/长度切分，每镜加景别锚点强制画面差异。"""
    parts = [p.strip() for p in re.split(r"[，,。；;！？!?\s]+", story) if p.strip()]
    if len(parts) >= n:
        shots = parts[:n]
    else:
        L = len(story)
        shots = []
        for i in range(n):
            seg = story[i * L // n:(i + 1) * L // n].strip()
            shots.append(seg or story)
    jb = ["远景", "中景", "近景", "特写"]
    return [(jb[i % len(jb)] + "，" + s + "，电影感") for i, s in enumerate(shots)]


ZY_GATEWAY = True  # 备用拆镜通道标记（FreeLLMAPI 等 OpenAI 兼容网关）


def _zy_llm_conf():
    """读取备用通道配置：环境变量优先，其次 ~/vidwork/.llm（base/key/model）。"""
    base = (os.environ.get("ZY_LLM_BASE") or "").strip()
    key = (os.environ.get("ZY_LLM_KEY") or "").strip()
    model = (os.environ.get("ZY_LLM_MODEL") or "").strip()
    if not (base and key):
        try:
            p = os.path.expanduser("~/vidwork/.llm")
            if os.path.exists(p):
                d = {}
                for ln in open(p, encoding="utf-8"):
                    if "=" in ln:
                        k, v = ln.split("=", 1)
                        d[k.strip()] = v.strip()
                base = base or d.get("base", "")
                key = key or d.get("key", "")
                model = model or d.get("model", "")
        except Exception:
            pass
    return base.rstrip("/"), key, model or "auto"


def _llm_gateway_split(story, n=3):
    """另开一条路：OpenAI 兼容网关拆镜。没配置就返回 None，原通道完全不受影响。"""
    base, key, model = _zy_llm_conf()
    if not base or not key:
        return None
    try:
        body = json.dumps({
            "model": model,
            "messages": [{"role": "user", "content":
                          "你是影视分镜师。把剧情拆成%d个连续镜头，只输出JSON字符串数组，不要解释。硬性要求：1)每个镜头的地点场景必须明显不同，禁止同一场景重复；2)景别交替变化（远景/中景/近景/特写）；3)每句必须含地点+人物+具体动作+光影氛围，画面感强；4)保留原文核心人物和关键物品；5)只输出数组。剧情：%s" % (n, story)}],
            "temperature": 0.7,
        }).encode()
        req = urllib.request.Request(base + "/chat/completions", data=body,
                                     headers={"Content-Type": "application/json",
                                              "Authorization": "Bearer " + key})
        with urllib.request.urlopen(req, timeout=45) as r:
            text = json.loads(r.read().decode())["choices"][0]["message"]["content"]
        m = re.search(r"\[.*\]", text, re.S)
        items = json.loads(m.group(0))
        shots = []
        for it in items:
            v = it if isinstance(it, str) else next(
                (x for x in it.values() if isinstance(x, str)), "")
            v = v.strip()
            if v:
                shots.append(v)
        if len(shots) >= 2:
            return shots[:n]
    except Exception as e:
        print("  备用拆镜未用(继续原通道):", e, flush=True)
    return None


# 客户在下单页「预览分镜」里确认/修改过的分镜，会用这个标记拼进 prompt 传过来。
# 标记格式：  原始剧情...  |||ZY_SHOTS|||  ["镜头1","镜头2","镜头3"]
# 没带标记的老订单完全不受影响，走自动拆镜。
SHOT_MARKER = "|||ZY_SHOTS|||"


def _extract_confirmed_shots(story):
    """解出客户在下单页确认的分镜。返回 (分镜列表 or None, 去掉标记的干净剧情)。"""
    if not story or SHOT_MARKER not in story:
        return None, story
    try:
        head, tail = story.split(SHOT_MARKER, 1)
        m = re.search(r"\[.*\]", tail, re.S)
        if not m:
            return None, story
        items = json.loads(m.group(0))
        shots = [str(it).strip() for it in items if str(it).strip()]
        if len(shots) >= 2:
            return shots, head.strip()
    except Exception as e:
        print("  客户分镜解析失败，退回自动拆镜:", e, flush=True)
    return None, story


def llm_split(story, n=3):
    """Pollinations 拆剧情为 n 个镜头（场景/景别各异）；失败退化为本地切分。"""
    _alt = _llm_gateway_split(story, n)
    if _alt:
        return _alt
    try:
        body = json.dumps({
            "model": "openai",
            "messages": [{"role": "user", "content":
                          "你是影视分镜师。把剧情拆成%d个连续镜头，只输出JSON字符串数组，不要解释。硬性要求：1)每个镜头的地点场景必须明显不同，禁止同一场景重复；2)景别交替变化（远景/中景/近景/特写）；3)每句必须含地点+人物+具体动作+光影氛围，画面感强；4)保留原文核心人物和关键物品；5)只输出数组。剧情：%s" % (n, story)}],
        }).encode()
        req = urllib.request.Request("https://text.pollinations.ai/openai",
                                     data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            text = json.loads(r.read().decode())["choices"][0]["message"]["content"]
        m = re.search(r"\[.*\]", text, re.S)
        items = json.loads(m.group(0))
        shots = []
        for it in items:
            v = it if isinstance(it, str) else next(
                (x for x in it.values() if isinstance(x, str)), "")
            v = v.strip()
            if v:
                shots.append(v)
        if len(shots) >= 2:
            return shots[:n]
    except Exception as e:
        print("  拆镜失败(退化本地切分):", e, flush=True)
    return _fallback_split(story, n)


def concat_clips(clips, out):
    lst = out + ".txt"
    with open(lst, "w") as f:
        for c in clips:
            f.write("file '%s'\n" % c)
    try:
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
    except Exception:
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
             "-c:v", "libx264", "-r", "24", "-pix_fmt", "yuv420p", out])


def template_video(oid, key, body):
    """模板流水线：单镜=配方增强；多镜=拆镜→逐镜云引擎→concat。"""
    t = TEMPLATES.get(key)
    if not t:
        return None
    try:
        shots = llm_split(body, t["shots"]) if t["shots"] > 1 else \
            [t["tpl"].format(main=body)]
        print("  模板[%s] %d 镜:" % (t["name"], len(shots)), flush=True)
        clips = []
        for i, sp in enumerate(shots):
            r = cloud_video("%s_s%d" % (oid, i), sp)
            if r is None:
                return None
            clips.append(r[0])
        if len(clips) == 1:
            dst = clips[0]
        else:
            dst = os.path.join(TMP, "zy_%s.mp4" % oid)
            concat_clips(clips, dst)
        print("  模板成片:", dst, flush=True)
        return dst, "mp4"
    except Exception as e:
        print("  模板异常:", e, flush=True)
        return None


def _media_duration(path):
    """用 ffprobe 取媒体时长（秒），失败返回 None。"""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "format=duration", "-of",
                            "default=noprint_wrappers=1:nokey=1", path],
                           capture_output=True, text=True, timeout=30)
        return float(r.stdout.strip())
    except Exception:
        return None


# 中文配音角色音色：旁白/男/女/青年（edge-tts 免费）
TTS_VOICES = {
    "narrator": "zh-CN-XiaoxiaoNeural",
    "male": "zh-CN-YunxiNeural",
    "female": "zh-CN-XiaoyiNeural",
    "young": "zh-CN-YunyangNeural",
}


def _edge_cmd():
    """返回 edge-tts 命令前缀（优先 edge-tts，其次 python -m edge_tts）；没有则 None。"""
    import shutil
    if shutil.which("edge-tts"):
        return ["edge-tts"]
    try:
        r = subprocess.run([sys.executable, "-m", "edge_tts", "--version"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=25)
        if r.returncode == 0:
            return [sys.executable, "-m", "edge_tts"]
    except Exception:
        pass
    return None


def _tts_one(text, voice, outpath, rate="+0%"):
    """单句 TTS 写到 outpath；成功返回 True。"""
    cmd = _edge_cmd()
    if not cmd:
        return False
    try:
        subprocess.run(cmd + ["--voice", voice, "--text", text, "--rate", rate,
                              "--write-media", outpath], check=True, timeout=120,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return os.path.exists(outpath) and os.path.getsize(outpath) > 1000
    except Exception:
        return False


def _voice_narrate(text, outdir, rate="+15%"):
    """单旁白配音（退化路径）。未装 edge-tts 返回 None。"""
    if not _edge_cmd():
        print("  (未装 edge-tts，跳过配音)", flush=True)
        return None
    out = os.path.join(outdir, "zy_voice_%d.mp3" % int(time.time()))
    if _tts_one(text, TTS_VOICES["narrator"], out, rate):
        return out
    print("  配音生成失败", flush=True)
    return None


def _build_dubbing(story, vdur, outdir, shots=None):
    """生成「人物对白 + 极简旁白」配音：逐镜写对白、覆盖剧情全部关键节点，多角色音色。失败返回 None。"""
    if not vdur or vdur <= 0:
        return None
    # 放大到 4.5 字/秒给足覆盖空间；最多不超 6 字/秒避免念太快
    budget = min(max(40, int(vdur * 4.5)), int(vdur * 6.0))
    lines = None
    shot_hint = ""
    if shots:
        shot_hint = "剧情分为以下 %d 个镜头，每个镜头至少要有一句对白或解说：\n" % len(shots)
        for i, sh in enumerate(shots):
            shot_hint += "  镜头%d: %s\n" % (i + 1, sh[:60])
    try:
        body = json.dumps({"model": "openai", "messages": [{"role": "user", "content":
            "你是短剧配音编剧。把剧情改成配音脚本，让人物自己说对白，旁白只补最少必要信息。"
            "硬性要求：1)只输出JSON数组，元素形如 {\"v\":\"narrator|male|female|young\",\"t\":\"台词\"}；"
            "2)必须含至少1句人物对白；3)所有台词总字数(不含标点)不超过%d字；"
            "4)台词口语化、短促有力，适合%d秒短视频；5)必须覆盖剧情全部关键节点，不得只讲开头；"
            "6)只输出JSON，不要解释。\n%s剧情全文：%s"
            % (budget, int(vdur), shot_hint, story)}]}).encode()
        req = urllib.request.Request("https://text.pollinations.ai/openai",
                                     data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            text = json.loads(r.read().decode())["choices"][0]["message"]["content"]
        m = re.search(r"\[.*\]", text, re.S)
        items = json.loads(m.group(0))
        lines = []
        for it in items:
            v = (it.get("v") if isinstance(it, dict) else "narrator") or "narrator"
            t = (it.get("t") if isinstance(it, dict) else "") or ""
            t = t.strip()
            if t and v in TTS_VOICES:
                lines.append((v, t))
    except Exception as e:
        print("  配音脚本生成失败(退化旁白):", e, flush=True)
        return None
    if not lines:
        return None
    # 逐句 TTS
    segs = []
    base = int(time.time())
    for i, (v, t) in enumerate(lines):
        seg = os.path.join(outdir, "zy_seg_%d_%d.mp3" % (base, i))
        if not _tts_one(t, TTS_VOICES[v], seg):
            return None
        segs.append(seg)
        print("  对白[%s]: %s" % (v, t[:30]), flush=True)
    if len(segs) == 1:
        return segs[0]
    # 多句拼接
    out = os.path.join(outdir, "zy_dub_%d.mp3" % base)
    lst = out + ".txt"
    with open(lst, "w") as f:
        for s in segs:
            f.write("file '%s'\n" % s)
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                        "-i", lst, "-c", "copy", out], check=True, timeout=120)
        if os.path.exists(out) and os.path.getsize(out) > 1000:
            return out
    except Exception:
        pass
    return None


def drama_cloud(oid, story):
    """快版短剧：优先用客户在下单页确认/修改的分镜；没有则 AI 拆镜 → 逐镜云引擎出片 → 拼接。失败返回 None。"""
    shots, story = _extract_confirmed_shots(story)
    if shots is None:
        shots = llm_split(story, 3)
    else:
        print("  使用客户确认的 %d 镜分镜（跳过自动拆镜）" % len(shots), flush=True)
    # 让画面出现人物说话神态 + 拉近镜头（中近景/特写），配合人物对白配音
    shots = [s.rstrip("，。. ") + "，人物中近景或特写，开口说话神态，表情生动" for s in shots]
    print("  快版短剧 %d 镜:" % len(shots), flush=True)
    for i, sp in enumerate(shots):
        print("  镜头%d/%d: %s" % (i + 1, len(shots), sp[:80]), flush=True)
    clips = []
    for i, sp in enumerate(shots):
        print("  镜头%d/%d 出片..." % (i + 1, len(shots)), flush=True)
        r = cloud_video("%s_kj%d" % (oid, i), sp)
        if r is None:
            print("  第%d镜云出片失败，中止" % (i + 1), flush=True)
            return None
        print("  镜头%d/%d 完成" % (i + 1, len(shots)), flush=True)
        clips.append(r[0])
    if not clips:
        return None
    if len(clips) == 1:
        dst = clips[0]
    else:
        dst = os.path.join(TMP, "zy_%s.mp4" % oid)
        concat_clips(clips, dst)
    print("  快版短剧成片:", dst, flush=True)
    try:
        vdur = _media_duration(dst)
        # 优先：人物对白 + 极简旁白（字数贴合时长，多角色音色，不啰嗦）
        vpath = _build_dubbing(story, vdur, os.path.dirname(dst), shots=shots)
        # 退化：单旁白，字数按时长收紧，避免配音拖尾被切
        if not vpath:
            budget = max(18, int((vdur or 15) * 3.6))
            vtext = story if len(story) <= budget else story[:budget]
            vpath = _voice_narrate(vtext, os.path.dirname(dst))
        if vpath:
            # 让配音自动贴合视频时长：音频比视频长就加速，保证视频结束前念完
            adur = _media_duration(vpath)
            atempo = 1.0
            if vdur and adur and adur > vdur:
                atempo = min(adur / vdur, 2.0)   # 最多 2 倍速，避免太失真
            voiced = (dst[:-4] if dst.lower().endswith(".mp4") else dst) + "_v.mp4"
            if atempo > 1.0:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", dst, "-i", vpath,
                                "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                                "-filter:a", "atempo=%.4f" % atempo, "-c:a", "aac",
                                "-shortest", voiced], check=True, timeout=180)
                print("  配音加速 x%.2f 贴合视频（视频 %.1fs / 音频 %.1fs）"
                      % (atempo, vdur, adur), flush=True)
            else:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", dst, "-i", vpath,
                                "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                                "-shortest", voiced], check=True, timeout=180)
            if os.path.exists(voiced) and os.path.getsize(voiced) > 0:
                dst = voiced
                print("  已加 AI 配音", flush=True)
    except Exception as e:
        print("  配音跳过:", e, flush=True)
    return dst, "mp4"


def _wechat_playable(path):
    """H.264 + yuv420p 才能被微信/手机相册当视频直接播放，否则只显示成文件。"""
    try:
        p = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=codec_name,pix_fmt",
             "-of", "default=nw=1:nk=1", path],
            capture_output=True, text=True, timeout=30)
        v = [x.strip() for x in p.stdout.splitlines() if x.strip()]
        return len(v) >= 2 and v[0] == "h264" and v[1] in ("yuv420p", "yuvj420p")
    except Exception:
        return False


def _shrink_video(path, target=1800000):
    """压到 720p 再传；同时统一转成微信能直接播放的 H.264+yuv420p。"""
    try:
        if not os.path.exists(path):
            return path
        orig = os.path.getsize(path)
    except Exception:
        return path
    if orig <= target and _wechat_playable(path):
        return path
    base = path[:-4] if path.lower().endswith(".mp4") else path
    out = base + "_wx.mp4"
    for crf in (28, 32, 36):
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", path,
                 "-vf", "scale=-2:720", "-c:v", "libx264",
                 "-profile:v", "main", "-pix_fmt", "yuv420p",
                 "-crf", str(crf), "-preset", "veryfast",
                 "-c:a", "aac", "-b:a", "128k",
                 "-movflags", "+faststart", out],
                check=True, timeout=240)
            if os.path.exists(out) and os.path.getsize(out) > 0:
                sz = os.path.getsize(out)
                print("  压缩视频 crf%d: %d -> %d 字节" % (crf, orig, sz), flush=True)
                if orig <= target or sz <= target:
                    return out
        except Exception as e:
            print("  压缩失败 crf%d: %s" % (crf, e), flush=True)
    return out if os.path.exists(out) and os.path.getsize(out) > 0 else path


def _save_local(oid, path, ext):
    """出片后立刻存一份到手机本地。服务器临时文件会被清理，手机里的才永久。"""
    import shutil
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        cands = ["/sdcard/Download/智影成片",
                 os.path.expanduser("~/storage/downloads/智影成片"),
                 os.path.join(here, "成片")]
        dst_dir = None
        for d in cands:
            try:
                os.makedirs(d, exist_ok=True)
                t = os.path.join(d, ".w")
                with open(t, "w") as f:
                    f.write("1")
                os.remove(t)
                dst_dir = d
                break
            except Exception:
                continue
        if not dst_dir:
            print("  本地保存失败：没有可写目录", flush=True)
            return None
        dst = os.path.join(dst_dir, "%s.%s" % (oid, ext))
        shutil.copyfile(path, dst)
        print("  已存到手机：%s（%.1fMB）" % (dst, os.path.getsize(dst) / 1048576.0), flush=True)
        return dst
    except Exception as e:
        print("  本地保存失败:", e, flush=True)
        return None


def upload(base, token, order_id, file_path, ext, tries=3):
    if ext in ("mp4", "mov", "webm", "m4v") and not file_path.endswith("_wx.mp4"):
        file_path = _shrink_video(file_path)
    with open(file_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    last = None
    for i in range(tries):
        try:
            return http_json(
                base + "/api/tasks/%s/result" % order_id,
                {"base64": b64, "ext": ext},
                token=token,
                timeout=180,
            )
        except Exception as e:
            last = e
            print("  回传失败(%d/%d): %s" % (i + 1, tries, e), flush=True)
            if i < tries - 1:
                time.sleep(5)
    raise last


def process(base, token, task, mock):
    oid = task["id"]
    kind = task["kind"]
    prompt = task["prompt"]
    print("[%s] %s: %s" % (oid, kind, prompt[:60]), flush=True)
    if mock:
        path, ext = mock_image(oid) if kind == "image" else mock_video(oid)
    elif kind == "video":
        if prompt.startswith(("【快剧】", "【慢剧】")):
            clean = prompt
            for _pfx in ("【快剧】", "【慢剧】"):
                if clean.startswith(_pfx):
                    clean = clean[len(_pfx):].strip() or clean
            r = drama_cloud(oid, clean)
            if r is None:
                raise RuntimeError("短剧云生成失败，请稍后重试或联系客服")
            path, ext = r
        else:
            tkey, tbody = parse_template(prompt)
            r = None
            if tkey:
                r = template_video(oid, tkey, tbody)
                if r is None:
                    print("  模板流水线失败，落回普通视频", flush=True)
                    prompt = tbody or prompt
            if r is None:
                r = cloud_video(oid, prompt)
            if r is None:
                print("  云引擎不可用，落回本地车间", flush=True)
                r = real_video(oid, prompt)
            path, ext = r
    elif kind == "drama":
        clean = prompt
        for pfx in ("【快剧】", "【慢剧】"):
            if clean.startswith(pfx):
                clean = clean[len(pfx):].strip() or clean
        r = drama_cloud(oid, clean)
        if r is None:
            raise RuntimeError("短剧云生成失败，请稍后重试或联系客服")
        path, ext = r
    else:
        if prompt.startswith("【快图】"):
            clean = prompt[len("【快图】"):].strip() or prompt
            r = cloud_image(oid, clean)
            if r is None:
                raise RuntimeError("云出图失败，请重试")
        else:
            clean = prompt
            if prompt.startswith("【原创】"):
                clean = prompt[len("【原创】"):].strip() or prompt
            r = real_image(oid, clean)
            if r is None:
                raise RuntimeError("本地出图失败（手机 ComfyUI 未就绪），请稍后重试")
        path, ext = r
    if ext in ("mp4", "mov", "webm", "m4v"):
        path = _shrink_video(path)
    _save_local(oid, path, ext)
    r = upload(base, token, oid, path, ext)
    print("  回传完成 ->", r.get("order", {}).get("resultUrl"), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=os.environ.get("ZY_BASE", "http://127.0.0.1:8000"))
    ap.add_argument("--token", default=os.environ.get("ZY_TOKEN", "zhiying888"))
    ap.add_argument("--interval", type=int, default=5)
    ap.add_argument("--mock", action="store_true", help="用 ffmpeg 假出图，验证链路")
    ap.add_argument("--once", action="store_true", help="只处理一轮就退出")
    args = ap.parse_args()
    base = args.base.rstrip("/")

    print("轮询", base, "mock=" + str(args.mock), flush=True)
    print("ZP_TOKEN:", "已设置" if ZP_TOKEN else "❌未设置——云出图/云出片都会失败", flush=True)
    while True:
        try:
            r = http_json(base + "/api/claim", {}, token=args.token)
            if r is None:
                time.sleep(args.interval)
                continue
            task = r.get("task")
            if task:
                try:
                    process(base, args.token, task, args.mock)
                except Exception as e:
                    print("  失败:", e, flush=True)
                    try:
                        http_json(base + "/api/tasks/%s/fail" % task["id"],
                                  {"error": str(e)[:400]}, token=args.token)
                    except Exception as e2:
                        print("  回传失败状态也失败:", e2, flush=True)
            else:
                print(".", end="", flush=True)
        except urllib.error.URLError as e:
            print("\n连不上后端:", e, flush=True)
        except Exception as e:
            print("\n异常:", e, flush=True)
        if args.once:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
