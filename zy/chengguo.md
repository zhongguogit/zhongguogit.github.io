# 智影成果总档（公网版·零密钥）2026-12-03

## 系统地图

| 部件 | 地址/位置 | 状态 |
|---|---|---|
| 客户下单页 | https://zhongguogit.github.io/zy/ | ✅ 五况模型：付款免码直出 / 输码模式 |
| 后端排队系统 | https://37narhmsesgpa26p6gu.traesite.cn | ✅ 付费免码 + 输码双模式，实测全链贯通 |
| 生码器后台 | https://37narhmsesgpa26p6gu.traesite.cn/admin.html | ✅ 令牌见私存卡 |
| 云引擎客户端 | https://zhongguogit.github.io/zy/zhipu_t2v.py | ✅ 文生视频60秒/1792px/电影级 |
| 长视频装配器 | https://zhongguogit.github.io/zy/zy_long.sh | ✅ 换脸段+生成段+拼接 一条命令 |
| 手机 agent | https://zhongguogit.github.io/zy/agent.py | ✅ 图走本地车间，视频云优先本地兜底 |
| 作战台 | https://zhongguogit.github.io/zy/ | 作战台_r4.html |

## 2026-12-03 当日战果

1. 云引擎（智谱）贯通：花屏老提示词 → 电影级成片，60 秒（手机要 20-45 分钟且必花屏）
2. 后端重建（另一对话框执行），付费免码模式上线，全链端到端实测：下单→0.25秒领单→本地出图5.5分钟→回传→done
3. "令牌失效"假案破获：钥匙从未换过，是鉴权头姿势（X-Token）
4. 长视频路线定案：模板视频+客户照片=Wan-Animate(Mix)动作迁移（百炼API/魔搭待接）；v0 装配器已用现成件拼成（run_swap.sh + zhipu_t2v.py + ffmpeg）
5. 品牌定案：智能体+（人人都有智能体，加号才是我们）

## 命令速查（密钥用 XXX 代替，见私存卡）

```bash
# 手机 agent 启动（接单）
export ZP_TOKEN=XXX
pkill -f zy_agent.py; termux-wake-lock
python3 ~/vidwork/zy_agent.py --base https://37narhmsesgpa26p6gu.traesite.cn --token XXX

# 单条文生视频（云引擎）
python3 ~/vidwork/zhipu_t2v.py "提示词" ~/storage/downloads/

# 长视频装配（模板视频在 video/src/，参考照在 video/in/faces/）
bash ~/vidwork/zy_long.sh "开场提示词"
```

## 待办（优先级序）

1. P1 止血：提示词拆镜头（复杂动作拆成简单镜头序列，云引擎逐镜生成）
2. 魔搭/百炼令牌注册（wan-animate 电影级换人，当前被验证码卡住，择日电脑上办）
3. 剧本官 v1：一句话→GLM拆分镜→逐镜云引擎→拼接=一句话出超短剧（~30行）
4. 模板商店进货器（Pexels 可商用素材 API）
5. 前端视频预估时间文案改 45-60 分钟；作战台长期安置
