#!/usr/bin/env python3
"""智影网关拆镜自检。

不启动 worker、不抢单、不影响正在处理的订单。
只读取 ~/vidwork/.llm，调用一次 /chat/completions 看能不能拆出镜头。
成功会打印 3 个镜头；失败只打印原因，原 worker 通道完全不受影响。

用法（手机 Termux）：
  curl -sL https://zhongguogit.github.io/zy/test_gateway.py -o ~/vidwork/test_gateway.py
  python3 ~/vidwork/test_gateway.py
"""
import os
import sys

sys.path.insert(0, os.path.expanduser("~/vidwork"))
import agent  # noqa: E402

print("=== 智影网关拆镜自检 ===")
base, key, model = agent._zy_llm_conf()
print("base :", base or "(空)")
print("key  :", (key[:8] + "…" + key[-4:]) if key else "(空)")
print("model:", model)

if not base or not key:
    print("❌ 没读到 base 或 key，请检查 ~/vidwork/.llm 是不是三行都写对了。")
    sys.exit(1)

story = "神农降临人间，菜农丰收，厨房炒菜，村里摆宴庆祝"
print("\n正在调用网关拆 3 镜（最多等 45 秒）…")
shots = agent._llm_gateway_split(story, 3)
if shots:
    print("✅ 网关拆镜成功，得到 %d 镜：" % len(shots))
    for i, s in enumerate(shots, 1):
        print("  镜%d: %s" % (i, s))
    sys.exit(0)

print("❌ 网关没返回可用结果（看上面的错误行）。")
print("   不影响原来的拆镜通道——worker 没配好时会自动用原通道。")
sys.exit(2)
