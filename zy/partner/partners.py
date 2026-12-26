#!/usr/bin/env python3
# 伙伴系统 v1 —— 独立模块，零第三方依赖，不参与主链
import os, sys, json, hmac, hashlib, secrets, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
KEYS = os.path.join(BASE, "keys")
CARDS = os.path.join(BASE, "cards")
CORE = os.path.join(BASE, "partners.core")
OWNER = os.path.join(KEYS, "owner.key")
PENDING = os.path.join(BASE, "pending.txt")


def readb(p):
    with open(p, "rb") as f:
        return f.read()


def writeb(p, b, mode=0o600):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(b)
    try:
        os.chmod(p, mode)
    except Exception:
        pass


def stream(key, n):
    out = b""
    i = 0
    while len(out) < n:
        out += hashlib.sha256(key + i.to_bytes(8, "big")).digest()
        i += 1
    return out[:n]


def seal(obj, key):
    raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    ks = stream(key, len(raw))
    ct = bytes(a ^ b for a, b in zip(raw, ks))
    return b"ZYP1" + hmac.new(key, ct, hashlib.sha256).digest() + ct


def unseal(blob, key):
    if not blob.startswith(b"ZYP1"):
        sys.exit("不是本系统的密文")
    mac, ct = blob[4:36], blob[36:]
    if not hmac.compare_digest(mac, hmac.new(key, ct, hashlib.sha256).digest()):
        sys.exit("钥匙不对，或文件被改过")
    ks = stream(key, len(ct))
    return json.loads(bytes(a ^ b for a, b in zip(ct, ks)).decode("utf-8"))


def owner_key():
    if not os.path.exists(OWNER):
        sys.exit("先跑: python3 partners.py init")
    return readb(OWNER)


def load():
    if not os.path.exists(CORE):
        return {"rate": 0.2, "ledger": [], "pending": []}
    return unseal(readb(CORE), owner_key())


def save(d):
    writeb(CORE, seal(d, owner_key()))


def cmd_init():
    os.makedirs(KEYS, exist_ok=True)
    if not os.path.exists(OWNER):
        writeb(OWNER, secrets.token_bytes(32))
        print("主人钥匙已生成:", OWNER)
    else:
        print("主人钥匙已存在")
    if not os.path.exists(CORE):
        save({"rate": 0.2, "ledger": [], "pending": []})
        print("空账本已建:", CORE)
    else:
        print("账本已存在")


def cmd_add(pid, name, typ, pts, note):
    d = load()
    d["ledger"].append({
        "id": pid, "name": name, "type": typ, "pts": int(pts), "note": note,
        "date": datetime.date.today().isoformat()})
    save(d)
    print("已记 %s %s 分（%s）" % (pid, pts, typ))


def cmd_dump():
    d = load()
    tot = {}
    for r in d["ledger"]:
        tot.setdefault(r["id"], {"name": r["name"], "pts": 0})
        tot[r["id"]]["pts"] += r["pts"]
        tot[r["id"]]["name"] = r["name"]
    print("入池比例:", d["rate"])
    print("条目数:", len(d["ledger"]), " 伙伴数:", len(tot), " 总分:", sum(v["pts"] for v in tot.values()))
    for k, v in sorted(tot.items(), key=lambda x: -x[1]["pts"]):
        print("  %-12s %-10s %d 分" % (k, v["name"], v["pts"]))
    if d["pending"]:
        print("待审:", len(d["pending"]), "条")


def cmd_genkey(pid):
    p = os.path.join(KEYS, "p_%s.key" % pid)
    if os.path.exists(p):
        print("已存在:", p)
        return
    writeb(p, secrets.token_bytes(32))
    print("伙伴钥匙:", p)
    print("把 id 和这把钥匙交给对方；他只能解自己的凭条。")


def cmd_card(pid):
    d = load()
    rows = [r for r in d["ledger"] if r["id"] == pid]
    if not rows:
        sys.exit("没有该伙伴的记录")
    kp = os.path.join(KEYS, "p_%s.key" % pid)
    if not os.path.exists(kp):
        sys.exit("先跑 genkey %s" % pid)
    card = {"id": pid, "name": rows[0]["name"],
            "pts": sum(r["pts"] for r in rows), "rows": rows}
    out = os.path.join(CARDS, "%s.core" % pid)
    writeb(out, seal(card, readb(kp)), 0o644)
    print("凭条已导出:", out)


def cmd_read(pid):
    out = os.path.join(CARDS, "%s.core" % pid)
    kp = os.path.join(KEYS, "p_%s.key" % pid)
    if not (os.path.exists(out) and os.path.exists(kp)):
        sys.exit("缺凭条或钥匙")
    c = unseal(readb(out), readb(kp))
    print("伙伴:", c["name"], " 累计:", c["pts"], "分")
    for r in c["rows"]:
        print("  %s %-6s %3d分 %s" % (r["date"], r["type"], r["pts"], r["note"]))


def cmd_submit(typ, note):
    os.makedirs(BASE, exist_ok=True)
    with open(PENDING, "a", encoding="utf-8") as f:
        f.write("%s\t%s\t%s\t%s\n" % (
            datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), typ, note, "未审"))
    print("已提交到 pending.txt，等维护者审核。")


def cmd_settle(net):
    d = load()
    tot = {}
    for r in d["ledger"]:
        tot[r["id"]] = tot.get(r["id"], 0) + r["pts"]
    allp = sum(tot.values())
    if allp <= 0:
        sys.exit("没有贡献值")
    pool = float(net) * d["rate"]
    out = os.path.join(BASE, "settle_%s.txt" % datetime.date.today().isoformat())
    lines = ["净收入 %s  入池比例 %s  池额 %.2f" % (net, d["rate"], pool), ""]
    for k, v in sorted(tot.items(), key=lambda x: -x[1]):
        lines.append("%-12s %4d 分  %.2f" % (k, v, pool * v / allp))
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("\n已保存:", out)


CMDS = {
    "init": (cmd_init, 0), "add": (cmd_add, 5), "dump": (cmd_dump, 0),
    "genkey": (cmd_genkey, 1), "card": (cmd_card, 1), "read": (cmd_read, 1),
    "submit": (cmd_submit, 2), "settle": (cmd_settle, 1),
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        print(__doc__ or "用法: " + " | ".join(CMDS))
        print("命令:", ", ".join(CMDS))
        sys.exit(0)
    fn, n = CMDS[sys.argv[1]]
    args = sys.argv[2:]
    if len(args) < n:
        sys.exit("参数不足，见 README.txt")
    fn(*args[:n])
