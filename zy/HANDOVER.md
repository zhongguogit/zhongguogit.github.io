# 总交接单 · 智影全系统（2026-12-03 · 详版）

> **新会话第一件事：从第 0 章读起，读完整份再动手。**
> 读完这份不需要再问用户"现在什么情况"，也不要重复排查第七章的已排除项。
> 上一版：`交接单_智影排队系统_20261202.md`、`交接单_花屏排查_20261203.md`（结论已并入本单）。

---

## 零、30 秒速读

用户（个人开发者，中文交流，积分紧张）手里有两套东西，**都已跑通**：

| 系统 | 状态 | 一句话 |
|---|---|---|
| **智影排队系统**（线上） | ✅ 已上线 | 客户网页下单 → 后端队列 → 手机 Termux 轮询领单 → 手机本地出图/出视频 → 回传 → 页面显示 |
| **手机本地出片链路**（离线 CPU） | ✅ 已跑通 | 文生图 SD1.5、文生视频 Wan2.1（采样→滑窗解码→合成 mp4→相册）、换脸、多段拼接 |

**当前唯一的"问题"**：视频质量偏低（糊/少量花屏）。根因已定：**Q4/Q3 量化 + CPU + 256 分辨率的能力上限，不是 bug**（详见第七章）。用户对此已认可。

**当前唯一的待办**：无强制项。可选优化见第十章。

---

## 一、全部地址与凭证（背下来）

### 1.1 线上地址

| 用途 | 地址 |
|---|---|
| **智影智能体主页** | https://zhongguogit.github.io/zhiying/ |
| **客户下单页（短链，主入口）** | https://zhongguogit.github.io/zy/ |
| 客户下单页（长链，内容相同） | https://zhongguogit.github.io/zhiying/queue/ |
| 二维码页（两个码） | https://zhongguogit.github.io/qr/ |
| **后端 API** | https://37narhmsesgpa26p6gu.traesite.cn |
| 健康检查 | https://37narhmsesgpa26p6gu.traesite.cn/api/health |
| **生码器（后台）** | https://37narhmsesgpa26p6gu.traesite.cn/admin.html |
| 手机接单脚本下载 | https://zhongguogit.github.io/zy/agent.py |
| 诊断脚本 | https://zhongguogit.github.io/zy/diag2.py |
| 运维手册 zip | https://zhongguogit.github.io/zy/zhanshu.zip |
| 旧作战台 r4（**本沙箱不可部署，见 6.4**） | https://37m6qmxnjdy0zml1kcf.traesite.cn/ |
| GitHub 仓库 | https://github.com/zhongguogit/zhongguogit.github.io |

### 1.2 凭证

| 名称 | 值 | 备注 |
|---|---|---|
| **ADMIN_TOKEN** | `$ADMIN_TOKEN` | 生码器登录 / 手机 agent `--token`。**只写在本文件与私聊**，不要提交进公开仓库、不要写进前端 |
| 旧口令 | `zhiying888` | **已作废**，用了会 401，不要再用 |
| 后端 Site ID | `37narhmsesgpa26p6gu` | FunctionWeb / Node 20 / 端口 8000 |
| 作废的 Site ID | `37m6qmxnjdy0zml1kcf` | 旧作战台，**本沙箱 `deploy target not found`** |
| GitHub Token | 已泄露，需用户 reissue | 见 6.3 |

**安全欠账（未完成）**：历史对话泄露过 GitHub / Cloudflare / Pollinations 令牌，全部需要 revoke 重发。下一个会话应主动提醒用户办这件事。

---

## 二、代码地图（沙箱内，全是绝对路径）

### 2.1 前端（GitHub Pages 仓库）

```
/workspace/zhongguogit.github.io/
├── zy/
│   ├── index.html          ★ 客户下单页（短链主入口）
│   ├── agent.py            ★ 手机接单脚本（线上副本，手机 curl 这个）
│   ├── diag2.py             诊断脚本：打印手机 ~/vidwork 下全部 .py + latent 数值 + 单帧解码
│   ├── diag_vae.py          早期诊断：只验 VAE 单帧
│   └── zhanshu.zip          运维手册打包
├── zhiying/
│   ├── index.html          ★ 智影智能体主页（带大按钮 + 二维码入口）
│   ├── devpros.html
│   ├── qr.png
│   └── queue/
│       └── index.html      ★ 客户下单页（长链）——与 zy/index.html 内容必须一致
├── qr/
│   ├── index.html            二维码展示页
│   ├── agent.png             指向智影智能体主页
│   └── zy.png                指向下单页
└── devbench/                 ★ 作战台（r3，本地已更新但未发布，见 6.4）
```

**铁律**：`zy/index.html` 与 `zhiying/queue/index.html` 是**两份物理文件**，改前端必须两份同步改、一起提交，否则两个入口行为不一致。

### 2.2 后端（Node，无第三方依赖）

```
/workspace/zhiying-mvp/
├── server.js                ★ 后端主程序（纯 Node 内置模块，不需要 npm install）
├── package.json
├── agent.py                 手机脚本副本（与 zy/agent.py 同步）
├── data/state.json          运行期状态（部署后位置）
└── public/
    ├── index.html           后端自带页面（一般不用，客户走 GitHub Pages）
    ├── admin.html         ★ 生码器（管理员页面）
    └── results/             成品暂存
```

### 2.3 文档与作战台

```
/workspace/
├── 总交接单_20261203.md              ★ 本文件，以此为准
├── 交接单_智影排队系统_20261202.md    历史版（含部署细节，已被本单覆盖）
├── 交接单_花屏排查_20261203.md        花屏专项（结论并入第七章）
├── fenshen_devbench.html           ★ 作战台源文件（已更新为 r3：五合一命令表 + 关联链路）
├── fenshen_devbench_r3_20261203.html   r3 完整副本（给用户导出/换手机用）
└── fenshen_devbench_data_r3_20261203.json  r3 纯数据 JSON
```

---

## 三、业务链路（怎么接通的，逐段可验证）

```
[客户] 打开 zhongguogit.github.io/zy/
   │  选图片/视频、填提示词、输激活码 或 直接付 2元/10元
   ▼
[下单] POST https://37narhmsesgpa26p6gu.traesite.cn/api/orders
   │  后端生成订单号 ZYxxxxxx（形如 ZYX9CM4C，此后永不变化）
   │  状态 = waiting，同时如果带 code 则扣 1 次激活码
   ▼
[队列] 后端按先来后到排队；手机串行，一次只跑一单
   ▲
   │  POST /api/claim（Header: X-Token = ADMIN_TOKEN）
   │  取最老的一单，状态 waiting → processing
[手机] Termux 跑 zy_agent.py，每 5 秒轮询一次
   │  图片：ensure_server() 起 ComfyUI → t2i2.py 出图 → 读 PNG
   │  视频：start.sh 起服务器 → wan_t2v.py 采样（存 latent）
   │        → pkill -f main.py（必须，腾内存）→ d2.py 滑窗解码
   │        → make_mp4.py 合成 → 读 ~/storage/pictures/wan.mp4
   ▼
[回传] POST /api/tasks/{订单号}/result  body {base64, ext}
   │  成功 → 状态 done，成品存后端 /tmp 并可被前端取
   │  失败 → POST /api/tasks/{订单号}/fail {error} → 状态 failed
   ▼
[客户] 页面每 8 秒轮询订单状态，成品直接展示/下载
       换设备也能用「查订单」输入订单号查：GET /api/orders/{id}
```

**关键机制**
- 订单号 `ZY` + 6 位大写字母数字，**下单瞬间生成且永不改变**（状态变了号也不变）。
- 生成中超过 **45 分钟**自动标失败并释放队列（防止手机崩了卡死队列）。
- 手机端失败会重试，最终失败才上报 failed。

---

## 四、后端接口全表

| 方法 | 路径 | 鉴权 | 请求体 | 说明 |
|---|---|---|---|---|
| GET | `/api/health` | 无 | — | `{ok:true}`，存活检查 |
| GET | `/api/config` | 无 | — | 前端基础配置 |
| POST | `/api/orders` | 无 | `{prompt, kind, code?}` | kind=`image`\|`video`；带 code 时校验并扣次数；返回订单号 |
| GET | `/api/orders/:id` | 无 | — | 按订单号查完整状态（跨设备） |
| GET | `/api/queue` | 无 | — | `{waiting, processing, done, recent[20]}` |
| POST | `/api/claim` | `X-Token` | `{}` | 领最老一单，waiting→processing，返回 `{task}` 或 `{task:null}` |
| POST | `/api/tasks/:id/result` | `X-Token` | `{base64, ext}` | 回传成品，状态→done |
| POST | `/api/tasks/:id/fail` | `X-Token` | `{error}` | 标记失败，释放队列 |
| GET | `/api/chat` | 无 | — | 读聊天室消息 |
| POST | `/api/chat` | 无 | `{name,text}` | 发聊天室消息 |
| POST | `/api/activate` | 无 | `{code}` | 校验激活码 → `{ok, kind, uses}` |
| POST | `/api/admin/codes` | `X-Token` | `{kind, uses}` | 生成激活码，kind=`image`\|`video`\|`any` |
| GET | `/api/admin/codes` | `X-Token` | — | 列最近激活码及剩余次数 |

**验证命令（复制即用）**

```bash
# 存活
curl -s https://37narhmsesgpa26p6gu.traesite.cn/api/health

# 直接下一单（绕开网页）
curl -s -X POST https://37narhmsesgpa26p6gu.traesite.cn/api/orders \
  -H 'Content-Type: application/json' -d '{"prompt":"测试","kind":"image"}'

# 查订单
curl -s https://37narhmsesgpa26p6gu.traesite.cn/api/orders/ZYXXXXXX

# 队列统计
curl -s https://37narhmsesgpa26p6gu.traesite.cn/api/queue
```

---

## 五、收费体系

### 5.1 五种生成方式（用户已确认的口径）

| # | 场景 | 页面操作 | 要不要码 |
|---|---|---|---|
| 1 | 付 2 元出图 | 客户页选「图片 2 元/张」→ 填提示词 → 开始制作 | 不要 |
| 2 | 付 10 元出视频 | 客户页选「视频 10 元/条」→ 填提示词 → 开始制作 | 不要 |
| 3 | 图片码 | 切「我自己测试」→ 输图片码 → 选图片 | 要（只能出图） |
| 4 | 视频码 | 切「我自己测试」→ 输视频码 → 选视频 | 要（只能出视频） |
| 5 | 测试码 | 切「我自己测试」→ 输测试码 → 图/视频均可 | 要（通用） |

> 方式 3/4/5 的码**全部由生码器生成**；方式 1/2 免码直出。
> 通用码（图视频都能用）只作为"测试码"存在，不对外售卖——避免客户拿一张码做 10 元视频。

### 5.2 生码器怎么用（后台操作）

1. 手机/电脑浏览器打开 `https://37narhmsesgpa26p6gu.traesite.cn/admin.html`
2. 「管理员令牌」粘贴 `$ADMIN_TOKEN` → 点「保存令牌」（只存本机浏览器）
3. 填「次数」（这张码能用几次）→ 点对应按钮：
   - **生成图片码** → 只能出图（对应收 2 元）
   - **生成视频码** → 只能出视频（对应收 10 元）
   - **生成测试码（图/视频通用）** → 自己测试用
4. 下方「最近激活码」列表：显示每个码的类型 + 剩余次数，点「复制」发给客户
5. 客户每下单成功一次扣 1 次，扣完自动失效；再用会提示"激活码无效或已用完"

### 5.3 订单号规则

- 下单瞬间生成，形如 `ZYABC123`（ZY + 6 位）
- 排队 → 生成中 → 完成/失败，**全程同一个号，永不改变**
- 页面「我的订单」可复制订单号；「查订单」输入框换设备也能查
- 客户报号给你，你用 `GET /api/orders/{id}` 就能查

---

## 六、运维手册（改代码 / 重新部署）

### 6.1 改前端（下单页、主页、二维码页）

```bash
cd /workspace/zhongguogit.github.io
# 改 zy/index.html 后，必须同步：
cp zy/index.html zhiying/queue/index.html
git add -A
git commit -m "说明改了什么"
git push "https://zhongguogit:<GITHUB_TOKEN>@github.com/zhongguogit/zhongguogit.github.io.git" main
# 约 30 秒生效，验证：
curl -s -o /dev/null -w "%{http_code}\n" https://zhongguogit.github.io/zy/
```

### 6.2 改后端并重新部署（完整命令，照抄）

```bash
SKILL=/data/user/plugins/trae-remote-official/deployment/0.0.43/skills/deployment
SRC=$(mktemp -d /tmp/trae-deploy.XXXXXX)
cp /workspace/zhiying-mvp/server.js /workspace/zhiying-mvp/package.json "$SRC"/
cp -R /workspace/zhiying-mvp/public "$SRC"/public
printf '#!/bin/sh\nset -eu\nmkdir -p dist\ncp server.js run.sh package.json dist/\ncp -R public dist/public\nchmod 755 dist/run.sh\n' > "$SRC/build.sh"
printf '#!/bin/sh\nexec node server.js\n' > "$SRC/run.sh"
chmod 755 "$SRC/build.sh" "$SRC/run.sh"
cat > "$SRC/exec.json" <<'EOF'
{"schema_version":1,"build":{"runtime_key":"nodejs20","build_script":"build.sh","output_dir":"dist","environment":{},"timeout_seconds":600},"runtime":{"runtime_key":"nodejs20","start_script":"run.sh","port":8000,"environment":{"ADMIN_TOKEN":"$ADMIN_TOKEN"}}}
EOF
sh "$SKILL/scripts/trae-deploy" deployments create \
  --site-id 37narhmsesgpa26p6gu \
  --title "排队后端更新" \
  --description "更新 zhiying-mvp 后端" \
  --type function-web --source-dir "$SRC" --execution-config "$SRC/exec.json" \
  --app-tags 123,167,267
# 拿到 deployment id 后必须等它完成：
sh "$SKILL/scripts/trae-deploy" deployments wait --deployment-id <上面的ID>
# 最后调用 show_deployment_card 告知用户
```

**改令牌流程**：改 `exec.json` 的 `runtime.environment.ADMIN_TOKEN` → 重新部署 → **手机启动命令里的 `--token` 同步换新** → 生码器页面重新保存令牌。

### 6.3 GitHub 推送凭证

当前推送命令里的 token（`ghp_...`）**已泄露，需用户重新生成**。新 token 生成后，把 6.1 里的 `<GITHUB_TOKEN>` 替换掉即可。仓库：`zhongguogit/zhongguogit.github.io`，分支 `main`。

### 6.4 作战台（重要，别踩坑）

- 源文件：`/workspace/fenshen_devbench.html`（单文件应用，数据存在 `<script id="embedded-state">` 里）
- 结构：`{"meta":{revision,updatedAt,schemaVersion},"config":{...},"conversations":[],"notes":[],"topics":[...],"agents":[...],"courses":[...],...}`
- 用户导出的两个副本（已生成）：
  - `/workspace/fenshen_devbench_r3_20261203.html`（完整副本，换手机直接传这个）
  - `/workspace/fenshen_devbench_data_r3_20261203.json`（纯数据，用页面「导入数据 JSON」恢复）
- **本沙箱只有 1 个可部署站点 `37narhmsesgpa26p6gu`**。旧作战台 `37m6qmxnjdy0zml1kcf` 部署会报 `SERVICE_993500 deploy target not found`——**它属于另一个会话/账号，本沙箱无权覆盖**。
- 解决办法（三选一）：
  1. 把 `fenshen_devbench.html` 放到后端 `public/` 下，部署后从 `https://37narhmsesgpa26p6gu.traesite.cn/fenshen_devbench.html` 访问；
  2. 放到 GitHub Pages：`zhongguogit.github.io/devbench/index.html`（最稳，但要用户同意改仓库）；
  3. 用户手动下载副本 HTML，本地打开（数据在文件里，功能不依赖服务器）。

**r3 已做的更新**（2026-12-03）
1. 总命令表：`四合一` → **`五合一`（定版 2026-12-03）**
2. 新增 **B · 文生视频五步**（插电 → start.sh → wan_t2v.py → pkill+d2.py → make_mp4.py），含实测数据表和提示词规则
3. 新增 **B2 · 手感参考**（256简单=20分钟正常 / 256复杂=71分钟花屏 / 192简单=45分钟糊）
4. 新增 **E · 智影接单**（启动、测链路、更新脚本、清场）
5. 新增整节 **🔗 关联链路 · 智能体 ↔ 下单页 ↔ 后端 ↔ 手机**：四个入口网址、后端与后台、六段数据流图、三种验证方式、三个最容易踩的坑
6. 导航栏加 `🔗 关联链路与全部网址`
7. `embedded-state` 的 `meta.revision` → **3**，`updatedAt` 更新，`notes` 追加 r3 记录

---

## 七、文生视频质量：已定位（**不要重复排查**）

### 7.1 结论

**不是 bug，是配置能力上限**，用户已认可。

- 「花屏（彩色噪点/色块）」= 提示词太复杂（如"特工举枪射击"）+ 分辨率偏高，1.3B Q4 量化模型理解不了 → 输出混乱
- 「糊」= 192×192 分辨率过低，正常质量损失
- 192×192 + 简单提示词实测：画面是**清晰人形**（金发女士），仅偏糊，**无彩色噪点**

### 7.2 模型事实（`wan_t2v.py` 内嵌 workflow，已核实）

```
unet  : UnetLoaderGGUF   wan13b_q4.gguf                     Wan2.1 1.3B，Q4 量化
clip  : CLIPLoaderGGUF   umt5_q3.gguf  (type=wan)           文本编码器，Q3 量化
vae   : VAELoader        wan21_vae.safetensors
latent: EmptyHunyuanLatentVideo  {width,height,length,batch_size}
采样  : ModelSamplingSD3 shift=8.0
        KSampler euler + simple, cfg=6.0, denoise=1.0, seed=42（固定）
保存  : SaveLatent, filename_prefix=WAN_LAT
脚本默认: 256×256, 17 帧, 10 步（实际调用常用 9 帧 / 20 步）
```

**注意**：该脚本**没有** `embd_mmap.npy` 的读写，文本编码走 ComfyUI `CLIPTextEncode` 节点。此前"UMT5 嵌入缓存损坏"的假设**已排除**。

### 7.3 实测数据（估时用）

| 配置 | 采样耗时 | 结果 |
|---|---|---|
| 256×256 / 9 帧 / 20 步 / **简单**提示词（latent 00001） | ~20 分钟 | ✅ 正常 |
| 256×256 / 9 帧 / 20 步 / **复杂**提示词（00002，特工举枪） | 71 分钟 | ❌ 花屏 |
| 192×192 / 9 帧 / 20 步 / 简单提示词（00003） | 45 分钟 | ⚠️ 正常但偏糊 |

### 7.4 提示词与参数规则

**提示词**
- 一个主体、一句话：`a blonde woman standing, cinematic`、`a cat sitting on grass`
- 避免：复杂动作（射击/打斗/翻滚）、多物体、精细道具、快速运动
- 用英文，效果明显好于中文

**参数**
- 分辨率：**256×256 是甜点**（192 太糊；再高 OOM）
- 帧数：9（13 帧以上需先验证内存）
- 步数：20 起步；要细节可 25~30（时间 +25%~50%）
- seed **固定 42**：同一提示词永远出同一画面。要多样性必须在 `wan_t2v.py` 里改成随机

**质量天花板（要对客户如实说）**
Q4 权重 + Q3 文本编码器 + 256 分辨率 + CPU，只能到"能认出是什么"的水平，**达不到商用精致度**。要更好只有两条路：换更大模型 / 换更强硬件（GPU 或云）。

### 7.5 已排除的假设（**不要再查这些**）

| 假设 | 结论 | 依据 |
|---|---|---|
| 网络问题 | ✗ 无关 | 全本地 CPU，走 127.0.0.1 |
| 必须无网状态 | ✗ 无关 | 联网只影响接单/上传 |
| make_mp4 合成出错 | ✗ 无关 | 单帧 PNG 正常，帧图本身没问题 |
| d2.py 解码错、要用 decode_full | ✗ 反过来 | d2.py 正常；`decode_full.py` 才是花的（12-02 已记载 fp16 全量解码 CPU 数值崩坏） |
| 多线程导致花屏 | ✗ 无关 | `OMP_NUM_THREADS=1` 一样花 |
| UMT5 嵌入缓存损坏 | ✗ 无关 | 该脚本无 embd_mmap 读写 |
| latent 完全崩坏 | ✗ 部分 | 复杂提示词下崩，简单提示词正常 |

---

## 八、手机端（Termux）环境与命令总表

### 8.1 环境事实

- 安卓手机，**离线 CPU** 跑 ComfyUI，不联网也能出片
- 内存：总 5.6G，可用约 2.2G。**解码前必须 `pkill -f main.py` 腾内存**，否则被 `Killed`
- 必开 `termux-wake-lock`，否则系统休眠杀进程
- **必须插充电器**：长任务 45~70 分钟，不插电会降频 + 掉电中断
- 电池注意：用户常忘记插电，开始前提醒一句

### 8.2 目录

```
~/vidwork/                          所有脚本
~/comfyui/ComfyUI/                  ComfyUI 本体
~/comfyui/venv/bin/python           唯一可用的 Python（所有脚本都用它跑）
~/comfyui/ComfyUI/output/           采样产物 WAN_LAT_0000N_.latent
~/vidwork/frames/                   解码帧 s000.png ~ s008.png
~/vidwork/mp4_frames/               make_mp4 中间帧 f000.png...
~/vidwork/shots/                    多段拼接的分镜 mp4
~/storage/pictures/                 成片 wan.mp4（相册可见）
~/storage/downloads/                导出给 AI 的中转目录（用文件管理器"下载"能看到）
```

### 8.3 脚本清单

| 脚本 | 作用 | 状态 |
|---|---|---|
| `zy_agent.py` | 接单轮询主程序（网页下单走这条） | ✅ 线上版 |
| `t2i2.py` / `t2i2_fast.py` | 文生图 SD1.5（384 上限，必须 fp8，512 OOM） | ✅ |
| `wan_t2v.py` | Wan2.1 文生视频**采样**，存 latent | ✅ 已核实内容 |
| `d2.py` | **滑窗解码（唯一正确的解码方式）** | ✅ 必须用 |
| `decode_full.py` | 全量解码 → 花屏/黑线 | ❌ 已废弃，别用 |
| `decode_slide.py` | 用户自定义解码（base64 写入，实际内容未核实） | ⚠️ 优先用 d2.py |
| `make_mp4.py` | 9 帧循环 5 遍 → ffmpeg → `~/storage/pictures/wan.mp4` | ✅ |
| `concat.py` | 多段拼接 → `drama.mp4` | ✅ |
| `swap_uniface.py` / `run_swap.sh` | 抽帧换脸 | 📌 未接入队列 |
| `check.sh` | 家底自检 | ✅ |
| `start.sh` | 启动 ComfyUI 服务器 | ✅ |
| `sp_shim/` | sentencepiece 替身（装不上的包） | ⚠️ 别删 |
| `embd_mmap.npy` | UMT5 嵌入磁盘缓存（约 2G） | ⚠️ 别删 |

**备份包缺两个脚本**：`scripts/` 备份里**没有 `wan_t2v.py` 和 `t2i2.py`**，这两个只在用户手机上，必须单独留存。

### 8.4 命令总表（照抄即可）

**① 接单（每天就这一条）**
```bash
pkill -f main.py
termux-wake-lock
python3 ~/vidwork/zy_agent.py --base https://37narhmsesgpa26p6gu.traesite.cn \
  --token $ADMIN_TOKEN
```

**② 只测链路（假图假视频，10 秒一轮）**
```bash
python3 ~/vidwork/zy_agent.py --base https://37narhmsesgpa26p6gu.traesite.cn \
  --token $ADMIN_TOKEN --mock --once
```

**③ 更新手机脚本（agent.py 改过就同步）**
```bash
curl -sL https://zhongguogit.github.io/zy/agent.py -o ~/vidwork/zy_agent.py
```

**④ 停止 / 清场**
```bash
Ctrl + C                                          # 停止接单
pkill -f main.py; pkill -f t2i2.py; pkill -f wan_t2v.py   # 彻底清
```

**⑤ 手动出一张图**
```bash
bash ~/vidwork/start.sh                 # 等到 8188 就绪
~/comfyui/venv/bin/python -u ~/vidwork/t2i2.py "提示词" 384 384
cp "$(ls -t ~/comfyui/ComfyUI/output/t2i2_*.png | head -1)" ~/storage/pictures/ && echo ok
```

**⑥ 手动出一条视频（五步，顺序绝对不能反）**
```bash
# ① 插电 + 防休眠
termux-wake-lock

# ② 起服务器（采样必须要，等到出现 8188 / 200）
bash ~/vidwork/start.sh

# ③ 采样（要服务器在线）
cd ~/vidwork && ~/comfyui/venv/bin/python -u wan_t2v.py \
  "a blonde woman standing, cinematic" "blurry, low quality" 256 256 9 20
# 成功标志：DONE x 分钟 + OUTPUT: .../WAN_LAT_0000N_.latent

# ④ 关服务器腾内存（解码必须关，不关会被 Killed）
pkill -f main.py
sleep 3
free -m                                  # available 需 ≥1500

# ⑤ 解码（滑窗）+ 合成进相册
cd ~/vidwork && ~/comfyui/venv/bin/python -u d2.py     # 见到 DONE_OK，帧数 9
~/comfyui/venv/bin/python -u make_mp4.py                # 成片 ~/storage/pictures/wan.mp4
```

**⑦ 多段拼接（超短剧）**
```bash
mkdir -p ~/vidwork/shots
cp 你的分镜.mp4 ~/vidwork/shots/01.mp4      # 命名 01/02/03 递增
cd ~/vidwork && ~/comfyui/venv/bin/python -u concat.py   # → drama.mp4
```

**⑧ 抽帧换脸**
```bash
termux-wake-lock
# 素材：源视频放 ~/storage/shared/video/src/，参考照放 ~/storage/shared/video/in/faces/
bash ~/vidwork/run_swap.sh
ls -lh ~/storage/shared/video/out/          # 成品_时间.mp4
```

**⑨ 导出脚本给 AI 看**
```bash
cp ~/vidwork/xxx.py ~/storage/downloads/xxx.py
# 然后在聊天里点上传，从「下载」文件夹选
```

**⑩ 家底自检**
```bash
cd ~/vidwork/作战手册_20261202 && bash scripts/check.sh
cp -r ~/vidwork/作战手册_20261202 /sdcard/Download/
```

---

## 九、故障排查大表

| 现象 | 原因 | 处理 |
|---|---|---|
| Termux 刷 **401 Unauthorized** | 令牌旧了（用了 `zhiying888`） | 换成本单 1.2 的 ADMIN_TOKEN，照 8.4① 重跑 |
| `URLError` / 连不上 `127.0.0.1:8188` | ComfyUI 服务器没起 | 先 `bash ~/vidwork/start.sh` 等就绪（采样必须要服务器） |
| 解码进程被 **`Killed`** | 内存不足（OOM） | 先 `pkill -f main.py`，`free -m` 看 available ≥1500；关掉其他 App |
| 视频**花屏**（彩色噪点） | 提示词太复杂 / 分辨率过高 | 改简单提示词 + 256×256（第七章） |
| 视频**糊** | 分辨率低（192）或 Q4 量化 | 用 256；这是天花板不是故障 |
| 采样 **70 分钟**还没完 | 复杂提示词 + CPU | 属正常耗时，**别中途杀进程**，杀了前面全白费 |
| 页面一直"正在读取队列…" | 后端地址坏或网络不通 | 手机开 `/api/health` 验证；恢复 API_BASE |
| 下单成功但**手机不接单** | agent 没开/被系统杀 | 重跑 8.4①，并开 `termux-wake-lock` |
| 订单一直"**生成中**" | 手机进程崩了 | 45 分钟自动释放；或重跑 agent |
| 生码器 **401** | 令牌没保存/填错 | 重新粘贴令牌点保存 |
| 激活码无效 | 已用完 / 类型不对 | 生码器看剩余次数；图码不能出视频 |
| 换手机看不到旧单 | 订单存在前端本地 | 用「查订单」输订单号 |
| 后端重启后订单/码全没了 | 临时盘不持久 | 已知限制（第十章） |
| 作战台部署报 `deploy target not found` | site id `37m6qmxnjdy0zml1kcf` 不属本沙箱 | 见 6.4，三选一 |
| `start.sh` 起不来 | 端口占用 / 上次没杀干净 | `pkill -f main.py` 后重试；看 `~/comfyui` 日志 |

---

## 十、已知限制与待办（按优先级）

1. **后端不持久**：订单与激活码在 `/tmp`，重新部署或重启即清空 → 接持久存储（R2 / OSS / GitHub / 挂载 data 目录）。
2. **付费不校验**：方式 1、2 完全靠自觉，无真实支付回调 → 需接支付，由用户确认后放行。
3. **视频复杂动作容易花屏**（当前最大短板）→ 研发方向见第十五章。
4. **seed 固定 42**：同一提示词永远同一画面 → 改随机。
5. **换脸、多段拼接未接入队列**（`swap_uniface.py`、`concat.py` 还只能手动跑）。
6. **令牌泄露未清理**：GitHub / Cloudflare / Pollinations 都要 revoke 重发。
7. **前端视频预估时间（30 分钟）与实测不符** → 建议文案改成 45~60 分钟。
8. **作战台无法远程更新**（6.4）→ 需决定长期放哪（后端 public / GitHub Pages / 本地文件）。
9. **`.git` 里可能残留明文 token**（历史提交）→ 建议清理或换仓库。

---

## 十一、换手机 / 重开会话恢复步骤

1. 新手机装 Termux，按旧作战台 `scripts/` 重装 ComfyUI + 模型：
   `wan13b_q4.gguf`、`umt5_q3.gguf`、`wan21_vae.safetensors`、SD1.5。
2. 把 `scripts/` 里脚本拷回 `~/vidwork/`（`d2.py`、`make_mp4.py`、`concat.py`、`swap_uniface.py`、`run_swap.sh`、`check.sh`）。
   ⚠️ **`wan_t2v.py` 和 `t2i2.py` 备份包里没有**，必须从旧手机导出或找用户要。
3. 跑 `check.sh` 核对；`sp_shim/`、`embd_mmap.npy` 别删。
4. `WAN_LAT_*.latent` 若没备份，需重采样（20~70 分钟）。
5. 照 8.4① 重跑接单，用 8.4② `--mock --once` 先验通路。
6. 作战台数据恢复：传入 `fenshen_devbench_r3_20261203.html`，或用页面「导入数据 JSON」选 `fenshen_devbench_data_r3_20261203.json`。

---

## 十二、给下一个 AI 的工作要求（**必须遵守**）

1. **不要套通用手册、不要凭空猜**。手机脚本全是用户自己/Trae 改过的自定义版，改任何东西之前先读真实文件内容。
2. **不要在未验证的情况下宣称"已修复"**。每个结论必须有终端输出或相册截图佐证。
3. **一次只改一个变量**，否则说不清是哪个起的作用。
4. **采样要服务器、解码要杀服务器**——内存顺序不能乱。
5. 用户**积分紧张**：先给最可能的单步验证，不要一次铺开多条排查线。
6. 用户说"停"就停，不要继续自动推进下一步。
7. 用户中文交流，**回复要短**、命令要能直接照抄，别写长篇分析。
8. 文档放 `/workspace/` 下，文件名带日期。
9. 第七章的"已排除假设"**不要重新排查**，那是花了几个小时验证出来的。
10. 涉及令牌/密码，只写进交接单，不要写进前端或公开仓库。

---

## 十三、变更历史

| 日期 | 变更 | 证据 |
|---|---|---|
| 2026-11-27 | SD1.5 文生图定版（384 上限，fp8） | 已定版 |
| 2026-11-29 | 抽帧换脸合视频定版 | 已定版 |
| 2026-12-02 | Wan 2.1 文生视频跑通；滑窗解码消除横向黑线 | 用户相册确认 |
| 2026-12-02 | 智影排队系统上线（下单/排队/领单/回传/聊天室） | 线上实测 9 项全过 |
| 2026-12-02 深夜 | 收费体系：五种方式 + 生码器 + 订单号查询；ADMIN_TOKEN 换新 | 线上实测 |
| 2026-12-03 | 二维码页上线（智影 / 下单页两个码） | `zhongguogit.github.io/qr/` |
| 2026-12-03 | 花屏定案：提示词复杂度 + 分辨率上限，非 bug | 192 简单提示词实测正常 |
| 2026-12-03 | 作战台 r3：五合一命令表 + 关联链路节 + 副本 + JSON | 本地文件已生成 |

---

## 十四、本次会话（2026-12-03）实际完成清单

- ✅ 定位并定案视频花屏（第七章），实测三组数据
- ✅ 确认 `wan_t2v.py` 真实内容与 workflow 参数，排除"嵌入缓存损坏"假设
- ✅ 更新总交接单（本文件）
- ✅ 更新作战台源文件 `fenshen_devbench.html`：总命令表四合一→五合一、新增文生视频五步、实测表、E·智影接单、整节关联链路与全部网址、导航、`meta.revision`→3、`notes` 追加
- ✅ 生成副本：`fenshen_devbench_r3_20261203.html`、`fenshen_devbench_data_r3_20261203.json`
- ⚠️ **未完成**：作战台线上更新（site `37m6qmxnjdy0zml1kcf` 本沙箱无权，见 6.4）
- ⚠️ **未完成**：把 `HANDOVER_20261203.txt` 推到 GitHub Pages（推送命令被中断）

---

## 十五、研发方向：复杂动作（当前最大短板）

### 15.1 问题定义

现状：**单主体、静止或缓慢移动**（站立、坐着、走路）能出片；
**复杂动作**（射击、打斗、翻滚、跑跳、多人交互、精细道具操作）→ 大概率花屏或结构崩坏。

根因：Wan2.1 **1.3B + Q4 量化 + CPU + 256×256 + 9 帧** 这套组合的表达能力不够。
1.3B 本身就是 Wan 家族最小号，Q4 再砍精度，文本理解（UMT5 Q3）也弱，模型"想不出"复杂动作的合理画面，就退化成噪点色块。

**所以这不是修 bug，是要提升能力。** 下面按"见效快 → 见效慢"排序。

### 15.2 路线 A：拆镜头（**零成本，立刻能用，优先做**）

不去硬生成复杂动作，而是**把复杂动作拆成多个简单镜头**，再拼起来：

```
"特工举枪射击"  ← 做不出来
     ↓ 拆
镜头1: "a man standing, holding a gun, cinematic"   （静态，能出）
镜头2: "close up of a hand on a gun trigger"        （特写，能出）
镜头3: "a gun firing, smoke, close up"              （特写，能出）
     ↓ concat.py 拼接
成片效果 = 复杂动作叙事
```

- 工具已就绪：`concat.py`（`~/vidwork/shots/01.mp4 02.mp4 ...` → `drama.mp4`）
- 电影本来就靠剪辑，**分镜是正路，不是妥协**
- 成本：每镜头 20~45 分钟，一条 3 镜头片子 ≈ 1.5~2 小时

### 15.3 路线 B：图生视频（I2V）替代纯文生（**见效快，值得优先验证**）

先用 SD1.5 出一张**构图正确的定妆照**，再用 Wan 的 I2V 模式让画面动起来。
图像阶段能精确控制主体、姿势、构图；视频阶段只负责"动"，模型压力小很多，复杂动作稳定性明显提升。

- 现状：手机有 `t2i2.py`（出图）✅，但 `zy_agent.py` 目前走的是 **T2V**（纯文本）
- 要做的：找/写一个 `wan_i2v.py`，workflow 与 `wan_t2v.py` 基本相同，差别是
  `EmptyHunyuanLatentVideo` → `VAEEncode(参考图)`，并调低 denoise（约 0.6~0.8）或换 I2V 专用 unet
- 先手动验证一条，跑通了再考虑接进 `zy_agent.py`

### 15.4 路线 C：提参数（**低成本，边际收益递减**）

| 参数 | 现状 | 可试 | 说明 |
|---|---|---|---|
| 步数 | 20 | 25~30 | 细节更实，时间 +25%~50%，花屏可能略缓 |
| seed | 固定 42 | 随机 + 多条挑一条 | 同提示词多跑几次，挑不花的那条（**最省事的兜底**） |
| negative | `blurry, low quality` | 加 `distorted, glitch, artifacts, motion blur, deformed` | 对花屏有一定压制 |
| shift | 8.0 | 5.0~12.0 | ModelSamplingSD3 的 shift，影响运动幅度 |
| sampler | euler/simple | dpmpp_2m / uni_pc + normal karras | 部分组合更稳 |
| 分辨率 | 256×256 | 320×320（先测内存） | 画面更清楚，但 OOM 风险高 |

**顺序建议**：先试 negative + seed 多次（几乎零成本），再试步数，最后碰 shift/sampler。

### 15.5 路线 D：换模型 / 换硬件（**效果最大，成本最高**）

| 方案 | 收益 | 门槛 |
|---|---|---|
| `wan13b_q5/q6.gguf` | 精度更高 | 内存 2G 不够，会 OOM |
| Wan2.2 TI2V-**5B** | 画质与动作能力明显提升 | 需 8G+ 内存或量化到极低（慢到不可用） |
| 云端 GPU 跑（租显卡） | 一步到位，可上 480×832、33 帧 | 要花钱，与"手机离线"定位冲突 |
| 换 `umt5_q5/q8` | 文本理解更准 | 内存压力大 |

**判断**：在现有 5.6G 内存手机上，路线 D 基本走不通。**真正可行的是 A + B + C。**

### 15.6 建议的验证顺序（省积分版）

1. **C 的廉价部分**：同提示词换 negative + seed 跑 2 条，看花屏是否缓解（约 40 分钟）
2. **A 拆镜头**：把用户最想做的那个复杂动作拆成 3 个简单镜头，`concat.py` 拼出来给用户看效果
3. **B 图生视频**：写 `wan_i2v.py` 手动验证一条（最值得投入的长期方向）
4. 只有 1~3 都不满意，才讨论换硬件/上云

### 15.7 对客户的话术（别承诺做不到的）

- 能接：单人或单物体、简单动作、氛围/场景/情绪镜头、定妆照、产品展示
- 不接或需拆镜：打斗、多人互动、快速运动、复杂道具操作
- 对外统一写"AI 生成 5 秒短视频"，并标注「AI 合成」
