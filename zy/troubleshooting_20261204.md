# 智影系统 · 故障对照修复指南

> 用途：出问题时不慌，按症状查表，照着修。
> 版本：2026-12-04 22:05 ｜ 维护人：智影值班（花瓶）
> 原则：**先看现象 → 对号入座 → 按「确认方法」验证病因 → 按「修复」动手 → 用「修好标志」验收。**

---

## 0. 30 秒速查表

| 你看到的现象 | 大概率原因 | 跳到 |
|---|---|---|
| 手机敲 `go` 报 `No such file or directory` | 开工脚本没造出来 | §4.1 |
| `go` 之后马上出现 `Terminated` | 启动方式没脱离会话 | §4.2 |
| 客户下单后一直「排队中」，不动 | 手机 worker 没在跑 / 没抢到单 | §4.3 |
| 订单变「生成中」又变「失败」，error 是「云出图失败」 | `/tmp` 不存在 / token 没进环境 / 手机网络 | §4.4 |
| 失败信息是「找不到 .../start.sh」 | 手机本地 ComfyUI 没启动（原创档） | §4.5 |
| 下单直接报「不支持的类型」 | `kind` 传了后端白名单外的值 | §4.6 |
| 客户页看不到「快图/原创图」两个按钮 | 客户页和 `zy/` 页不是同一个文件 | §4.7 |
| 代码推了，网页还是旧的 / 404 | Pages CDN 延迟 | §4.8 |
| 测试总被脏单干扰 | 队列里有历史测试单 | §4.9 |
| `git push` 报 403 / 认证失败 | PAT 没注入或失效 | §4.10 |
| termux 里打不出中文命令 | 输入法问题 | §4.11 |
| 手机放一会儿 worker 就没了 | 息屏/电池优化杀进程 | §4.12 |
| 客户查单看不到成品图 | `resultUrl` 是相对路径，前端拼接问题 | §4.13 |
| 激活码激活失败 / 次数不对 | 激活接口或额度硬限制 | §4.14 |

---

## 1. 系统由哪几块组成（先认清零件）

```
① 客户下单页（浏览器）
      │  POST /api/orders
      ▼
② 后端（Trae 部署，独立于代码仓库）
      地址：https://37narhmsesgpa26p6gu.traesite.cn
      作用：订单排队、存成品、激活码、聊天
      ▲
      │  每 5 秒 POST /api/claim 抢单（X-Token: ADMIN_TOKEN）
      │
③ 手机 worker（termux 里跑 agent.py，用 `go` 拉起）
      抢单 → 按前缀选引擎出图/出片 → POST /api/tasks/<id>/result 回传
      ▲
      │  每个成功的单：POST /api/tasks/<id>/result（base64 上传）
      ▼
④ 成品托管（后端 /results/ 目录）→ 客户查单页看到成品
```

**另外两处：**
- 作战台（给老板看的指挥页）：https://37m6qmxnjdy0zml1kcf.traesite.cn
- 代码仓库：`zhongguogit/zhongguogit.github.io`（分支 `main`），改代码 = 改这里 → 推上去 → Pages 生效

### 1.1 后端接口清单（2026-12-04 实测，字段以此为准）

| 接口 | 方法 | 认证 | 说明 |
|---|---|---|---|
| `/api/orders` | POST | 无 | 下单，体 `{prompt, kind, code}`；`kind` 只认 `image/video/faced/drama/edit` |
| `/api/orders/<id>` | GET | 无 | 查单，返回 `status / resultUrl / resultType / error` |
| `/api/queue` | GET | 无 | 排队概况 `waiting/processing/done` |
| `/api/activate` | POST | 无 | 激活码，体 `{code}`，返回 `{kind, uses}` |
| `/api/claim` | POST | `X-Token: ADMIN_TOKEN` | worker 抢单；有单返回 `task{id,kind,prompt}`，无单无 `task` 字段 |
| `/api/tasks/<id>/result` | POST | `X-Token` | 回传成品，体 `{base64, ext}` |
| `/api/tasks/<id>/fail` | POST | `X-Token` | 标记失败，体 `{error}` |
| `/api/admin/codes` | GET | `X-Token` | 查激活码，返回字段是 `list`（不是 items），只回最新 100 条 |

> ⚠️ 不存在 `GET /api/orders`（列表）和 `PATCH /api/orders`（改状态）。老交接档里写过这两条，是错的，别再照抄。

### 1.2 订单状态机

```
waiting（排队） → processing（抢到，生成中） → done（完成） / failed（失败）
```

---

## 2. 正常流程长什么样（记住这条主线，排障时对着走）

1. 客户在下单页选档、写提示词、点「开始制作」
2. 前端 `POST /api/orders` → 订单 `waiting`
3. 手机 worker 5 秒内 `POST /api/claim` 抢到 → 订单 `processing`
4. 按提示词前缀分发：
   - `【快图】...` → 智谱 cogview-3-flash 云出图（约 10 秒）
   - `【原创】...` 或无前缀 → 手机本地 ComfyUI 精绘（约 6 分钟，无水印）
5. 出图成功 → `POST /api/tasks/<id>/result` 传 base64 → 订单 `done`
6. 失败 → `POST /api/tasks/<id>/fail` → 订单 `failed`，`error` 记录原因
7. 客户查单页轮询 → 看到「已完成」+ 成品

**只要某一步断了，订单就会卡在对应状态。所以排障第一件事永远是：看订单现在卡在哪个状态。**

---

## 3. 排障三板斧（任何问题先做这三件）

### 3.1 查订单状态（在电脑/任意机器上）
```bash
curl -s "https://37narhmsesgpa26p6gu.traesite.cn/api/orders/订单号"
```
- 卡 `waiting` → 问题在 worker 有没有在抢（§4.3）
- 卡 `processing` 很久 → worker 抢了但出片卡住/崩了（§4.3、§4.5）
- `failed` → 直接看返回里的 `error` 字段，对号入座（§4.4 / §4.5）

### 3.2 看手机日志（手机 termux）
```bash
tail -30 ~/vidwork/worker.log
```
日志里 `云引擎异常:` / `失败:` / `模板异常:` 后面跟的就是真实报错。

### 3.3 查 worker 活着没（手机 termux）
```bash
pgrep -af agent.py
```
- 有输出（一行带 PID）→ 活着
- 没输出 → 死了，重新 `go`

---

## 4. 故障对照详解

### §4.1 手机敲 `go` 报 `No such file or directory`

**现象**
```
bash: /data/data/com.termux/files/home/vidwork/start_worker.sh: No such file or directory
```

**原因**：`go` 只是个「指路牌」（别名），指向 `~/vidwork/start_worker.sh`，但那个文件从来没造出来。

**确认**：`ls -l ~/vidwork/start_worker.sh` —— 报不存在就是它。

**修复**：整段贴进 termux 造文件（token 用钥匙卡真值，下同）：
```bash
cat > ~/vidwork/start_worker.sh <<'EOF'
#!/data/data/com.termux/files/usr/bin/bash
export ZY_TOKEN=<见钥匙卡>
export ZP_TOKEN=<见钥匙卡>
cd ~/vidwork
pkill -f "python3 agent.py" 2>/dev/null
sleep 2
termux-wake-lock
setsid nohup python3 agent.py --base https://37narhmsesgpa26p6gu.traesite.cn > worker.log 2>&1 &
disown 2>/dev/null
echo "worker 已启动 PID=$!"
sleep 6
echo "===== 日志 ====="
cat worker.log
echo "===== 进程检查 ====="
pgrep -af "agent.py" || echo "❌ 没在跑"
EOF
echo "✅ 开工键造好了"
```

**修好标志**：`go` 之后「进程检查」下面有一行 `数字 python3 agent.py ...`。

---

### §4.2 `go` 之后马上出现 `Terminated`

**现象**
```
worker 已启动 PID=1234
轮询 https://... mock=False
.[1]+  Terminated   nohup python3 agent.py ...
```

**原因**：termux 里非交互脚本退出时，会把它启动的后台进程一起带走。少了 `setsid`。

**修复**：用 §4.1 的脚本（里面已有 `setsid ... & disown`），覆盖旧的即可。

**修好标志**：等 30 秒再跑 `pgrep -af agent.py`，仍有 PID → 真活了。

---

### §4.3 订单一直卡 `waiting` / `processing`

**原因分三种：**
1. **worker 没在跑** → 手机 `pgrep -af agent.py` 无输出
2. **worker 在跑但抢不到** → 日志一直在打 `.`（空转），说明后端没单可抢或认证不对
3. **抢到了但卡住** → 订单 `processing` 长时间不变，日志无新内容（可能卡在本地 ComfyUI）

**确认**
```bash
# 手机
pgrep -af agent.py          # 有没有进程
tail -30 ~/vidwork/worker.log   # 有没有在抢、报什么错
```

服务器侧手动试抢一次（验证 ADMIN_TOKEN 是否有效）：
```bash
curl -s -X POST "https://37narhmsesgpa26p6gu.traesite.cn/api/claim" \
  -H "X-Token: <ADMIN_TOKEN>" -H "Content-Type: application/json" -d '{}'
```
- 返回 `{"ok":true,...}` → token 对
- 返回错误 → token 错/过期

**修复**
- 没进程 → `go`
- token 错 → 改 `start_worker.sh` 里的 `ZY_TOKEN`，重新 `go`
- 卡 processing → 手动 `pkill -f "python3 agent.py"` 后 `go` 重启；若反复出现，查 §4.5

---

### §4.4 订单 `failed`，error 是「云出图失败，请重试」

**这是快图档最常见的坑，按顺序排查：**

**病因 A：手机没有 `/tmp` 目录（历史高频坑）**
- 现象：日志里 `云引擎异常: [Errno 2] No such file or directory: '/tmp/zy_XXXX.png'`
- 本质：云出图**其实成功了**，只是图存不下来
- 修复：agent.py 已改为自动挑可写目录（提交 `a7c099a`）。手机拉最新版即可：
```bash
cd ~/vidwork && curl -fL "https://zhongguogit.github.io/zy/agent.py" -o agent.py && go
```

**病因 B：`ZP_TOKEN` 没进 worker 环境**
- 现象：日志没有「云引擎异常」这行，图就是不出（因为代码里 `if not ZP_TOKEN: return None`，不报异常）
- 确认：新版 agent.py 启动会打印 `ZP_TOKEN: 已设置` / `❌未设置`，看日志首行
- 修复：确认 `start_worker.sh` 里有 `export ZP_TOKEN=...`，重新 `go`

**病因 C：手机网络连不上智谱**
- 确认（手机 termux 直接测）：
```bash
curl -sS -m 60 -w "\nHTTP=%{http_code}\n" "https://open.bigmodel.cn/api/paas/v4/images/generations" \
  -H "Authorization: Bearer <ZP_TOKEN>" -H "Content-Type: application/json" \
  -d '{"model":"cogview-3-flash","prompt":"一只猫"}'
```
- `HTTP=200` + 带 url → 网络没问题（问题在 A 或 B）
- `HTTP=401` → token 问题
- 超时/连不上 → 换网络（WiFi/另一张卡）重试

**鉴别技巧**：同一个 `ZP_TOKEN` 在服务器上能出图、手机上不能 → 一定是手机端（A/B/C 之一）。

---

### §4.5 失败信息是「找不到 .../start.sh」（原创档）

**现象**
```
失败: 找不到 /data/data/com.termux/files/home/vidwork/start.sh
```
（沙箱复现时显示 `/root/vidwork/start.sh`，本质相同）

**原因**：原创档走手机本地 ComfyUI，需要 `~/vidwork/start.sh` 拉起 ComfyUI 服务，但服务没启动/文件不在。

**修复**：手机先启动 ComfyUI（交接档「51 开工」那条），确认服务起来后再跑 worker。

**修好标志**：原创单从 `processing` 走到 `done`，出图约 6 分钟。

> 注：快图档**不依赖** ComfyUI，ComfyUI 挂着也不影响快图。

---

### §4.6 下单直接报「不支持的类型」

**原因**：`kind` 传了后端白名单外的值（如 `image_fast`）。后端只认 `image/video/faced/drama/edit`。

**修复**：不要新增 kind，用**提示词前缀**区分档位（现有做法）：
- 快图 → `【快图】` + 内容
- 原创 → `【原创】` + 内容

**背景**：这是当时想加"快图档"时踩的坑，见 §6 时间线。

---

### §4.7 客户页看不到「快图 / 原创图」两个按钮

**现行结构（2026-12-04 起）**：
- `/zhiying/` —— 智能体智影主页（入口页）
- 它正中间上方的按钮 → 短地址 `https://zhongguogit.github.io/zy/`（与 `/zhiying` 同级的根级目录，不是子目录）
- `/zy/` —— 正式下单页，含「快图 / 原创图」两档
- 旧地址 `/zhiying/queue/` —— 已废弃，整页自动跳转到 `/zy/`

**排障**：
1. 浏览器硬刷新 `https://zhongguogit.github.io/zy/`（清缓存）
2. 查入口按钮指向：`curl -s https://zhongguogit.github.io/zhiying/ | grep -o 'href="[^"]*"'`
   - 应为 `href="../zy/"`；若是 `./queue/`，说明页面未更新（等 CDN 或重新部署）
3. 查下单页两档：`curl -s https://zhongguogit.github.io/zy/ | grep 快图`

**修好标志**：从 `/zhiying` 点按钮能到 `/zy/`，页面有「快图 / 原创图」两个按钮。

---

### §4.8 代码推了，网页还是旧的 / 返回 404

**原因**：GitHub Pages 有 CDN 缓存，推送后通常 1~10 分钟才生效（实测最快约 16 秒）。

**确认**：
```bash
curl -s "https://zhongguogit.github.io/路径?v=$RANDOM" | grep 关键词
```
`?v=随机数` 用来破缓存。

**修复**：等 1~2 分钟重试；确认 `git log origin/main` 已有你的提交。若超过 10 分钟仍 404，检查文件路径/大小写（Pages 区分大小写）。

---

### §4.9 测试总被历史脏单干扰

**现象**：一下单，worker 立刻抢到的是别的旧单，自己的测试单排在后面。

**修复**：先把 `waiting` 单清空再测——让 worker 连跑一会儿把它们的 claim 掉（无前缀的会走本地分支失败，不影响）：
```bash
# 在能跑 agent.py 的机器上
python3 agent.py --base https://37narhmsesgpa26p6gu.traesite.cn --interval 2
# 观察日志直到不再出现新单，Ctrl+C 停止
```

---

### §4.10 `git push` 报 403 / 认证失败

**原因**：GitHub PAT 没注入或已失效。仓库 remote **不应该**存 token（安全红线）。

**修复**：临时用 credential helper 注入（token 不落地）：
```bash
export GH='<GitHub PAT>'
git -c credential.helper='!f() { echo "username=x-access-token"; echo "password=$GH"; }; f' push origin main
```

**检查**：`git config --get remote.origin.url` 应该是干净的 `https://github.com/zhongguogit/zhongguogit.github.io.git`，不含 token。

---

### §4.11 termux 里打不出中文命令

**原因**：termux 对中文输入法支持差，中文字符容易打不出/乱码。

**修复**：别用中文别名，用 `go`。配别名：
```bash
echo "alias go='bash ~/vidwork/start_worker.sh'" >> ~/.bashrc && source ~/.bashrc
```

---

### §4.12 手机放一会儿 worker 就没了

**原因**：Android 息屏/电池优化把后台进程杀掉。

**修复三件套**：
1. `termux-wake-lock`（启动脚本里已有）
2. 手机插电、别长期息屏
3. 系统设置里把 termux 加入「电池优化白名单 / 不受限制」

**修好标志**：挂 10 分钟后 `pgrep -af agent.py` 仍有输出。

---

### §4.13 客户查单看不到成品图

**原因**：后端返回的 `resultUrl` 是**相对路径**（如 `/results/ZYXXXX.png`），前端需要拼上 `API_BASE` 才能访问。

**确认**：
```bash
curl -s "https://37narhmsesgpa26p6gu.traesite.cn/api/orders/订单号"
```
看 `resultUrl` 是不是 `/results/...` 开头。

**修复**：检查 `zy/index.html` 里 `const u = API_BASE + o.resultUrl;` 这类拼接还在。若后端改成了完整 URL，前端重复拼接会坏，需同步调整。

---

### §4.14 激活码问题

**现象**：激活失败、次数不对、想造"无限码"。

**要点**：
- 激活接口 `POST /api/activate {code}` → 返回 `{kind, uses}`
- 服务端**硬钳 uses ≤ 100**，"无限码"做不到（除非改后端）
- 查码列表：`GET /api/admin/codes`（`X-Token`），字段名是 `list`，只回最新 100 条

---

## 5. 常用命令速查

### 5.1 手机 termux
| 目的 | 命令 |
|---|---|
| 开工 | `go` |
| 看日志 | `tail -30 ~/vidwork/worker.log` |
| 看活着没 | `pgrep -af agent.py` |
| 收工 | `pkill -f "python3 agent.py"` |
| 更新 worker | `cd ~/vidwork && curl -fL "https://zhongguogit.github.io/zy/agent.py" -o agent.py` 然后 `go` |
| 启动 ComfyUI（原创档必需） | 见交接档「51 开工」 |
| 关 ComfyUI 省内存 | `pkill -9 -f main.py` |

### 5.2 电脑 / 服务器侧
| 目的 | 命令 |
|---|---|
| 查单 | `curl -s "https://37narhmsesgpa26p6gu.traesite.cn/api/orders/订单号"` |
| 看队列 | `curl -s "https://37narhmsesgpa26p6gu.traesite.cn/api/queue"` |
| 手动抢单验证 token | `curl -s -X POST ".../api/claim" -H "X-Token: <ADMIN_TOKEN>" -d '{}'` |
| 破缓存看网页 | `curl -s "https://zhongguogit.github.io/路径?v=$RANDOM"` |
| 检查远端是否已推 | `git log --oneline -1 origin/main` |
| Python 语法检查 | `python3 -c "import ast; ast.parse(open('agent.py').read()); print('OK')"` |
| JS 语法检查 | `node --check 文件.js` |

---

## 6. 关键历史：系统是怎么一路走到今天的

| 时间 | 发生了什么 | 留下什么 |
|---|---|---|
| 12-03 | 交接单成型，暗号协议（智影大神→花瓶） | `299a4c1` |
| 12-04 上午 | 摸清后端真实契约，推翻老交接档三处错误假设（无列表接口/无 PATCH/上传不走 GitHub） | `d92a7a1`，交接档第十二节重写 |
| 12-04 20:27 | agent.py 接入智谱 cogview 云出图（`cloud_image`），失败落回本地 | `e68860d` |
| 12-04 20:34 | 图片拆两档：快图（云，10 秒）/ 原创（本地，6 分钟无水印）；前端按钮 + prompt 前缀，worker 按前缀分发 | `88fb8f7` |
| 12-04 20:36 | 交接档同步两档 | `fca89b0` |
| 12-04 20:48 | 启动打印 ZP_TOKEN 是否到位（排错用） | `3d979a5` |
| 12-04 21:5x | `go` 开工键诞生：踩了「文件不存在→Terminated→setsid 修复」三连坑 | 说明见 `zy/go_manual_20261204.md` |
| 12-04 21:5x | 新增「go」追溯报告 | `3aae289` |
| 12-04 22:0x | 修 Android 无 `/tmp` 导致云出图存图失败（Errno 2） | `a7c099a` |

**为什么要记这些**：很多"现在的写法"都是踩坑换来的（比如 `setsid`、`_pick_tmp`、prompt 前缀），删之前先看这张表，否则会把坑重新踩一遍。

---

## 7. 日常维护清单

**每天看一眼（1 分钟）**
1. 手机 `pgrep -af agent.py` 有没有进程
2. `tail -30 ~/vidwork/worker.log` 有没有 `失败:` / `云引擎异常:`
3. 后端 `/api/queue` 的 `waiting` 有没有堆积

**改完代码上线流程**
1. 本地改 → 语法检查
2. `git add <文件> && git commit -m "..."`
3. 用 §4.10 的临时 token 方式 `push`
4. 等 30 秒，`?v=$RANDOM` 破缓存验证内容真的变了
5. 手机端要用的文件（agent.py）还得让手机重新 `curl` 下载一次——**Pages 更新不等于手机自动更新**

**手机端更新流程**
```bash
cd ~/vidwork && curl -fL "https://zhongguogit.github.io/zy/agent.py" -o agent.py && go
```

---

## 8. 红线与安全

1. **token 不写进仓库、不写进任何文档**（本指南里的 token 全是「见钥匙卡」）
2. 手机上的 token 只放在 `~/vidwork/start_worker.sh`（本地文件），别提交
3. git remote 保持干净，推送时临时注入 PAT
4. 不要把 `ADMIN_TOKEN` 发给客户；发测试用通用激活码

---

## 9. 当前已知问题 / 待办（2026-12-04 22:05）

| # | 事项 | 状态 |
|---|---|---|
| 1 | 手机端云出图 `/tmp` 修复（a7c099a），**已实测通过**：订单 ZYY9TRYZ 5 秒抢单、10 秒 done，成品图 200/109KB | ✅ 2026-12-04 |
| 2 | 下单页统一为短地址 `/zy/`，旧 `queue` 已重定向 | ✅ 2026-12-04 |
| 3 | 原创档（本地 ComfyUI）全链路未在手机实测 | ⏳ |
| 4 | M3 驻留化：电池白名单 + 可选开机自启 | ⏳ |
| 5 | M4 计费闭环：带激活码订单先扣次再开工 | ⏳ |
| 6 | 每月清理后端 `/results` 旧成品，防存储膨胀 | ⏳ |

---

*本指南随系统演进更新。凡与代码冲突，以代码与实测为准；发现新坑，按 §4 的格式补一条。*
