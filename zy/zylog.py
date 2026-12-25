#!/usr/bin/env python3
# 智影记录分类器：读 /workspace/log.txt，自动按类拆分并生成总记录。
# 源文件格式：@日期|分类|状态|标题，下接若干行正文，空行分隔。
import os, re, collections

SRC = "/workspace/log.txt"
OUT = "/workspace/.pages3/zy"
NAMES = {"page": "下单页", "worker": "手机worker", "backend": "订单后端",
         "tool": "记录工具", "decision": "产品决策", "fault": "故障"}
STATES = {"done": "已完成", "todo": "待办"}

raw = open(SRC, encoding="utf-8").read()
blocks = [b.strip() for b in raw.split("\n@") if b.strip()]
entries = []
for b in blocks:
    if not b.startswith("@"):
        b = "@" + b
    head, *body = b.splitlines()
    m = re.match(r"@(\d{4}-\d{2}-\d{2})\|(\w+)\|(\w+)\|(.+)", head.strip())
    if not m:
        raise SystemExit("格式错误: " + head[:60])
    d, cat, st, title = m.groups()
    entries.append(dict(date=d, cat=cat, state=st, title=title, body="\n".join(body).strip()))

def render(items):
    out = []
    for e in items:
        out.append("【%s】%s · %s · %s" % (NAMES.get(e["cat"], e["cat"]), e["date"],
                                          STATES.get(e["state"], e["state"]), e["title"]))
        if e["body"]:
            out.append(e["body"])
        out.append("")
    return "\n".join(out).rstrip() + "\n"

by_cat = collections.defaultdict(list)
for e in entries:
    by_cat[e["cat"]].append(e)

for cat, items in by_cat.items():
    open(os.path.join(OUT, "log_%s.txt" % cat), "w", encoding="utf-8").write(render(items))

todo = [e for e in entries if e["state"] == "todo"]
open(os.path.join(OUT, "todo.txt"), "w", encoding="utf-8").write(render(todo))
open(os.path.join(OUT, "changelog.txt"), "w", encoding="utf-8").write(render(entries))

print("条目 %d，分类 %s，待办 %d" % (len(entries), ",".join(sorted(by_cat)), len(todo)))
