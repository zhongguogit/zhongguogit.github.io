/* 智影秀场窗口 · 数据源
   上架一条 = 加一行：
   {type:"ad",   img:"图片网址", title:"广告标题", link:"跳转网址"}   ← 付费广告，优先播放
   {type:"show", img:"图片网址", title:"作品标题", link:"跳转网址",
    author:"作者昵称", order:"智影订单号"}                          ← 免费，秀作品轮播
   分成规则：作品被广告客户相中授权使用 → 作者 70% · 平台 30%（以 order 字段登记归属，人工对账）
   图片建议竖屏比例（如 720x960）。改完推送即生效。 */
window.ZY_SHOWCASE = [
  {type:"ad", img:"https://zhongguogit.github.io/zy/poster_v1.png", title:"喝一口能成为亿万富翁的好酒，智影智能体+圆每一位酒友一个梦想成真的机会！", link:"https://zhongguogit.github.io/"},
  {type:"show", img:"https://zhongguogit.github.io/zy/poster_v1.png", title:"智影海报 · 自力更生 AI 智能体", link:"https://zhongguogit.github.io/zy/", author:"智影官方"},
  {type:"show", img:"https://zhongguogit.github.io/zy/qr_xiadan.png", title:"扫码下单 · 文生图 2 元 / 文生视频 10 元", link:"https://zhongguogit.github.io/zy/", author:"智影官方"}
];
