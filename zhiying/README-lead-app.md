# 磁力获客 · 真实版 接入说明

## 本次文件
- `index.html`：覆盖仓库 `zhiying/index.html`（基于最新 `main` 最小改动）
- `lead-app.html`：新增到 `zhiying/lead-app.html`（由 `magnetic-lead-app.html` 复制，仅补充窄屏响应式样式）
- 原 `demo.html` 未改动，原「🧲 磁力获客」入口保持不变。

## 改动内容
- 左侧「功能」导航新增按钮 `#btnLead`：“🧲 磁力获客 · 真实版”。
- 新增右侧抽屉 `#leadPanel`（复用 `.artp` 样式，内含 `iframe#leadF`，首次打开加载 `./lead-app.html`）。
- 新增 `openLead()` / `closeLead()`：打开时收起左栏（与 `openArt()` 一致）；与 `artPanel` 互斥，不会同时叠开。
- 原 `#btnArt`、`#artTab`、`#artPanel`、`#artF`、`demo.html` 保持不变。
- `lead-app.html` 在 `@media (max-width: 440px)` 下改为单列表单、按钮/工具栏换行，适配右侧抽屉 `min(94vw, 540px)`。

## 上线步骤
1. 将本目录 `index.html` 覆盖 `zhongguogit/zhongguogit.github.io` 仓库的 `zhiying/index.html`。
2. 将 `lead-app.html` 放到 `zhiying/lead-app.html`（必须与 `index.html` 同目录/同源；HTTPS 页面不能 iframe 本地 `file://`）。
3. 提交并推送到 `main` 分支，GitHub Pages 自动发布，无需构建。
4. 可选：将本说明提交到 `zhiying/README-lead-app.md`。

## 验收
- 打开 `/zhiying/`，左侧「功能」出现“🧲 磁力获客 · 真实版”。
- 点击后右侧抽屉加载获客应用，左栏收起；点击 `#leadX` 可关闭。
- 原「🧲 磁力获客」和右缘“磁力获客”标签仍加载 `demo.html`，原功能不受影响。
- 抽屉宽度 540px 与手机 94vw 下无横向滚动；表单录入、搜索、导出正常。

## 说明
- 获客应用数据保存在浏览器本地 `localStorage`（键 `magnetic-lead-v1`）。
- 回滚：恢复原 `zhiying/index.html` 并删除 `zhiying/lead-app.html` 即可。
