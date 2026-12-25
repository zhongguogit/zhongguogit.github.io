# 智影 · 改动记录

规则：任何改动，先写记录，再动手。记录必须含：为什么改、改哪个文件、锚点、旧代码、新代码、验证方法、回滚方法。记录里没写的，一律不改。

存放：本文件推送至仓库 zy/changelog.md，手机可用 curl 拉回，不依赖对话存活。

---

## 已完成

### 2026-12-25 S1 三页收口
- 为什么：三份页面（index/order/start）同版本号不同内容，改一处就多两处分叉。
- 文件：zy/order.html、zy/start.html、zy/index.html
- 改动：order/start 整份替换为 521 字节跳转壳（location.replace 到 index.html）；index 版本串 20261222a → 20261225a。
- 原件留存：zy/_legacy/order_20261222a.html、start_20261222a.html
- 验证：order.html 71025 → 521 字节；线上跳转实测生效。
- 回滚：git revert 9a577c3

### 2026-12-25 S2 开关反转
- 为什么：config.json 拉不到时页面默认 open:true，关单最需要可靠时反而自动开门。
- 文件：zy/index.html
- 改动：SITE 默认 open:false；fetch 失败按关单处理；「客户付费/我自己测试」按钮不再覆盖「暂停接单」。
- 验证：断网刷新应显示红色「暂停接单」。
- 回滚：还原 SITE 默认值与 catch 分支。

### 2026-12-25 S2补充 测试免码
- 为什么：「我自己测试」原先只切颜色，提交仍被付款提示拦住。
- 文件：zy/index.html
- 改动：测试模式写本机 zy_test，提交跳过码校验；切回客户付费即清除。
- 验证：浏览器实测状态栏「测试模式：本机免码出单」，按钮变「开始制作（测试免码）」，未产生订单。
- 回滚：删除 zy_test 分支。

### 2026-12-25 worker 补丁A 记忆台账
- 为什么：同一订单被反复领取、反复生成（同一句提示词出八九个版本）。
- 文件：手机 ~/vidwork/agent.py（866 行 / 35167 字节版）
- 改动：新增 DONE_FILE=~/vidwork/.zy_done、_done_ids()、_mark_done()；process() 结束与失败分支记账；main 循环领到已处理单号直接跳过。
- 验证：日志出现「跳过已处理单」；.zy_done 每行一个订单号。
- 回滚：cp agent.py.bak-<时间戳> agent.py

### 2026-12-25 worker 补丁B 自愈腾锁
- 为什么：后端 /api/claim 返回 {"task":null,"reason":"已有任务在跑"}，worker 异常后锁不释放，全线假死。
- 文件：手机 ~/vidwork/agent.py
- 改动：新增 STUCK_FILE=~/.zy_last、_mark_last()、_watch_stuck()；连续 6 次（约 30 秒）收到锁提示就对最后那单发 /fail 腾锁。
- 验证：日志出现「后端锁未释放，尝试释放」。
- 回滚：cp agent.py.bak2-<时间戳> agent.py

---

## 待执行（未动手）

### 快版钉死：3 镜 + 快旁白 + 不受限流影响
- 为什么：快版定位是「3 分镜、语速快、文字尽早念完」。现在 LLM 被 429 限流后会退化成慢旁白截断，语速变慢、视频拉长、开口晚、内容跑偏。
- 文件：手机 ~/vidwork/agent.py
- 锚点与改动：
  1. 约 662 行 `atempo = min(adur / vdur, 2.0)` → 上限改 3.0，保证文字在画面结束前念完。
  2. 约 651 行 `vpath = _build_dubbing(story, vdur, ..., shots=shots)`：快版跳过 LLM 写对白，直接走快旁白，限流不影响语速。
  3. 快版镜头数固定 3，不随退化路径增减。
- 不做的事：不加「旁白版/对白版」档位（慢版走邮箱，已有）；不换引擎；不砍镜数；不并行提交。
- 验证：下一单三镜，日志无「退化旁白」；配音在画面结束前结束；总时长 ≤ 27 分钟。
- 回滚：cp 最近 agent.py.bak-* agent.py; pkill -f agent.py; sleep 2; go

---

## 另案：拆镜备用通道（未动手）
- 为什么：拆镜/对白 LLM（Pollinations）429 后按标点硬切，提示词变差，画面加入无关内容。
- 方向：限流时换备用 LLM，而不是退化。与快版语速改动相互独立。
