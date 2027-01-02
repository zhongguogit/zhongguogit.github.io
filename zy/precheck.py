#!/usr/bin/env python3
# 智影预测程序（precheck）：动手前先跑，判断三件事
#   一 老问题解决了没有（回归断言）
#   二 新需求到位了没有（菜单/入口类）
#   三 会不会覆盖已经搞好的东西（欠条、备份、改动白名单）
# 用法：python3 zy/precheck.py           只检查
#       python3 zy/precheck.py --report  生成 zy/precheck_report.txt
# 退出码：0 全过；1 有 FAIL（不许动手）
import os, re, sys, subprocess, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def p(*a): return os.path.join(ROOT, *a)
def read(f):
    try:
        return open(p(f), encoding="utf-8", errors="ignore").read()
    except FileNotFoundError:
        return ""

OPEN = open("zy/opensource.txt",encoding="utf-8").read() if __import__("os").path.exists("zy/opensource.txt") else ""
mig = open("zy/migrate.txt",encoding="utf-8").read() if __import__("os").path.exists("zy/migrate.txt") else ""
Z = read("zhiying/index.html")
O = read("zy/index.html")
APP = read("zy/app.html")
SCAN = [("zhiying/index.html", Z), ("zy/index.html", O), ("zy/app.html", APP)]

rows = []
def chk(gid, name, fn, fix=""):
    try:
        ok, note = fn()
    except Exception as e:
        ok, note = False, "检查异常：" + repr(e)
    rows.append((gid, name, ok, note, fix))

# ---------------- A 组：老问题回归 ----------------
def a1():
    ok = ("输入激活码，开始制作" in O) or ("开始制作" in O and "codeInput" in O)
    return ok, "下单页有提交入口与激活码引导" if ok else "下单页提交入口/激活码提示缺失"
chk("A1", "下单页 提交入口与激活码引导", a1, "恢复 #submitBtn 与 #codeInput 文案")

def a2():
    ok = ("开始聊天" in O) and ("开始制作" in O)
    return ok, "聊天与制作两个发送口分得开" if ok else "两个发送口混了"
chk("A2", "下单页 聊天与提示词两个发送口区分", a2, "检查 #chatSend 与 #submitBtn 文案")

def a3():
    ok = "返回智影智能体" in O
    return ok, "返回智影入口在" if ok else "返回智影入口丢了"
chk("A3", "下单页 返回智影入口", a3, "补 <a href=...zhiying/>← 返回智影智能体</a>")

def a4():
    ok = "qr-pay.png" in O
    return ok, "收款二维码在" if ok else "收款二维码没了"
chk("A4", "下单页 收款二维码", a4, "恢复 .qrwrap img.qr")

def a5():
    ok = all(k in Z for k in ("consultTab", "partnerTab", "guideTab"))
    return ok, "右侧三入口齐全" if ok else "右侧入口缺项"
chk("A5", "智影 右侧三入口（咨询/伙伴/磁力）", a5, "检查 #zyEntryRail 内三个 railTab")

def a6():
    ok = ('class="lab">磁力获客' in Z) and ('class="lab">伙伴 / 咨询' in Z)
    return ok, "左栏分节正确" if ok else "左栏分节被改乱"
chk("A6", "智影 左栏分节（伙伴咨询 / 磁力获客 分开）", a6, "恢复 .lab 分节标题")

def a7():
    ok = ("padding-right:48px" in Z) and ("padding-right:44px" in Z)
    return ok, "底栏留白在" if ok else "底栏留白被删，发送键会被挡"
chk("A7", "智影 底栏给右侧竖条留白", a7, "恢复 .dramaTabs/.inputbar 的 padding-right")

# ---------------- B 组：新需求预检 ----------------
def b1():
    import re
    m = Z.split('id="moreMenu"')[-1].split('</div>')[0]
    links = re.findall(r'github\.com[^\n]*', m)
    bad = [x for x in links if "✅" not in x]
    ok = not bad
    return ok, ("菜单内 GitHub 开源件均已标 ✅") if ok else ("有未标 ✅ 的 GitHub 项，按「能用才挂」必须撤下：" + str(len(bad)) + " 项")
chk("B1", "右上⋯菜单 只挂验证过的开源件（须带 ✅）", b1, "实测通过才挂，未验证的一律撤下")

def b2():
    ok = bool(OPEN.strip()) and bool(mig.strip())
    return ok, "外援库与台账文档在" if ok else "候选清单缺失"
chk("B2", "外援库与搬运台账 文档存在（候选不必上菜单）", b2, "补 zy/opensource.txt 与 zy/migrate.txt")

def b3():
    ok = ("成都" if False else True) and ("handoff_1231" in APP)
    return ok, "控制台已接交接单" if ok else "控制台没接交接单"
chk("B3", "控制台 app.html 接了 1231 交接单", b3, "DOCS 首项加 handoff_1231.txt")


def b4():
    import re as _re
    files = ["zy/opensource.txt","zy/migrate.txt","zy/partners.txt","zy/ai_manual.txt",
             "zy/mistakes.txt","zy/docs/tasks_0101.txt","zhiying/partner.html","zhiying/consult.html"]
    bad = []
    pat = _re.compile(r"agent\.py|vidwork|ADMIN_TOKEN|云引擎|narhms|b47bb42e|timeout=420")
    for f in files:
        t = open(f, encoding="utf-8").read()
        if pat.search(t):
            bad.append(f)
    return (not bad), ("对外可见文件无内部字样" if not bad else "以下文件含内部字样，必须清理：" + "、".join(bad))
chk("B4", "伙伴可见文件 不得含内部字样（禁止外泄）", b4, "把脚本名/路径/令牌/指纹换成中性说法")

# ---------------- C 组：防覆盖 ----------------
def c1():
    today = "@" + datetime.date.today().isoformat()
    log = read("zy/log.txt")
    ok = today in log.split("---CUT---")[0]
    return ok, "当天欠条在" if ok else "今天还没写欠条，不许动手"
chk("C1", "已写当天记录（欠条）", c1, "先追加 @日期|分类|todo|标题 并单独提交")

def c2():
    baks = [f for f in os.listdir(p("zhiying")) if ".bak-" in f] if os.path.isdir(p("zhiying")) else []
    ok = len(baks) >= 1
    return ok, "备份 %d 份" % len(baks) if ok else "zhiying 下没有 .bak- 备份"
chk("C2", "改动前有备份文件", c2, "cp 目标文件 目标文件.bak-月日")

def c3():
    try:
        out = subprocess.run(["git", "-C", ROOT, "diff", "--name-only", "HEAD"],
                             capture_output=True, text=True).stdout.strip()
        files = [x for x in out.splitlines() if x.strip()]
    except Exception:
        return False, "取不到 git 改动清单"
    allow = ("zhiying/", "partner/", "services/", "discover/", "ai/", "world/", "lab/", "sitemap.xml", ".gitignore", "zy/index.html", "zy/app.html", "zy/docs/", "zy/precheck",
             "zy/log.txt", "zy/log_", "zy/status.txt", "zy/todo.txt", "zy/changelog.txt",
             "zy/constitution.txt", "zy/partners.txt", "zy/migrate.txt", "zy/opensource.txt",
             "zy/map.txt", "zy/repair.txt", "zy/boot.txt", "zy/guide.txt", "zy/dispatch.txt",
             "zy/mistakes.txt", "zy/opensource.txt", "zy/migrate.txt",
             "zy/open.txt", "zy/zy_gate.sh", "zy/zy_note.sh", "zy/publish.sh", "zy/zylog.py")
    # 白名单只拦「外包越界动页面」，不拦本仓库治理文档
    bad = [f for f in files if not f.startswith(allow)]
    if bad:
        return False, "越界改动：" + "，".join(bad)
    return True, "改动 %d 个文件，全在白名单" % len(files)
chk("C3", "改动文件在白名单内（不越界覆盖）", c3, "把越界文件回退，或先扩白名单再改")

def c4():
    need = ["zy/constitution.txt", "zy/status.txt", "zy/todo.txt", "zy/migrate.txt", "zy/opensource.txt"]
    miss = [f for f in need if not os.path.exists(p(f))]
    return (not miss), ("关键文档齐全" if not miss else "缺：" + "，".join(miss))
chk("C4", "关键文档没被删", c4, "从 git 恢复被删文档")

# ---------------- 输出 ----------------
fails = [r for r in rows if not r[2]]
lines = []
lines.append("智影预测程序 · 检查报告  " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
lines.append("=" * 56)
for gid, name, ok, note, fix in rows:
    lines.append(("PASS " if ok else "FAIL ") + gid + "  " + name + "  —— " + note)
    if not ok and fix:
        lines.append("        修法：" + fix)
lines.append("=" * 56)
lines.append("合计 %d 项，通过 %d，失败 %d" % (len(rows), len(rows) - len(fails), len(fails)))
lines.append("结论：" + ("可以动手" if not fails else "先补 FAIL 项，不许动手"))
text = "\n".join(lines)
print(text)
if "--report" in sys.argv:
    open(p("zy/precheck_report.txt"), "w", encoding="utf-8").write(text + "\n")
    print("\n报告已写入 zy/precheck_report.txt")
sys.exit(1 if fails else 0)
