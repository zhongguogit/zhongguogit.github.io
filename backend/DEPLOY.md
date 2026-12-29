# 后端部署登记

| 项 | 值 |
|---|---|
| 站点 URL | https://37narhmsesgpa26p6gu.traesite.cn |
| Site ID | 37narhmsesgpa26p6gu |
| 最近部署 ID | dep_6b10257ab614a7fb52c74000 |
| 类型 | FunctionWeb (nodejs20)，端口 8000 |
| ADMIN_TOKEN | 见 exec.json 的 runtime.environment |
| 数据存储 | 容器临时盘，重启即清空 |

## build.sh / run.sh（部署时生成，仓库未存）
```
# build.sh
npm install --omit=dev
mkdir -p dist && cp -r server.js package.json public dist/

# run.sh
node server.js
```

## 重新部署步骤
1. 取本目录全部文件
2. 用 deployment 技能部署，指定 exec.json
3. 验证 /api/health 与 /api/queue
4. 重新生成激活码，更新手机 agent.py 的 --base 与 --token
