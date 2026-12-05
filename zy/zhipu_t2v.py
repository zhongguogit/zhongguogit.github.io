#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 智影·云引擎（智谱清影版）v0.1 —— CogVideoX T2V 客户端
# 用法: ZP_TOKEN=xxx python3 zhipu_t2v.py "提示词" [输出目录]
# 红线: 令牌只走环境变量或手动输入，绝不写进本文件/公开仓库
import os, sys, time, json, urllib.request, urllib.error, pathlib

API   = "https://open.bigmodel.cn/api/paas/v4"
MODEL = os.environ.get("ZP_MODEL", "cogvideox-flash")  # 最便宜档

def _req(method, path, token, data=None):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": "Bearer " + token,
                 "Content-Type": "application/json"},
        method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())

def main():
    prompt = sys.argv[1] if len(sys.argv) > 1 else \
        "A blonde female spy fires a gun in close-up."
    outdir = sys.argv[2] if len(sys.argv) > 2 else \
        os.path.expanduser("~/vidwork/cloud")
    token = os.environ.get("ZP_TOKEN") or input("粘贴智谱API密钥: ").strip()
    pathlib.Path(outdir).mkdir(parents=True, exist_ok=True)

    print(f"[云引擎] 提交: {MODEL} | {prompt[:40]}...")
    try:
        r = _req("POST", "/videos/generations", token,
                 {"model": MODEL, "prompt": prompt})
    except urllib.error.HTTPError as e:
        sys.exit(f"提交失败 HTTP {e.code}: {e.read().decode()[:300]}")

    raw = json.dumps(r, ensure_ascii=False)
    print("[提交返回]", raw[:300])
    task = r.get("id") or r.get("task_id")

    vid, t0 = None, time.time()
    while task and not vid and time.time() - t0 < 900:
        time.sleep(15)
        try:
            s = _req("GET", f"/async-result/{task}", token)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                try: s = _req("GET", f"/videos/generations/{task}", token)
                except Exception as e2:
                    print(f"[{int(time.time()-t0)}s] 轮询出错: {e2}"); continue
            else:
                print(f"[{int(time.time()-t0)}s] 轮询出错 HTTP {e.code}"); continue
        status = str(s.get("task_status") or s.get("status") or "")
        print(f"[{int(time.time()-t0)}s] 状态: {status}")
        vr = s.get("video_result") or []
        if vr and vr[0].get("url"):
            vid = vr[0]["url"]; break
        if status.upper() in ("FAIL", "FAILED"):
            sys.exit("任务失败: " + json.dumps(s, ensure_ascii=False)[:300])

    if not vid:
        sys.exit("未拿到视频URL。把上面原始返回整段发给沙箱对字段。")

    out = os.path.join(outdir, time.strftime("zp_%Y%m%d_%H%M%S") + ".mp4")
    urllib.request.urlretrieve(vid, out)
    print(f"[完成] {out}  耗时{int(time.time()-t0)}秒")

if __name__ == "__main__":
    main()
