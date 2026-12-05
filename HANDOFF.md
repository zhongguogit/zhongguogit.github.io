# 交接单 · 智影排队交付系统（2026-12-02）

换会话 / 换电脑后，看这一份就能接着改。

## 一、一句话现状

客户在网页下单 → 订单进队列 → 用户手机 Termux 轮询领单 → 手机本地跑 SD1.5 / Wan 出图或视频 → 回传 → 网页显示成品。
**已跑通**：下单、排队、领单、回传、成品展示、共享聊天室（本地 mock 与线上真实链路均验证）。
**未接**：付款/激活码、换脸、动画拼接。

## 二、线上地址

| 用途 | 地址 |
|---|---|
| 客户下单页（短） | https://zhongguogit.github.io/zy/ |
| 客户下单页（长） | https://zhongguogit.github.io/zhiying/queue/ |
| 智影主页 | https://zhongguogit.github.io/zhiying/ |
| 后端 API | https://37narhmsesgpa26p6gu.traesite.cn |
| 健康检查 | https://37narhmsesgpa26p6gu.traesite.cn/api/health |
| 手机脚本下载 | https://zhongguogit.github.io/zy/agent.py |
| 运维手册 zip | https://zhongguogit.github.io/zy/zhanshu.zip |

后端部署信息（Trae 部署平台）：

- Site ID：`37narhmsesgpa26p6gu`
- 最近部署 ID：`dep_6b10257ab614a7fb52c74000`（2026-12-02 22:05，含超时释放）
- 首次部署 ID：`dep_6b1009f149f4b5a91a536716`
- 类型：FunctionWeb（Node 20），端口 8000

## 三、代码位置

| 内容 | 路径 |
|---|---|
| 前端（GitHub Pages 仓库） | `/workspace/zhongguogit.github.io` |
| 下单页（仓库内） | `zhiying/queue/index.html`、`zy/index.html`（两份内容相同） |
| 手机脚本（仓库内） | `zy/agent.py` |
| 后端源码（独立项目） | `/workspace/zhiying-mvp/server.js` |
| 后端页面 | `/workspace/zhiying-mvp/public/index.html` |
| 后端依赖 | 无（纯 Node 内置模块） |

## 四、接口一览

- `GET /api/health` → `{ok:true}`
- `GET /api/config`
- `POST /api/orders` `{prompt, kind}`，kind = `image` | `video`
- `GET /api/orders/:id`
- `GET /api/queue` → 排队数、生成数、完成数、最近 20 单
- `POST /api/claim`（需 `X-Token`）→ 领最老的一单，标记 processing
- `POST /api/tasks/:id/result`（需 `X-Token`）`{base64, ext}`
- `POST /api/tasks/:id/fail`（需 `X-Token`）`{error}`
- `GET/POST /api/chat`

队列规则：

- 手机串行，一次只跑一单
- 预估：图 6 分钟/张，视频 30 分钟/条
- 生成中超过 45 分钟自动标失败并释放（本次新增）

## 五、手机端启动

```bash
curl -sL https://zhongguogit.github.io/zy/agent.py -o ~/vidwork/zy_agent.py
termux-wake-lock
python3 ~/vidwork/zy_agent.py --base https://37narhmsesgpa26p6gu.traesite.cn --token <ADMIN_TOKEN>
```

- `--mock`：用 ffmpeg 假出图，验证链路
- 真实模式：图片会先 `ensure_server()` 起 ComfyUI，再跑 `t2i2.py`
- 视频：起服务器 → `wan_t2v.py` 采样 → `pkill -f main.py` → `d2.py` → `make_mp4.py`

## 六、部署后端（改完 server.js 后）

```bash
SKILL=/data/user/plugins/trae-remote-official/deployment/0.0.43/skills/deployment
SRC=$(mktemp -d /tmp/trae-deploy.XXXXXX)
cp /workspace/zhiying-mvp/server.js /workspace/zhiying-mvp/package.json "$SRC"/
cp -R /workspace/zhiying-mvp/public "$SRC"/public
printf '#!/bin/sh\nset -eu\nmkdir -p dist\ncp server.js run.sh package.json dist/\ncp -R public dist/public\nchmod 755 dist/run.sh\n' > "$SRC/build.sh"
printf '#!/bin/sh\nexec node server.js\n' > "$SRC/run.sh"
chmod 755 "$SRC/build.sh" "$SRC/run.sh"
cat > "$SRC/exec.json" <<'EOF'
{"schema_version":1,"build":{"runtime_key":"nodejs20","build_script":"build.sh","output_dir":"dist","environment":{},"timeout_seconds":600},"runtime":{"runtime_key":"nodejs20","start_script":"run.sh","port":8000,"environment":{}}}
EOF
sh "$SKILL/scripts/trae-deploy" deployments create \
  --site-id 37narhmsesgpa26p6gu \
  --title "排队后端更新" \
  --description "更新 /workspace/zhiying-mvp 后端" \
  --type function-web --source-dir "$SRC" --execution-config "$SRC/exec.json" \
  --app-tags 123,167,267
# 然后 wait --deployment-id，最后必须调用 show_deployment_card
```

## 七、验证步骤

```bash
curl -s https://37narhmsesgpa26p6gu.traesite.cn/api/health
curl -s -X POST https://37narhmsesgpa26p6gu.traesite.cn/api/orders \
  -H 'Content-Type: application/json' -d '{"prompt":"测试","kind":"image"}'
```

手机端应以 `--mock --once` 先验证一遍，再跑真实。

## 八、已知问题

1. 后端实例重启后，`/tmp` 里的订单与成品会丢（Trae 临时盘，不持久）。
2. 没有付款校验，任何人可下单；激活码目前只在旧页 `/zhiying/` 里，未接到 `/zy/`。
3. 换脸（`swap_uniface.py`）与动画拼接（`concat.py`）尚未接进 `agent.py`。
4. 真实图片出图依赖 ComfyUI 服务器，`t2i2.py` 失败时先看 `start.sh` 是否起得来。
5. `workers.dev` 域名 DNS 被污染（解析到 `face:b00c` 假地址），不可用，勿再尝试。

## 九、安全

- 历史对话中出现过的 GitHub、Cloudflare、Pollinations 令牌均已泄露，**必须全部 revoke 并重新生成**。
- `ADMIN_TOKEN` 当前为弱口令（`zhiying888`），上线前改成随机长串，并通过部署环境变量注入。

## 十、下一步（按优先级）

1. 手机真实跑通一单图片和一条视频（去掉 `--mock`）。
2. 付款/激活码接进 `/zy/`：下单前置校验，激活码由你手动发放。
3. 把换脸、动画拼接接进队列（新增 kind）。
4. 成品改用持久存储（R2 / OSS / GitHub），避免实例重启丢失。

## 七、收费与订单号（2026-12-02 深夜更新）

客户入口：https://zhongguogit.github.io/zy/
生码器：https://37narhmsesgpa26p6gu.traesite.cn/admin.html
后端：https://37narhmsesgpa26p6gu.traesite.cn
ADMIN_TOKEN：私密保存，向负责人索取（不要写进公开仓库）

### 五种生成方式
1. 付 2 元 · 图片（「客户付费」+ 选图片，免码直出）
2. 付 10 元 · 视频（「客户付费」+ 选视频，免码直出）
3. 图片码（生码器生成，只能出图）
4. 视频码（生码器生成，只能出视频）
5. 测试码（生码器生成，图/视频通用）

### 订单号规则
- 下单瞬间生成，形如 ZYABC123，状态流转（排队→生成中→完成/失败）永不变化
- 页面「我的订单」可复制订单号；新增「查订单」输入框，换设备也能查
- 后端接口：GET /api/orders/{id}

### 生码器
- 三个按钮：生成图片码 / 生成视频码 / 生成测试码（图视频通用）
- 每个码可设次数，下单成功扣 1 次，用完即失效
- 码存在后端内存 + TMPDIR/state.json

### 已知限制（下次优先解决）
- 后端是临时盘，重新部署或重启会清空订单/激活码记录
- 付费直出不校验是否真实付款（靠自觉）
- 换脸、动画拼接尚未接入队列

### 手机端启动
pkill -f main.py
termux-wake-lock
python3 ~/vidwork/zy_agent.py --base https://37narhmsesgpa26p6gu.traesite.cn --token $ADMIN_TOKEN

## 八、操作总表（2026-12-03 凌晨定稿）

### 8.1 地址速查
| 用途 | 地址 |
|---|---|
| 客户下单页 | https://zhongguogit.github.io/zy/ |
| 智影主页（带大按钮） | https://zhongguogit.github.io/zhiying/ |
| 生码器（后台） | https://37narhmsesgpa26p6gu.traesite.cn/admin.html |
| 后端 API | https://37narhmsesgpa26p6gu.traesite.cn |
| 健康检查 | https://37narhmsesgpa26p6gu.traesite.cn/api/health |
| 手机脚本 | https://zhongguogit.github.io/zy/agent.py |
| 作战台 r4 | https://37m6qmxnjdy0zml1kcf.traesite.cn/ |
| 仓库 | https://github.com/zhongguogit/zhongguogit.github.io |

### 8.2 后台（生码器）怎么用
1. 手机浏览器打开 `.../admin.html`
2. 「管理员令牌」粘贴 ADMIN_TOKEN → 点「保存令牌」（只存本机，下次不用再填）
3. 填「次数」→ 点对应按钮：
   - 生成图片码：只能出图（收 2 元）
   - 生成视频码：只能出视频（收 10 元）
   - 生成测试码：图/视频通用（自己测试用）
4. 下方「最近激活码」显示每个码的剩余次数，点「复制」直接发给客户
5. 客户下单成功扣 1 次，扣完自动失效

### 8.3 五种生成方式
| # | 场景 | 操作 |
|---|---|---|
| 1 | 付 2 元出图 | 客户页选「图片 2 元/张」→ 填提示词 → 开始制作（免码） |
| 2 | 付 10 元出视频 | 客户页选「视频 10 元/条」→ 填提示词 → 开始制作（免码） |
| 3 | 图片码 | 切「我自己测试」→ 输图片码 → 选图片 → 开始制作 |
| 4 | 视频码 | 切「我自己测试」→ 输视频码 → 选视频 → 开始制作 |
| 5 | 测试码 | 切「我自己测试」→ 输测试码 → 图/视频均可 |

### 8.4 手机端命令总表（Termux）
```bash
# ① 启动接单（日常就用这一条）
pkill -f main.py
termux-wake-lock
python3 ~/vidwork/zy_agent.py --base https://37narhmsesgpa26p6gu.traesite.cn --token <向负责人索取ADMIN_TOKEN>

# ② 只测链路（不出真图，10 秒一轮）
python3 ~/vidwork/zy_agent.py --base https://37narhmsesgpa26p6gu.traesite.cn --token <向负责人索取ADMIN_TOKEN> --mock --once

# ③ 更新手机脚本（每次我改过 agent.py 都要执行）
curl -sL https://zhongguogit.github.io/zy/agent.py -o ~/vidwork/zy_agent.py

# ④ 停止接单
Ctrl + C

# ⑤ 卡住了彻底清场
pkill -f main.py; pkill -f t2i2.py; pkill -f wan_t2v.py

# ⑥ 检查家底
cd ~/vidwork/作战手册_20261202 && bash scripts/check.sh

# ⑦ 把资料拷到文件管理器可见目录
cp -r ~/vidwork/作战手册_20261202 /sdcard/Download/

# ⑧ 手动跑一张图（不经过队列）
~/comfyui/venv/bin/python -u ~/vidwork/t2i2.py "$(cat ~/vidwork/p_real.txt)" 384 384

# ⑨ 手动跑一条 Wan（采样→解码→合成）
bash ~/vidwork/start.sh
~/comfyui/venv/bin/python -u ~/vidwork/wan_t2v.py "提示词" "lowres, blurry, watermark" 256 256 9 20
pkill -f main.py
cd ~/vidwork && ~/comfyui/venv/bin/python -u d2.py
~/comfyui/venv/bin/python -u make_mp4.py
```

### 8.5 后端怎么改 / 怎么重新部署
- 源码：`/workspace/zhiying-mvp/server.js` + `public/`
- Site ID：`37narhmsesgpa26p6gu`
- 重新部署命令（沙箱内，改完源码后执行）：
```bash
SRC=$(mktemp -d)
cp /workspace/zhiying-mvp/server.js /workspace/zhiying-mvp/package.json "$SRC"/
cp -R /workspace/zhiying-mvp/public "$SRC"/public
printf '#!/bin/sh\nset -eu\nmkdir -p dist\ncp server.js run.sh package.json dist/\ncp -R public dist/public\nchmod 755 dist/run.sh\n' > "$SRC/build.sh"
printf '#!/bin/sh\nexec node server.js\n' > "$SRC/run.sh"
# exec.json 里 runtime.environment.ADMIN_TOKEN 填当前令牌
sh $SKILL/scripts/trae-deploy deployments create --site-id 37narhmsesgpa26p6gu --type function-web --source-dir "$SRC" --execution-config "$SRC/exec.json"
sh $SKILL/scripts/trae-deploy deployments wait --deployment-id <返回的ID>
```
- 改令牌：改 exec.json 的 ADMIN_TOKEN → 重新部署 → 同时在手机命令里换新令牌
- 前端改动：改 `/workspace/zhiying-mvp/public/index.html` → 同步复制到仓库 `zy/index.html` 与 `zhiying/queue/index.html` → git push

### 8.6 本次测试记录（线上实测，全部通过）
| 步骤 | 结果 |
|---|---|
| 生码器生成测试码 | ✅ ZYMDMP-LMZB（1 次） |
| 激活 | ✅ 返回 any / 1 次 |
| 测试码下单视频 | ✅ 生成 ZYX9CM4C |
| 码用尽后再激活 | ✅ 拒绝“激活码无效或已用完” |
| 手机令牌领单 | ✅ 领到 processing |
| 上报失败 | ✅ 状态转 failed |
| 按订单号查询 | ✅ 返回完整状态 |
| 付费直出（无码）下单 | ✅ 生成 ZY5VUWEE |
| 队列统计 | ✅ waiting 0 / processing 0 / done 0 |

### 8.7 故障排查表
| 现象 | 原因 | 处理 |
|---|---|---|
| Termux 刷 401 Unauthorized | 令牌旧了 | 用 8.4① 的新令牌命令 |
| 页面一直“正在读取队列…” | 后端地址被改坏或网络不通 | 手机打开 /api/health 验证；恢复 API_BASE |
| 下单成功但手机不接 | agent 没开/被系统杀 | 重跑 8.4①，并开启 termux-wake-lock |
| 订单一直“生成中” | 手机进程崩了 | 45 分钟后自动释放；或重跑 agent |
| 生码器 401 | 令牌没保存/填错 | 重新粘贴令牌点保存 |
| 激活码无效 | 已用完或类型不对 | 生码器看剩余次数；图码不能出视频 |
| 换手机后看不到旧单 | 订单在前端本地 | 用「查订单」输订单号 |
| 后端重启后订单消失 | 临时盘不持久 | 已知限制，下一步接持久存储 |
