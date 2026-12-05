# 智影智能体 · 总交接档（2026-12-04 · 换号专用）

> 本档是下一个对话窗口/沙箱/账号的"总钥匙"。贴全档或按节喂给新号的我，即可无缝续命。
> 项目代号：智影智能体（手机白嫖 AI 影视工厂 + 收银台）

---

## 〇、项目一句话

一部安卓手机 = AI 影视公司：客户一句话 → 云引擎出图/出视频/出短剧 → 手机拼接出厂 → 收款交付。
全链白嫖（GLM 拆分镜免费、CogView 画图免费档、CogVideoX 视频、Edge-TTS 配音免费、ffmpeg 手机剪辑）。

## 一、三大阵地 & 网址

| 阵地 | 网址 | 说明 |
|---|---|---|
| **GitHub Pages 货架** | https://zhongguogit.github.io/zy/ | 门户/下单页/广告/成品媒体/交接档全在这 |
| **部署平台后端** | https://37narhmsesgpa26p6gu.traesite.cn | 订单/激活/生码 API + 智影聊天应用 |
| **作战台** | https://37m6qmxnjdy0zml1kcf.traesite.cn | 手机浏览器里的指挥台（网址簿/命令总表）|
| 本地沙箱工作区 | /workspace/.pages3 = Pages 仓库克隆 | git add/commit/push origin main 即上架 |

## 二、钥匙（全部）

| 钥匙 | 值 | 用途 |
|---|---|---|
| GitHub PAT | `ghp_（见钥匙卡）` | 推仓库 zhongguogit/zhongguogit.github.io |
| 智谱 ZP_TOKEN | `（ZP_TOKEN见钥匙卡）` | GLM-4-Flash(免费拆分镜) / cogview-3-flash(免费画图) / cogvideox-flash(视频) / cogtts(收费,勿用) |
| ADMIN_TOKEN（生码器） | `（ADMIN_TOKEN见钥匙卡）` | POST /api/admin/codes 铸码 |

## 三、产品 & 价格（已挂/待挂）

| 产品 | 价格 | 状态 |
|---|---|---|
| 快图（云引擎） | 2 元/张 | ✅ 在售（约10秒，cogview 云出图）|
| 原创图（本地精绘） | 2 元/张 | ✅ 在售（约6分钟，手机 ComfyUI 无水印）|
| 文生视频 | 10 元/条 | ✅ 在售 |
| 一键短剧 | 30 元（无声 20）| ✅ 引擎 v8 已上线，第一部已出厂 |
| 分身出演 | 15 元 | ⏳ 待上架（agent faced 分支 + 前端第三档）|
| 图片精修/老照片/海报 | 待定价 | ⏳ 待上货架 |
| 作品分成 | 作者 70% / 平台 30% | ✅ 规则定稿 |

下单页规则（今天重构）：**客户付费模式=免码直出**（信任制）；**我自己测试模式=必须激活码**（一码限次）。

图片两档分发（2026-12-04 上线）：前端「快图/原创图」两个按钮，`kind` 都传 `image`（后端只认白名单 kind，传新 kind 会被拒「不支持的类型」），靠 prompt 前缀区分——`【快图】`→ worker 走 cogview 云引擎（约10秒）；`【原创】`或无前缀→ worker 走手机本地 ComfyUI（无水印，约6分钟）。**手机 agent.py 必须拉最新版**（含 cloud_image + 前缀分发逻辑），否则两档不分。

## 四、激活码账本（铸于 2026-12-04）

| 批次 | 数量 | 规格 | 位置 |
|---|---|---|---|
| 主人码 | 1 | any×100 | `（主人码见钥匙卡）`（聊天里，抄手机备忘录）|
| 朋友码 | 36 | any×100 | 旧18+新18，全单在聊天记录 |
| 重做码 | 200 | any×1 | Pages: `zy/key-backup-1204.txt` |
| 孤儿码 | ~136 在库 | 18×100 + ~118×1 | 后端库里，列表接口够不着，备用 |

生码器：浏览器开 `https://37narhmsesgpa26p6gu.traesite.cn/admin.html` → 粘 ADMIN_TOKEN → 生成图片码/视频码/通用测试码。**服务器硬钳 uses≤100，"无限码"做不到**，除非改后端。

铸码 API：`POST /api/admin/codes`，头 `X-Token: <ADMIN_TOKEN>`，体 `{"kind":"any|image|video","uses":N}` → 回 `{"ok":true,"item":{"code":"ZYXXXX-XXXX",...}}`。列表 `GET /api/admin/codes` 只吐最新 100 条。

## 五、手机 termux 命令总表（黄金资产）

```bash
# 51 开工（ComfyUI 本地文生图服务器）
echo go; pkill -9 -f main.py; sleep 2; termux-wake-lock; setsid nohup ~/comfyui/venv/bin/python ~/comfyui/ComfyUI/main.py --cpu --listen 0.0.0.0 >~/comfyui/comfy.log 2>&1 </dev/null & disown; sleep 60; tail -1 ~/comfyui/comfy.log
# 收工清场（必做，2.8G 驻留会挤爆贴脸单）
echo go; pkill -9 -f main.py; free -h | head -2

# 一键短剧 v8（画面+旁白+字幕，10分钟）
echo go; termux-wake-lock; export ZP_TOKEN=（ZP_TOKEN见钥匙卡）; bash ~/vidwork/zy_drama.sh "一句话故事"

# 两段合体（短剧 + 贴脸酒介绍 → 广告成片）
echo go; cd /sdcard/Movies && A=$(ls -t 短剧_*.mp4 2>/dev/null | head -1); B=$(ls -t 长片_*.mp4 2>/dev/null | head -1); echo "前段=$A 后段=$B"; [ -n "$A" ] && [ -n "$B" ] && printf "file '%s'\nfile '%s'\n" "$PWD/$A" "$PWD/$B" > ~/cc.txt && ffmpeg -y -loglevel error -f concat -safe 0 -i ~/cc.txt -c copy "合体_$(date +%m%d_%H%M).mp4" && ls -t 合体_*.mp4 | head -1

# U盘工作流入库
echo go; cp /sdcard/Download/Browser/ComfyUI_00051_.json ~/comfyui/ComfyUI/user/default/workflows/ && ls ~/comfyui/ComfyUI/user/default/workflows/

# 手机下载重做码/交接档
echo go; curl -fL "https://zhongguogit.github.io/zy/key-backup-1204.txt?v=1204b" -o /sdcard/Download/重做码200.txt && wc -l /sdcard/Download/重做码200.txt
echo go; curl -fL "https://zhongguogit.github.io/zy/handoff_1204.md" -o /sdcard/Download/交接档1204.md && wc -c /sdcard/Download/交接档1204.md
```

## 六、成果文件清单（U 盘拷贝清单）

**Pages 云端（手机浏览器直接下载）：**
- `zy/media/jiuketang_drama_1204.mp4` — 九客堂短剧·工作室无声版（30.7s, 6镜）
- `zy/key-backup-1204.txt` — 重做码 200
- `zy/handoff_1204.md` — 本交接档
- 海报：`zy/poster_v2.png`（亿万富翁好酒·群豪举杯+劳斯莱斯）

**手机本地 /sdcard/Movies/（拷 U 盘）：**
- `短剧_1204_九客堂.mp4` — 第一部短剧（手机 v7 无声版）
- `长片_1203_1534.mp4` — 贴脸长片（昨天出厂）
- `成品_1538.mp4`、`合体_*.mp4` 等历史成片
- Download：`重做码200.txt`、`ComfyUI_00051_.json`（51 工作流原件）

**手机 ~/vidwork/（脚本备份）：** zy_drama.sh (v8)、zy_long.sh、t2i2.py、run_swap.sh 等 → 整目录拷 U 盘
**手机 ~/comfyui/ComfyUI/user/default/workflows/ → 拷 U 盘**（7+ 个工作流含 51）

## 七、今日里程碑（2026-12-04）

1. ✅ 门户三处下单链接防缓存（?v=7）+ zy 页三行防缓存头
2. ✅ ComfyUI 51 工作流从 U 盘入库（`51ComfyUI_00051_.json`）
3. ✅ 广告词换新上线："喝一口能成为亿万富翁的好酒，智影智能体+圆每一位酒友一个梦想成真的机会！"（ads.js，全站生效）
4. ✅ 海报 v2 上线（群豪举杯+劳斯莱斯，cogview 免费档工作室直出）
5. ✅ 短剧引擎 v8 上线：GLM 拆镜+旁白词 → CogVideoX 逐镜 → Edge-TTS 配音 → drawtext 字幕 → 拼接
6. ✅ 第一部短剧出厂：`短剧_1204_九客堂.mp4`（手机 v7 无声版）
7. ✅ 付费模式重构：客户付费免码直出 / 测试模式激活码限次
8. ✅ 生码器 admin.html 上线 + 铸码 219→237
9. ✅ 工作室首单走通：九客堂短剧（无声）→ Pages 上架 → 交付链接
10. ✅ 邮箱接单 SOP 定稿（见下节）

## 八、SOP 流程（钉死）

**邮箱接单 SOP：**
```
① 客户输码激活 → 页面给订单模板 → 客户发邮件到 QQ 邮箱
② 老板把邮件"我的要求"文字贴进工作室对话框
③ 工作室/手机跑引擎出片 → 成品推 Pages → 给链接
④ QQ 邮箱回复客户链接或超大附件 → 交付完成
```

**短剧引擎分工（钉死）：**
- 工作室灶：画图、海报、无声样片、货架上架（沙箱网络封微软 TTS；/sdcard 不存在，输出必须走 /workspace）
- 手机灶：有声短剧（唯一能通 Edge-TTS 的地方）

**沙箱/工程坑（前车之鉴）：**
- GitHub Pages CDN 延迟 ~1-10 分钟，验证要带 `?随机数` 破缓存
- 后端 `/api/admin/codes` 列表只回 100 条；uses 钳制 ≤100
- termux 贴长命令小心剪贴板 `[200~` 前缀污染
- 引擎在沙箱跑时输出路径含 /sdcard 会静默失败 → 手工 ffmpeg concat 到 /workspace
- 服务器 `--cpu` 出图 384px 约 5.5 分钟/张；pkill 收工纪律
- cogtts 余额不足（勿白嫖）；GLM-4-Flash 拆分镜免费；cogview-3-flash 免费档

## 九、待办弹药库（下号优先级）

1. ✅ **A 路自动化验证（已完成 2026-12-04）**：下单 ZYA26YEX → POST /api/claim 抢单 → cogview 出图 → POST /api/tasks/ZYA26YEX/result 回传 → 客户查单卡片显示"已完成"+成品图正常渲染。A 路全通，M1 同步完成（真实契约详见第十二节）。
2. **手机出九客堂有声版**（验收 30 元档交付标准，命令见第五节）
3. **装配器"新一半旧一半"bug 修**（短剧前置，两行补丁）
4. **分身出演 15 元上架**（agent faced 分支 + 前端第三档）
5. **图片精修/老照片/海报上货架** + 会员页/套餐
6. 全自动接单（3号件）：下单页订单落库 → 轮询抓单 → 自动出片回传，老板睡觉也在营业
7. 广告位体系扩展：秀场窗口/等待窗已推上线，后续加客户广告位收费

## 十、名片

- 客服 QQ 群：1062576662
- 品牌语：九客堂洞藏原浆酒，喝一口能成为亿万富翁的好酒
- 平台口号：一句话，一部剧，十分钟

—— 交接完毕。下号开局第一句：**"读 zy/handoff_1204.md，从第九节第 1 项开工。"**

---

## 十一、生码器操作手册（老板专用，一分钟学会）

**网址：** https://37narhmsesgpa26p6gu.traesite.cn/admin.html

1. 浏览器打开 → 「管理员令牌」框粘贴 ADMIN_TOKEN → 点【保存令牌】（只存本机浏览器，不上传）
2. 「次数」框填这张码能用几次（1~100）：
   - **1 次** = 客户重做码（不满意免费补拍一次）
   - **100 次** = 朋友码 / 主人码（服务器上限就是 100，填更大也会被压成 100）
3. 三选一：【生成图片码】只能画图 / 【生成视频码】只能出视频 / 【生成测试码(通用)】图和视频都能用——**发朋友一律用通用码**
4. 出码格式 `ZYXXXX-XXXX` → 点【复制发给买家】→ 微信/QQ 直发
5. 「最近激活码」列表实时看状态：`X 次可用` / `已用完`
6. 客户拿码后：下单页 → 「我自己测试」档 → 输码 → 显示"图片/视频 N 次" → 每生成一次自动扣一次，扣完码作废

注意：列表只显示最近 100 张；批量造码走 API（`POST /api/admin/codes`，头 `X-Token: ADMIN_TOKEN`，体 `{"kind":"any|image|video","uses":N}`，回 `item.code`）。

## 十二、全自动手机工厂研发路线图（终极目标：不经过任何人）

> **2026-12-04 实测订正（M1 + A 路已完成）**：本节原骨架的接口假设全部错误，已按真实后端契约重写。**旧的 `GET /api/orders` 列表 / `PATCH /api/orders` 改状态 / 上传 GitHub Pages 三件套一律不要用**——后端没有这些端点，裸探 `GET /api/orders` 返回 `not found`。

**目标架构（实测版）：**
```
客户下单页(/zy/)下单 → 后端队列落库 status=waiting
→ 手机 termux 常驻 worker：POST /api/claim 抢单(X-Token: ADMIN_TOKEN) → 拿到 {task:{id,kind,prompt}}
→ 出片（图 cogview-3-flash 免费档 / 视频 cogvideox / 短剧 zy_drama.sh）
→ POST /api/tasks/<id>/result 传 base64(X-Token) → 后端托管文件，回 {order:{status:done, resultUrl:"/results/<id>.png", resultType:"image"}}
→ 客户下单页查单 / GET /api/orders/<id> 轮询 → 卡片显示"已完成"+成品（前端自动拼 API_BASE + resultUrl）
```

**真实后端契约（2026-12-04 实测钉死，字段以这个为准）：**

| 端点 | 方法 | 头/体 | 返回 |
|---|---|---|---|
| `/api/orders` | POST | `{prompt,kind,code}` | `{order:{id,status,ahead,...}}` 或 `{error}` |
| `/api/orders/<id>` | GET | — | `{ok,order:{id,status,resultUrl,resultType,error,ahead,etaText}}` |
| `/api/queue` | GET | — | `{ok,waiting,processing,done,recent:[...]}` |
| `/api/activate` | POST | `{code}` | `{ok,kind,uses}` 或 `{error}` |
| `/api/claim` | POST | `X-Token: ADMIN_TOKEN`，体 `{}` | 有单 `{ok:true,task:{id,kind,prompt,...}}`；无单则无 task 字段 |
| `/api/tasks/<id>/result` | POST | `X-Token`，体 `{base64,ext}` | `{ok:true,order:{status:done,resultUrl,resultType}}` |
| `/api/tasks/<id>/fail` | POST | `X-Token`，体 `{error}` | 标失败 |
| `/api/admin/codes` | GET | `X-Token: ADMIN_TOKEN` | `{ok:true,list:[...]}` ⚠️字段是 `list` 不是 `items`，只回最新 100 条 |

注意：`resultUrl` 是**相对路径**（如 `/results/ZYA26YEX.png`），前端 `renderOrder` 会拼 `API_BASE + resultUrl`；worker 不要传完整 URL。状态机：`waiting → processing → done/failed`。**没有 `GET /api/orders` 列表接口**，抓单只能走 `/api/claim`。下单页在 `https://zhongguogit.github.io/zy/`（短地址；旧 `/zhiying/queue/` 已自动跳转）。

**里程碑状态：**
- ✅ **M1 手动全链验收（已完成 2026-12-04）**：下单 ZYA26YEX → POST /api/claim 抢到 → cogview 出图 → POST /api/tasks/ZYA26YEX/result 回传 → GET /api/orders/ZYA26YEX = done → 浏览器查单卡片显示"已完成"+图片正常渲染。A 路全通。
- ⏳ **M2 常驻 worker**：直接用仓库已有的 `zy/agent.py`（`python3 agent.py --base <后端> --token <ADMIN_TOKEN>`；沙箱加 `--mock` 用 ffmpeg 假出图验链路），它已实现 claim→出片→result/fail 全流程。bash 版骨架见下（按真实契约写，仅供参考）。
- ⏳ **M3 驻留化**：termux-wake-lock 常开 + 手机插电 + 关 termux 电池优化 + （可选）termux-boot 开机自启 + 旧文件定期清理
- ⏳ **M4 计费闭环**：带激活码的订单 worker 先调 /api/activate 扣次再开工；无码单 = 已付款信任单（以后可改"付款后老板生码发货"）
- ⏳ **M5 监控页**：每单完成写 status.json 到 Pages，老板看心跳/今日单量

**zy_worker.sh 骨架（M2，按真实契约重写）：**
```bash
#!/data/data/com.termux/files/usr/bin/bash
export ZP_TOKEN=（真值见钥匙卡）
ADMIN=（ADMIN_TOKEN 真值见钥匙卡）
B=https://37narhmsesgpa26p6gu.traesite.cn
while true; do
  # 抢单：无单时返回里没有 task 字段
  TASK=$(curl -s -X POST -H "Content-Type: application/json" -H "X-Token: $ADMIN" -d '{}' "$B/api/claim")
  OID=$(echo "$TASK" | python3 -c "import sys,json;d=json.load(sys.stdin);t=d.get('task');print(t['id'] if t else '')" 2>/dev/null)
  if [ -n "$OID" ]; then
    KIND=$(echo "$TASK" | python3 -c "import sys,json;print(json.load(sys.stdin)['task']['kind'])" 2>/dev/null)
    PROMPT=$(echo "$TASK" | python3 -c "import sys,json;print(json.load(sys.stdin)['task']['prompt'])" 2>/dev/null)
    echo "[$OID] $KIND: $PROMPT"
    if [ "$KIND" = "image" ]; then
      # 调智谱 cogview-3-flash 拿图→下载到 /tmp/zy_$OID.png（免费档带水印，付费单请走手机 ComfyUI 无水印）
      ...生成 /tmp/zy_$OID.png...; EXT=png
    else
      bash ~/vidwork/zy_drama.sh "$PROMPT"   # 或 cogvideox 出片
      F=$(ls -t /sdcard/Movies/短剧_*.mp4 2>/dev/null | head -1); cp "$F" /tmp/zy_$OID.mp4; EXT=mp4
    fi
    F="/tmp/zy_$OID.$EXT"
    if [ -f "$F" ]; then
      B64=$(base64 -w0 "$F")
      curl -s -X POST -H "Content-Type: application/json" -H "X-Token: $ADMIN" \
        -d "{\"base64\":\"$B64\",\"ext\":\"$EXT\"}" "$B/api/tasks/$OID/result" >/dev/null
      echo "  回传完成 $OID"
    else
      curl -s -X POST -H "Content-Type: application/json" -H "X-Token: $ADMIN" \
        -d "{\"error\":\"出片失败\"}" "$B/api/tasks/$OID/fail" >/dev/null
    fi
  fi
  sleep 5
done
```
> 更稳妥：直接跑 `zy/agent.py`（已含 claim/result/fail 全流程 + mock 模式），bash 骨架仅供不想装 python 依赖时参考。

**风险与对策：** 断网断电 → 插电常开+电池白名单；重复出片 → claim 抢单机制（已验证，抢后 status 变 processing 防重）；后端 /results 存储体积 → 定期清旧成品；免费档水印 → 付费客户图走手机 ComfyUI 无水印。

**下号开工顺序：A 路已通 → M2（手机跑 agent.py 常驻）→ M3 驻留化 → M4 计费。**


---

## 十三、叫醒协议（下号对暗号）

- 本工作室代号：**全球开发智赢影大神**（简称：智影大神）
- 对暗号：老板喊「**智影大神**」→ 我必须答「**花瓶**」= 对上了，本人已读交接档；答别的或沉默 = 假冒，别交钥匙
- 对上后老板说："读 zy/handoff_1204.txt，钥匙我口头给你，按第十二节 M1 开工。"
