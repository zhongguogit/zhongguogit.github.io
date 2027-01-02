#!/usr/bin/env python3
"""把 sitemap.xml 里的地址一次性提交给 IndexNow（Bing / Yandex 等共用）。
用法：python3 partner/tools/indexnow.py
不改任何页面，只发一次 HTTP POST。
"""
import json, re, sys, urllib.request, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
HOST = "zhongguogit.github.io"


def main() -> int:
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    urls = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", sm)
    urls = [u for u in urls if u.startswith(f"https://{HOST}/")]
    keys = [p for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}\.txt", p.name)]
    if not keys:
        print("找不到 <key>.txt，先放一个 32 位十六进制命名的文件在仓库根目录")
        return 1
    key = keys[0].stem
    payload = {"host": HOST, "key": key, "keyLocation": f"https://{HOST}/{key}.txt", "urlList": urls}
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"提交 {len(urls)} 条，HTTP {r.status}")
            return 0 if r.status < 300 else 1
    except Exception as e:
        print(f"提交失败：{e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
