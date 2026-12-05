#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智影 AI · 无人值守推广内容工厂
每次运行：选题 -> 出图 -> 排版 -> 生成文案 -> 更新作品墙 / RSS / JSON
不登录任何平台账号，不自动发抖音/小红书，零封号风险。
"""
import os, sys, json, html, time, random, string, datetime, urllib.request, subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
FP = "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKsc-Bold.otf"
ZP_TOKEN = os.environ.get("ZP_TOKEN", "").strip()
REF_CODE = os.environ.get("PROMO_REF_CODE", "").strip().upper()
SITE = "https://zhongguogit.github.io"
ORDER_URL = SITE + "/zy/"

STATE = os.path.join(ROOT, "state.json")
POSTS = os.path.join(ROOT, "posts.json")
INDEX = os.path.join(ROOT, "index.html")
FEED = os.path.join(ROOT, "feed.xml")

TOPICS = [
    {"slug": "laozhaopian", "title": "爸妈也曾年轻过", "sub": "把老照片修回清晰的彩色",
     "price": "老照片修复 3 元起", "cta": "先看效果，满意再付",
     "prompt": "电影感画面：一双苍老的手捧着一张发黄模糊的老照片，照片里是一对年轻的中国父母，暖色灯光，木桌，情感细腻，竖版，超写实，高细节"},
    {"slug": "guzhuang", "title": "你也能演古装大片", "sub": "一张自拍，进剧当主角",
     "price": "古装写真 2 元起", "cta": "先看效果，满意再付",
     "prompt": "电影感画面：一位中国古装侠客站在城墙上，黄昏逆光，披风被风吹起，远处群山，金色光线，史诗感，竖版，超写实"},
    {"slug": "baobao", "title": "孩子的童年只有一次", "sub": "把宝宝做成古风小主角",
     "price": "宝宝写真 2 元起", "cta": "先看效果，满意再付",
     "prompt": "温暖画面：一个可爱的中国宝宝穿着精致的古风小汉服，坐在桃花树下，花瓣飘落，柔和晨光，治愈感，竖版，超写实"},
    {"slug": "mendian", "title": "你的店也能上广告", "sub": "一条能发门店的视频",
     "price": "门店视频 10 元/条", "cta": "今晚就能发",
     "prompt": "电影感画面：夜色中的中国街边小店，暖黄灯光从玻璃门透出，店主站在门口微笑，招牌明亮，烟火气，竖版，超写实"},
    {"slug": "duanju", "title": "把你的故事拍成短剧", "sub": "一句话拆成六个分镜",
     "price": "一键短剧 30 元/部", "cta": "约 40 分钟出片",
     "prompt": "电影感画面：雨夜的中国古镇街头，一位撑着油纸伞的女子回头，灯笼暖光倒映在青石板上，故事感，竖版，超写实"},
    {"slug": "xiutu", "title": "照片里的多余东西", "sub": "一键去掉，不留痕迹",
     "price": "修图 3 元/张起", "cta": "先看效果，满意再付",
     "prompt": "极简对比画面：一张干净的中国家庭合影放在木桌上，旁边是修图工具和一杯茶，柔和自然光，整洁温馨，竖版，超写实"},
    {"slug": "jieri", "title": "节日祝福不用愁", "sub": "一张图替你说话",
     "price": "节日海报 3 元起", "cta": "当天交付",
     "prompt": "节日氛围画面：中国红灯笼和金色烟花下的庭院，桌上摆着月饼和茶，温暖喜庆，竖版，超写实，高细节"},
    {"slug": "fenghuang", "title": "一句话，变成一部剧", "sub": "不会写词也能出片",
     "price": "快图 2 元/张", "cta": "10 秒出图，先看效果",
     "prompt": "史诗画面：金色凤凰从云层中飞出，下方是古老的中国城池，金光万丈，气势磅礴，竖版，超写实，高细节"},
]


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def gen_ref():
    if REF_CODE:
        return REF_CODE
    A = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "ZY" + "".join(random.choice(A) for _ in range(6))


def fetch_image(prompt):
    if not ZP_TOKEN:
        return None
    try:
        body = json.dumps({"model": "cogview-3-flash", "prompt": prompt, "size": "768x1344"}).encode()
        req = urllib.request.Request(
            "https://open.bigmodel.cn/api/paas/v4/images/generations",
            data=body,
            headers={"Authorization": "Bearer " + ZP_TOKEN, "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.loads(r.read().decode())
        url = data["data"][0]["url"]
        tmp = os.path.join(ROOT, ".tmp_image")
        urllib.request.urlretrieve(url, tmp)
        return Image.open(tmp).convert("RGB")
    except Exception as e:
        print("image failed:", e, file=sys.stderr)
        return None


def fallback_image(seed):
    """无 token 或出图失败时的兜底，保证无人值守不断更。"""
    W, H = 768, 1344
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    palettes = [((26, 30, 46), (120, 82, 40)), ((34, 24, 24), (150, 60, 40)), ((18, 32, 36), (40, 110, 100))]
    c1, c2 = palettes[seed % len(palettes)]
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)))
    random.seed(seed)
    for _ in range(28):
        r = random.randint(30, 130)
        x, y = random.randint(0, W), random.randint(0, H)
        d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 230, 180), width=2)
    return img


def compose(img, topic, ref, date_text):
    W = 768
    img = ImageOps.fit(img, (W, 1344), method=Image.LANCZOS)
    top, bottom = 300, 300
    cv = Image.new("RGB", (W, 1344 + top + bottom), (12, 12, 14))
    cv.paste(img, (0, top))
    d = ImageDraw.Draw(cv)
    gold = (242, 201, 100)
    white = (245, 245, 245)
    grey = (188, 188, 188)
    faint = (140, 140, 140)

    def fit(text, maxw, start):
        s = start
        while s > 16:
            f = ImageFont.truetype(FP, s)
            if d.textlength(text, font=f) <= maxw:
                return f
            s -= 2
        return ImageFont.truetype(FP, 16)

    def center(text, font, y, fill):
        w = d.textlength(text, font=font)
        d.text(((W - w) / 2, y), text, font=font, fill=fill)

    center(topic["title"], fit(topic["title"], W * 0.9, 64), 32, white)
    center(topic["sub"], fit(topic["sub"], W * 0.9, 34), 122, grey)
    center("智影 AI · 一部手机就是一座工厂", fit("智影 AI · 一部手机就是一座工厂", W * 0.9, 28), 196, gold)

    y0 = 1344 + top
    center(topic["price"], fit(topic["price"], W * 0.92, 46), y0 + 24, gold)
    center(topic["cta"], fit(topic["cta"], W * 0.92, 30), y0 + 98, white)
    link = "zhongguogit.github.io/zy/" + ("?ref=" + ref if ref else "")
    center(link, fit(link, W * 0.92, 23), y0 + 156, grey)
    center(date_text + " · 每日自动更新 · 转发带客，成交计佣", fit(date_text + " · 每日自动更新 · 转发带客，成交计佣", W * 0.92, 20), y0 + 206, faint)
    return cv


def caption_for(topic, ref):
    link = ORDER_URL + ("?ref=" + ref if ref else "")
    return "%s。%s，%s。%s：%s" % (topic["title"], topic["sub"], topic["price"], topic["cta"], link)


def build_site(posts):
    esc = html.escape
    ref = posts[0].get("ref", "") if posts else ""
    cards = []
    for p in posts:
        cards.append("""
    <article class="post">
      <img src="%(img)s" alt="%(title)s" loading="lazy">
      <div class="body">
        <h2>%(title)s</h2>
        <p class="sub">%(sub)s</p>
        <div class="row"><span class="price">%(price)s</span><button class="copy" data-text="%(cap)s">复制文案</button></div>
      </div>
    </article>""" % {
            "img": esc(p["image"]), "title": esc(p["title"]), "sub": esc(p["sub"]),
            "price": esc(p["price"]), "cap": esc(p["caption"]),
        })
    cards_html = "\n".join(cards) if cards else '<p class="empty">还没有内容，运行 worker.py 生成第一批。</p>'
    doc = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>智影 AI · 每日推广素材 · 成交计佣</title>
<meta name="description" content="智影 AI 每日自动更新的推广海报与文案，带专属返佣链接。转发带客，成交才计佣，零封号风险。">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="%(site)s/zhiying/promo/">
<meta property="og:type" content="website">
<meta property="og:title" content="智影 AI · 每日推广素材">
<meta property="og:description" content="每天自动出图配文案，带专属返佣链接。转发带客，成交计佣。">
<style>
  :root{--bg:#f4ecdc;--ink:#2b211b;--ink2:#6b5b4a;--seal:#b23a30;--line:#d8c6a6;--card:#fffdf7}
  *{box-sizing:border-box}
  body{margin:0;background:radial-gradient(circle at 15%% 0%%,#fbf6ea 0%%,transparent 55%%),var(--bg);color:var(--ink);
       font:15px/1.7 system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;padding:18px 14px 46px}
  .wrap{max-width:980px;margin:0 auto}
  .top{font-size:12.5px;margin-bottom:12px}
  .top a{color:var(--seal);text-decoration:none}
  h1{font-size:clamp(21px,5vw,27px);margin:6px 0 6px;letter-spacing:.06em}
  .lead{font-size:13px;color:var(--ink2);line-height:1.8;margin:0 0 6px}
  .badges{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 4px}
  .badges span{font-size:11.5px;border:1px solid var(--line);background:var(--card);border-radius:999px;padding:4px 11px;color:var(--ink2)}
  .grid{display:grid;grid-template-columns:repeat(2,1fr);gap:12px;margin-top:14px}
  .post{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;box-shadow:0 8px 20px rgba(80,60,35,.08)}
  .post img{display:block;width:100%%;height:auto}
  .body{padding:11px 12px 13px}
  .post h2{font-size:15px;margin:0}
  .sub{font-size:12px;color:var(--ink2);margin:4px 0 9px}
  .row{display:flex;align-items:center;justify-content:space-between;gap:8px}
  .price{font-size:13px;color:var(--seal);font-weight:700}
  .copy{border:1px solid var(--seal);background:transparent;color:var(--seal);border-radius:8px;padding:6px 11px;font:inherit;font-size:12px;cursor:pointer}
  .copy:hover{background:var(--seal);color:#fff}
  .empty{color:var(--ink2);font-size:13px}
  .foot{text-align:center;font-size:11.5px;color:var(--ink2);line-height:1.9;margin-top:20px}
  .foot a{color:var(--seal);text-decoration:none}
  @media(max-width:640px){.grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="wrap">
  <div class="top"><a href="../">← 智影 AI</a> · <a href="%(order)s">下单页</a> · <a href="%(agent)s">代理招募</a></div>
  <h1>智影 AI · 每日推广素材</h1>
  <p class="lead">系统每天自动选题、出图、配文案，并带上专属返佣链接。转发即赚，不用登录任何平台账号，零封号风险。</p>
  <div class="badges"><span>每天自动更新</span><span>转发 30%% 佣金</span><span>不碰平台账号</span><span>专属码 %(ref)s</span></div>
  <div class="grid">%(cards)s</div>
  <p class="foot">找不到灵感？打开 <a href="%(pharm)s">灵感药铺</a> 抓提示词 · 想学短视频？<a href="%(agent)s">申请做代理</a></p>
</div>
<script>
document.addEventListener("click", function(e){
  var b = e.target.closest(".copy"); if(!b) return;
  var t = b.getAttribute("data-text") || "";
  function ok(){ var o=b.textContent; b.textContent="已复制"; setTimeout(function(){b.textContent=o;},1400); }
  if(navigator.clipboard && navigator.clipboard.writeText){ navigator.clipboard.writeText(t).then(ok, fallback); }
  else fallback();
  function fallback(){ var x=document.createElement("textarea"); x.value=t; document.body.appendChild(x); x.select(); document.execCommand("copy"); x.remove(); ok(); }
});
</script>
</body>
</html>
""" % {
        "site": SITE, "order": ORDER_URL, "agent": SITE + "/zy/agent.html",
        "pharm": SITE + "/zy/prompt_pharmacy.html", "cards": cards_html, "ref": esc(ref),
    }
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(doc)


def build_feed(posts):
    esc = html.escape
    items = []
    for p in posts[:30]:
        pub = p.get("iso", "")
        items.append("""    <item>
      <title>%s</title>
      <link>%s/zhiying/promo/%s</link>
      <description>%s</description>
      <enclosure url="%s/zhiying/promo/%s" type="image/jpeg"/>
      <pubDate>%s</pubDate>
      <guid>%s/zhiying/promo/%s</guid>
    </item>""" % (
            esc(p["title"]), SITE, esc(p["image"]), esc(p["caption"]),
            SITE, esc(p["image"]), pub, SITE, esc(p["image"]),
        ))
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
  <title>智影 AI · 每日推广素材</title>
  <link>%s/zhiying/promo/</link>
  <description>每天自动更新的智影 AI 推广海报与文案，带专属返佣链接。</description>
  <language>zh-CN</language>
%s
</channel></rss>
""" % (SITE, "\n".join(items))
    with open(FEED, "w", encoding="utf-8") as f:
        f.write(xml)


def git_push():
    if os.environ.get("PROMO_PUSH", "") != "1":
        return
    try:
        subprocess.run(["git", "-C", ROOT, "add", "-A"], check=True)
        subprocess.run(["git", "-C", ROOT, "commit", "-m", "promo: 自动更新每日推广素材"], check=False)
        subprocess.run(["git", "-C", ROOT, "push"], check=False)
        print("pushed")
    except Exception as e:
        print("push failed:", e, file=sys.stderr)


def main():
    count = 1
    if "--count" in sys.argv:
        try:
            count = max(1, int(sys.argv[sys.argv.index("--count") + 1]))
        except Exception:
            count = 1

    state = load_json(STATE, {"seq": 0})
    posts = load_json(POSTS, [])
    ref = REF_CODE or state.get("ref") or gen_ref()
    state["ref"] = ref

    for _ in range(count):
        seq = int(state.get("seq", 0))
        topic = TOPICS[seq % len(TOPICS)]
        state["seq"] = seq + 1
        now = datetime.datetime.now()
        stamp = now.strftime("%Y%m%d-%H%M%S")
        fname = "%s-%s.jpg" % (stamp, topic["slug"])
        img = fetch_image(topic["prompt"]) or fallback_image(seq)
        date_text = now.strftime("%Y-%m-%d")
        poster = compose(img, topic, ref, date_text)
        poster.save(os.path.join(ROOT, fname), quality=88, optimize=True)

        posts.insert(0, {
            "image": fname,
            "title": topic["title"],
            "sub": topic["sub"],
            "price": topic["price"],
            "cta": topic["cta"],
            "ref": ref,
            "date": now.strftime("%Y-%m-%d %H:%M"),
            "iso": now.strftime("%a, %d %b %Y %H:%M:%S +0800"),
            "caption": caption_for(topic, ref),
        })
        print("generated", fname)

    save_json(STATE, state)
    save_json(POSTS, posts)
    build_site(posts)
    build_feed(posts)
    git_push()
    print("done: %d posts, total %d" % (count, len(posts)))


if __name__ == "__main__":
    main()
