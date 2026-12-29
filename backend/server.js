/*
 * 智影 · 排队交付后端（最小可跑通版）
 * 无第三方依赖，Node 20+。
 * 启动：ADMIN_TOKEN=xxx PORT=8000 node server.js
 */
const http = require("http");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const PORT = +(process.env.PORT || 8000);
const ADMIN_TOKEN = process.env.ADMIN_TOKEN || "zhiying888";
const ROOT = __dirname;
const PUBLIC = path.join(ROOT, "public");
const DATA_DIR = process.env.DATA_DIR || path.join(require("os").tmpdir(), "zhiying-data");
const RESULT_DIR = path.join(DATA_DIR, "results");
const STATE_FILE = path.join(DATA_DIR, "state.json");

const ETA_SECONDS = { image: 6 * 60, video: 75 * 60 };
const LEASE_MS = 90 * 60 * 1000;
const KINDS = Object.keys(ETA_SECONDS);

fs.mkdirSync(DATA_DIR, { recursive: true });
fs.mkdirSync(RESULT_DIR, { recursive: true });

let state = loadState();
if (!Array.isArray(state.codes)) state.codes = [];

function loadState() {
  try {
    return JSON.parse(fs.readFileSync(STATE_FILE, "utf8"));
  } catch {
    return { orders: [], chat: [], codes: [] };
  }
}

function saveState() {
  const tmp = STATE_FILE + ".tmp";
  fs.writeFileSync(tmp, JSON.stringify(state));
  fs.renameSync(tmp, STATE_FILE);
}


function cleanupStale() {
  let changed = false;
  const now = Date.now();
  for (const o of state.orders) {
    if (o.status === "processing" && o.startedAt && now - o.startedAt > LEASE_MS) {
      o.status = "failed";
      o.finishedAt = now;
      o.error = "超时未完成（超过45分钟），已自动释放";
      changed = true;
    }
  }
  if (changed) saveState();
}

function newId() {
  const alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ";
  let s = "";
  const bytes = crypto.randomBytes(6);
  for (const b of bytes) s += alphabet[b % alphabet.length];
  return "ZY" + s;
}

function newCode() {
  const A = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ";
  const part = n => { let s = ""; const b = crypto.randomBytes(n); for (const x of b) s += A[x % A.length]; return s; };
  return "ZY" + part(4) + "-" + part(4);
}

function queueInfo(order) {
  if (!order) return null;
  const waiting = state.orders
    .filter(o => o.status === "waiting")
    .sort((a, b) => a.createdAt - b.createdAt);
  const processing = state.orders.find(o => o.status === "processing");
  const aheadWaiting = waiting.filter(o => o.createdAt < order.createdAt).length;
  const ahead = aheadWaiting + (processing ? 1 : 0);
  let eta = 0;
  for (const o of waiting) {
    if (o.createdAt >= order.createdAt) break;
    eta += ETA_SECONDS[o.kind] || 600;
  }
  if (processing) {
    const used = Math.floor((Date.now() - processing.startedAt) / 1000);
    eta += Math.max(0, (ETA_SECONDS[processing.kind] || 600) - used);
  }
  return {
    ahead,
    position: ahead + 1,
    etaSeconds: order.status === "waiting" ? eta : 0,
    etaText: order.status === "waiting" ? formatEta(eta) : ""
  };
}

function formatEta(sec) {
  if (sec <= 0) return "马上轮到";
  const m = Math.ceil(sec / 60);
  if (m < 60) return "约 " + m + " 分钟";
  return "约 " + (m / 60).toFixed(1) + " 小时";
}

function publicOrder(o) {
  const info = queueInfo(o);
  return {
    id: o.id,
    kind: o.kind,
    prompt: o.prompt,
    status: o.status,
    createdAt: o.createdAt,
    startedAt: o.startedAt || null,
    finishedAt: o.finishedAt || null,
    resultUrl: o.resultUrl || null,
    resultType: o.resultType || null,
    error: o.error || null,
    ahead: info ? info.ahead : 0,
    position: info ? info.position : 0,
    etaText: info ? info.etaText : ""
  };
}

function json(res, code, data) {
  const body = JSON.stringify(data);
  res.writeHead(code, {
    "Content-Type": "application/json; charset=utf-8",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type, X-Token",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS"
  });
  res.end(body);
}

function readBody(req, limit = 40 * 1024 * 1024) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on("data", c => {
      size += c.length;
      if (size > limit) {
        reject(new Error("body too large"));
        req.destroy();
        return;
      }
      chunks.push(c);
    });
    req.on("end", () => {
      const raw = Buffer.concat(chunks).toString("utf8");
      if (!raw) return resolve({});
      try {
        resolve(JSON.parse(raw));
      } catch {
        reject(new Error("invalid json"));
      }
    });
    req.on("error", reject);
  });
}

function isAdmin(req) {
  return (req.headers["x-token"] || "") === ADMIN_TOKEN;
}

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".mp4": "video/mp4",
  ".svg": "image/svg+xml"
};

function serveStatic(req, res, pathname) {
  let rel = decodeURIComponent(pathname);
  if (rel === "/") rel = "/index.html";
  let file;
  if (rel.startsWith("/results/")) {
    file = path.join(RESULT_DIR, rel.slice("/results/".length));
    if (!file.startsWith(RESULT_DIR)) return json(res, 403, { error: "forbidden" });
  } else {
    file = path.join(PUBLIC, rel);
    if (!file.startsWith(PUBLIC)) return json(res, 403, { error: "forbidden" });
  }
  fs.readFile(file, (err, buf) => {
    if (err) {
      res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
      res.end("not found");
      return;
    }
    res.writeHead(200, {
      "Content-Type": MIME[path.extname(file).toLowerCase()] || "application/octet-stream",
      "Cache-Control": rel.startsWith("/results/") ? "public, max-age=31536000" : "no-store"
    });
    res.end(buf);
  });
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");
  const p = url.pathname;

  if (req.method === "OPTIONS") return json(res, 204, {});

  try {
    /* ---------- 健康检查 ---------- */
    if (req.method === "GET" && p === "/api/health") {
      return json(res, 200, { ok: true, ts: Date.now() });
    }

    /* ---------- 页面配置 ---------- */
    if (req.method === "GET" && p === "/api/config") {
      return json(res, 200, {
        ok: true,
        kinds: KINDS.map(k => ({ key: k, label: k === "image" ? "图片" : "视频", eta: ETA_SECONDS[k] }))
      });
    }

    /* ---------- 下单 ---------- */
    if (req.method === "POST" && p === "/api/orders") {
      const body = await readBody(req, 1024 * 1024);
      const prompt = String(body.prompt || "").trim().slice(0, 2000);
      const kind = String(body.kind || "image");
      if (!prompt) return json(res, 400, { error: "请填写提示词" });
      if (!KINDS.includes(kind)) return json(res, 400, { error: "不支持的类型" });
      const codeStr = String(body.code || "").trim().toUpperCase();
      if (codeStr) {
        const c = state.codes.find(x => x.code === codeStr);
        if (!c || c.uses <= 0) return json(res, 402, { error: "激活码无效或已用完，请付款后找客服领取" });
        if (c.kind !== "any" && c.kind !== kind) return json(res, 400, { error: c.kind === "image" ? "该激活码只能出图片" : "该激活码只能出视频" });
        c.uses -= 1;
      }
      const order = {
        id: newId(),
        kind,
        prompt,
        status: "waiting",
        code: codeStr,
        createdAt: Date.now(),
        startedAt: null,
        finishedAt: null,
        resultUrl: null,
        resultType: null,
        error: null
      };
      state.orders.push(order);
      saveState();
      return json(res, 200, { ok: true, order: publicOrder(order) });
    }

    /* ---------- 查询单条 ---------- */
    const orderMatch = p.match(/^\/api\/orders\/([A-Z0-9]+)$/);
    if (req.method === "GET" && orderMatch) {
      const o = state.orders.find(x => x.id === orderMatch[1]);
      if (!o) return json(res, 404, { error: "订单不存在" });
      return json(res, 200, { ok: true, order: publicOrder(o) });
    }

    /* ---------- 队伍概览 ---------- */
    if (req.method === "GET" && p === "/api/queue") {
      cleanupStale();
      const waiting = state.orders.filter(o => o.status === "waiting").length;
      const processing = state.orders.filter(o => o.status === "processing").length;
      const done = state.orders.filter(o => o.status === "done").length;
      const recent = state.orders
        .slice()
        .sort((a, b) => b.createdAt - a.createdAt)
        .slice(0, 20)
        .map(publicOrder);
      return json(res, 200, { ok: true, waiting, processing, done, recent });
    }

    /* ---------- 手机领单 ---------- */
    if (req.method === "POST" && p === "/api/claim") {
      if (!isAdmin(req)) return json(res, 401, { error: "token 错误" });
      cleanupStale();
      if (state.orders.some(o => o.status === "processing")) {
        return json(res, 200, { ok: true, task: null, reason: "已有任务在跑" });
      }
      const next = state.orders
        .filter(o => o.status === "waiting")
        .sort((a, b) => a.createdAt - b.createdAt)[0];
      if (!next) return json(res, 200, { ok: true, task: null, reason: "队列为空" });
      next.status = "processing";
      next.startedAt = Date.now();
      saveState();
      return json(res, 200, { ok: true, task: publicOrder(next) });
    }

    /* ---------- 手机回传成品 ---------- */
    const resultMatch = p.match(/^\/api\/tasks\/([A-Z0-9]+)\/result$/);
    if (req.method === "POST" && resultMatch) {
      if (!isAdmin(req)) return json(res, 401, { error: "token 错误" });
      const o = state.orders.find(x => x.id === resultMatch[1]);
      if (!o) return json(res, 404, { error: "订单不存在" });
      const body = await readBody(req);
      const ext = String(body.ext || "").toLowerCase();
      if (!["png", "jpg", "jpeg", "webp", "mp4"].includes(ext)) {
        return json(res, 400, { error: "ext 不支持" });
      }
      const b64 = String(body.base64 || "");
      if (!b64) return json(res, 400, { error: "缺少 base64" });
      const buf = Buffer.from(b64, "base64");
      if (!buf.length) return json(res, 400, { error: "文件为空" });
      const name = o.id + "." + ext;
      fs.writeFileSync(path.join(RESULT_DIR, name), buf);
      o.status = "done";
      o.finishedAt = Date.now();
      o.resultUrl = "/results/" + name;
      o.resultType = ext === "mp4" ? "video" : "image";
      o.error = null;
      saveState();
      return json(res, 200, { ok: true, order: publicOrder(o) });
    }

    /* ---------- 手机标记失败 ---------- */
    const failMatch = p.match(/^\/api\/tasks\/([A-Z0-9]+)\/fail$/);
    if (req.method === "POST" && failMatch) {
      if (!isAdmin(req)) return json(res, 401, { error: "token 错误" });
      const o = state.orders.find(x => x.id === failMatch[1]);
      if (!o) return json(res, 404, { error: "订单不存在" });
      const body = await readBody(req, 1024 * 1024);
      o.status = "failed";
      o.finishedAt = Date.now();
      o.error = String(body.error || "生成失败").slice(0, 500);
      saveState();
      return json(res, 200, { ok: true, order: publicOrder(o) });
    }

    /* ---------- 生码 / 查码 / 激活 ---------- */
    if (req.method === "POST" && p === "/api/admin/codes") {
      if (!isAdmin(req)) return json(res, 401, { error: "token 错误" });
      const body = await readBody(req, 64 * 1024);
      const kind = String(body.kind || "image");
      if (!KINDS.includes(kind) && kind !== "any") return json(res, 400, { error: "不支持的类型" });
      const uses = Math.max(1, Math.min(100, parseInt(body.uses || 1, 10) || 1));
      const item = { code: newCode(), kind, uses, total: uses, createdAt: Date.now() };
      state.codes.push(item);
      saveState();
      return json(res, 200, { ok: true, item });
    }
    if (req.method === "GET" && p === "/api/admin/codes") {
      if (!isAdmin(req)) return json(res, 401, { error: "token 错误" });
      const list = state.codes.slice().sort((a, b) => b.createdAt - a.createdAt).slice(0, 100);
      return json(res, 200, { ok: true, list });
    }
    if (req.method === "POST" && p === "/api/activate") {
      const body = await readBody(req, 64 * 1024);
      const codeStr = String(body.code || "").trim().toUpperCase();
      const c = state.codes.find(x => x.code === codeStr);
      if (!c || c.uses <= 0) return json(res, 404, { error: "激活码无效或已用完" });
      return json(res, 200, { ok: true, kind: c.kind, uses: c.uses });
    }

    /* ---------- 聊天室 ---------- */
    if (req.method === "GET" && p === "/api/chat") {
      const after = +(url.searchParams.get("after") || 0);
      const msgs = state.chat.filter(m => m.ts > after).slice(-200);
      return json(res, 200, { ok: true, messages: msgs, serverTime: Date.now() });
    }
    if (req.method === "POST" && p === "/api/chat") {
      const body = await readBody(req, 64 * 1024);
      const text = String(body.text || "").trim().slice(0, 500);
      const name = String(body.name || "访客").trim().slice(0, 20) || "访客";
      if (!text) return json(res, 400, { error: "内容为空" });
      const msg = { id: crypto.randomUUID(), name, text, ts: Date.now() };
      state.chat.push(msg);
      if (state.chat.length > 200) state.chat = state.chat.slice(-200);
      saveState();
      return json(res, 200, { ok: true, message: msg });
    }

    /* ---------- 静态文件 ---------- */
    if (req.method === "GET") return serveStatic(req, res, p);

    return json(res, 404, { error: "not found" });
  } catch (e) {
    return json(res, 500, { error: String(e.message || e) });
  }
});

server.listen(PORT, "0.0.0.0", () => {
  console.log("zhiying queue server on :" + PORT);
  console.log("admin token: " + (ADMIN_TOKEN === "zhiying888" ? "默认 zhiying888（建议改）" : "已自定义"));
});
