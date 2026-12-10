#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 智影·Agnes 云引擎 v0.1 —— agnes-video-2.5-flash 客户端
# 用法: AGNES_API_KEY=xxx python3 agnes_t2v.py "提示词" [输出目录]
# 红线: 令牌只走环境变量或手动输入，绝不写进本文件/公开仓库
import os, sys, time, json, urllib.request, urllib.error, urllib.parse, pathlib

BASE   = "https://api.agnes-ai.cn"
MODEL  = "agnes-video-2.5-flash"
ASPECT = os.environ.get("AGNES_ASPECT", "9:16")   # 短剧默认竖屏


def _req(method, url, token, data=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": "Bearer " + token,
                 "Content-Type": "application/json"},
        method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def main():
    prompt = sys.argv[1] if len(sys.argv) > 1 else "雨后的未来城市街道，电影级运镜"
    outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/vidwork/cloud")
    tok = (os.environ.get("AGNES_API_KEY") or "").strip()
    if not tok:
        kp = os.path.expanduser("~/vidwork/.agnes_key")
        if os.path.exists(kp):
            tok = open(kp, encoding="utf-8").read().strip()
    if not tok:
        tok = input("粘贴 Agnes API Key: ").strip()
    pathlib.Path(outdir).mkdir(parents=True, exist_ok=True)

    print(f"[云引擎] 提交: {MODEL} | {prompt[:40]}...", flush=True)
    r, deadline = None, time.time() + 480
    while True:
        try:
            r = _req("POST", BASE + "/v1/videos", tok, {
                "model": MODEL,
                "prompt": prompt,
                "seconds": "5",
                "mode": "text",
                "size": "720P",
                "aspect_ratio": ASPECT,
            })
            break
        except urllib.error.HTTPError as e:
            body = e.read().decode()[:300]
            busy = e.code in (429, 503) or "queue_full" in body
            if busy and time.time() < deadline:
                print(f"队列满({e.code})，60 秒后重试", flush=True)
                time.sleep(60)
                continue
            sys.exit(f"提交失败 HTTP {e.code}: {body}")
        except Exception as e:
            if time.time() < deadline:
                print(f"提交异常: {e}，30 秒后重试", flush=True)
                time.sleep(30)
                continue
            sys.exit(f"提交异常: {e}")

    print("[提交返回]", json.dumps(r, ensure_ascii=False)[:300], flush=True)
    vid = r.get("id") or r.get("video_id") or r.get("task_id")
    if not vid:
        sys.exit("未拿到任务 id")

    query = BASE + "/agnesapi?" + urllib.parse.urlencode(
        {"video_id": vid, "model_name": MODEL})
    url, t0 = None, time.time()
    while time.time() - t0 < 900:
        time.sleep(2)
        try:
            s = _req("GET", query, tok)
        except Exception as e:
            print(f"[{int(time.time()-t0)}s] 轮询出错: {e}", flush=True)
            continue
        status = str(s.get("status") or "")
        print(f"[{int(time.time()-t0)}s] {status} {s.get('progress', '')}", flush=True)
        if status == "completed" and s.get("url"):
            url = s["url"]
            break
        if status.lower() in ("fail", "failed"):
            sys.exit("任务失败: " + json.dumps(s, ensure_ascii=False)[:300])

    if not url:
        sys.exit("超时未出片")

    out = os.path.join(outdir, "agnes_%d.mp4" % int(time.time()))
    urllib.request.urlretrieve(url, out)
    print("[完成]", out, flush=True)


if __name__ == "__main__":
    main()
