#!/usr/bin/env python3
# 第3步：把识别文本改写成"分镜脚本"（免费公共 AI，失败自动本地拆分）
# 用法: s3_rewrite.py [工作目录=~/vidwork/flow]
import json, os, re, sys, time, urllib.parse, urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/vidwork/flow")
TXT = os.path.join(BASE, "transcript.txt")
OUT = os.path.join(BASE, "script.json")
MAX_SHOTS = 5

SYS = (
    "你是短视频编导。根据用户提供的口播文本，改写成一条原创竖屏短视频的分镜脚本。"
    "只输出严格 JSON，不要解释、不要代码块。格式："
    '{"title":"标题","shots":[{"voice":"这一镜的中文旁白，不超过40字",'
    '"prompt_en":"英文画面提示词，描述具体场景/人物/光线，不要人物特写脸部"}]}'
    "要求：镜头数 3-5 个；旁白必须是重写后的新内容，不要照抄原文；prompt_en 只写画面，不带文字。"
)


def ask_ai(text):
    """免费公共通道，免 Key。失败抛异常。"""
    msg = [
        {"role": "system", "content": SYS},
        {"role": "user", "content": "口播原文：\n" + text[:1200]},
    ]
    body = json.dumps({"model": "openai", "messages": msg, "temperature": 0.8}).encode()
    req = urllib.request.Request(
        "https://text.pollinations.ai/openai", data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=90) as r:
        data = json.loads(r.read().decode())
    content = data["choices"][0]["message"]["content"]
    return content


def pick_json(s):
    s = s.strip()
    s = re.sub(r"^```(?:json)?|```$", "", s, flags=re.M).strip()
    i, j = s.find("{"), s.rfind("}")
    if i < 0 or j <= i:
        raise ValueError("没找到 JSON")
    return json.loads(s[i:j + 1])


def local_split(text):
    """AI 不可用时的兜底：按句切分，画面提示写成通用氛围。"""
    parts = [p.strip() for p in re.split(r"[。！？!?\n]+", text) if p.strip()]
    if not parts:
        parts = ["这是一段需要重新创作的口播内容"]
    k = min(MAX_SHOTS, max(3, len(parts)))
    step = max(1, len(parts) // k)
    shots = []
    for n in range(k):
        seg = "，".join(parts[n * step:(n + 1) * step]) or parts[min(n, len(parts) - 1)]
        shots.append({
            "voice": seg[:40],
            "prompt_en": "cinematic vertical short video background, soft natural light, "
                         "clean composition, shallow depth of field, no text",
        })
    return {"title": "原创短片", "shots": shots}


def main():
    if not os.path.exists(TXT):
        print("[s3] 没有 transcript.txt。可以先手工写一段文本放进去，再重跑本步。")
        sys.exit(1)
    text = open(TXT, encoding="utf-8", errors="ignore").read().strip()
    if not text:
        print("[s3] transcript.txt 是空的")
        sys.exit(1)

    data = None
    for attempt in range(1, 3):
        try:
            data = pick_json(ask_ai(text))
            if not data.get("shots"):
                raise ValueError("shots 为空")
            print("[s3] AI 改写成功")
            break
        except Exception as e:
            print("[s3] 第 %d 次调用失败: %s" % (attempt, e))
            data = None
            time.sleep(2)

    if data is None:
        print("[s3] AI 不在线，用本地拆分兜底（画面提示为通用氛围，可手动改 script.json）")
        data = local_split(text)

    shots = []
    for s in data.get("shots", [])[:MAX_SHOTS]:
        v = str(s.get("voice", "")).strip()
        p = str(s.get("prompt_en", "")).strip()
        if v:
            shots.append({"voice": v[:60], "prompt_en": p or "cinematic still, soft light"})
    data["shots"] = shots
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("[s3] ok  %s  共 %d 镜" % (OUT, len(shots)))
    for i, s in enumerate(shots, 1):
        print("   %d. %s" % (i, s["voice"]))


if __name__ == "__main__":
    main()
