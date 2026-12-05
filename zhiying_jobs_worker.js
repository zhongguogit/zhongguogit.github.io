// 智影 · 职业广场 API（Cloudflare Workers 免费版 + KV）
//
// 部署步骤（手机浏览器即可，无需绑卡）：
// 1. dash.cloudflare.com → Workers & Pages → Create → Worker → 起名 zhiying-jobs → Deploy
// 2. 该 Worker → Settings → Variables → KV Namespace Bindings → 添加绑定：
//      变量名 POSTS，选择/新建一个 KV 命名空间
// 3. 同一页 → Variables and Secrets → 添加 Secret：ADMIN_TOKEN = 你自己定的长密码
// 4. Edit code → 把本文件全部内容粘进去 → Deploy
// 5. 复制 Worker 地址（https://xxx.workers.dev），填到 jobs.html 的 ⚙ 设置里
//
// 生成会员激活码（浏览器/命令行都能用）：
//   curl -X POST "https://xxx.workers.dev/api/admin/code" \
//        -H "X-Admin: 你的ADMIN_TOKEN" -H "Content-Type: application/json" \
//        -d '{"days":365,"name":"张三"}'
//
// 免费额度：每天 10 万次读、1000 次写。发帖/回复各算 1 次写。

const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, POST, DELETE, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, X-Code, X-Admin',
};

const TYPES = new Set(['hire', 'seek', 'learn']);
const CAT_RE = /^[a-z]{2,20}$/;

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: { ...CORS, 'Content-Type': 'application/json; charset=utf-8' },
  });

const now = () => Date.now();

function clean(v, max) {
  return String(v == null ? '' : v)
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '')
    .trim()
    .slice(0, max);
}

function randomCode() {
  const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  let s = '';
  const buf = new Uint8Array(8);
  crypto.getRandomValues(buf);
  for (let i = 0; i < 8; i++) s += chars[buf[i] % chars.length];
  return s;
}

async function verifyMember(env, codeRaw) {
  const code = clean(codeRaw, 32).toUpperCase();
  if (!code) return null;
  const raw = await env.POSTS.get('code:' + code);
  if (!raw) return null;
  let m;
  try { m = JSON.parse(raw); } catch { return null; }
  if (m.exp && m.exp < now()) return null;
  return { code, name: m.name || '' };
}

function isAdmin(request, env) {
  return !!env.ADMIN_TOKEN && request.headers.get('X-Admin') === env.ADMIN_TOKEN;
}

export default {
  async fetch(request, env) {
    if (request.method === 'OPTIONS') return new Response(null, { headers: CORS });

    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, '') || '/';

    try {
      if (path === '/api/health') return json({ ok: true, ts: now() });

      /* ---------- 读取帖子列表 ---------- */
      if (path === '/api/posts' && request.method === 'GET') {
        const cat = url.searchParams.get('cat') || '';
        const type = url.searchParams.get('type') || '';
        if (!CAT_RE.test(cat) || !TYPES.has(type)) return json({ error: '参数错误' }, 400);

        const list = await env.POSTS.list({ prefix: `p:${cat}:${type}:`, limit: 200 });
        const posts = await Promise.all(
          list.keys.map((k) => env.POSTS.get(k.name, 'json').catch(() => null))
        );
        const out = posts
          .filter(Boolean)
          .sort((a, b) => (b.ts || 0) - (a.ts || 0));
        return json({ posts: out });
      }

      /* ---------- 发布帖子 ---------- */
      if (path === '/api/posts' && request.method === 'POST') {
        const mem = await verifyMember(env, request.headers.get('X-Code'));
        if (!mem) return json({ error: '需要有效会员激活码' }, 401);

        const b = await request.json().catch(() => ({}));
        const cat = clean(b.cat, 20);
        const type = clean(b.type, 10);
        if (!CAT_RE.test(cat) || !TYPES.has(type)) return json({ error: '参数错误' }, 400);

        const title = clean(b.title, 80);
        const body = clean(b.body, 2000);
        if (!title || !body) return json({ error: '标题和内容不能为空' }, 400);

        const id = `p:${cat}:${type}:${now()}-${Math.random().toString(36).slice(2, 7)}`;
        const post = {
          id,
          cat,
          type,
          title,
          body,
          contact: clean(b.contact, 60),
          nick: clean(b.nick, 20) || mem.name || '匿名',
          code: mem.code.slice(0, 3) + '***',
          ts: now(),
          replies: [],
        };
        await env.POSTS.put(id, JSON.stringify(post));
        return json({ ok: true, post });
      }

      /* ---------- 回复 ---------- */
      if (path === '/api/reply' && request.method === 'POST') {
        const mem = await verifyMember(env, request.headers.get('X-Code'));
        if (!mem) return json({ error: '需要有效会员激活码' }, 401);

        const b = await request.json().catch(() => ({}));
        const id = clean(b.id, 200);
        if (!id.startsWith('p:')) return json({ error: '帖子不存在' }, 404);

        const raw = await env.POSTS.get(id);
        if (!raw) return json({ error: '帖子不存在' }, 404);

        const post = JSON.parse(raw);
        const body = clean(b.body, 1000);
        if (!body) return json({ error: '回复内容不能为空' }, 400);

        post.replies = Array.isArray(post.replies) ? post.replies : [];
        if (post.replies.length >= 100) return json({ error: '回复过多' }, 400);
        post.replies.push({
          nick: clean(b.nick, 20) || mem.name || '匿名',
          body,
          ts: now(),
        });
        await env.POSTS.put(id, JSON.stringify(post));
        return json({ ok: true });
      }

      /* ---------- 激活码登录 ---------- */
      if (path === '/api/login' && request.method === 'POST') {
        const b = await request.json().catch(() => ({}));
        const code = clean(b.code, 32).toUpperCase();
        if (!code) return json({ ok: false, error: '请输入激活码' }, 400);

        const raw = await env.POSTS.get('code:' + code);
        if (!raw) return json({ ok: false, error: '激活码无效' }, 401);

        const m = JSON.parse(raw);
        if (m.exp && m.exp < now()) return json({ ok: false, error: '激活码已过期' }, 401);

        return json({ ok: true, name: m.name || '', exp: m.exp || 0 });
      }

      /* ---------- 管理员：生成激活码 ---------- */
      if (path === '/api/admin/code' && request.method === 'POST') {
        if (!isAdmin(request, env)) return json({ error: '无权限' }, 403);

        const b = await request.json().catch(() => ({}));
        const days = Math.min(3650, Math.max(1, parseInt(b.days, 10) || 365));
        const code = clean(b.code, 32).toUpperCase() || randomCode();
        const exp = now() + days * 86400000;

        await env.POSTS.put('code:' + code, JSON.stringify({
          exp,
          name: clean(b.name, 20),
          ts: now(),
        }));
        return json({ ok: true, code, exp, days });
      }

      /* ---------- 管理员：激活码列表 ---------- */
      if (path === '/api/admin/codes' && request.method === 'GET') {
        if (!isAdmin(request, env)) return json({ error: '无权限' }, 403);

        const list = await env.POSTS.list({ prefix: 'code:', limit: 1000 });
        const codes = await Promise.all(
          list.keys.map(async (k) => {
            const v = await env.POSTS.get(k.name, 'json').catch(() => null);
            return v ? { code: k.name.slice(5), exp: v.exp, name: v.name, ts: v.ts } : null;
          })
        );
        return json({ codes: codes.filter(Boolean).sort((a, b) => (b.ts || 0) - (a.ts || 0)) });
      }

      /* ---------- 管理员：删帖 ---------- */
      if (path === '/api/posts' && request.method === 'DELETE') {
        if (!isAdmin(request, env)) return json({ error: '无权限' }, 403);
        const id = url.searchParams.get('id') || '';
        if (!id.startsWith('p:')) return json({ error: '参数错误' }, 400);
        await env.POSTS.delete(id);
        return json({ ok: true });
      }

      /* ---------- 开发聊天室：读 ---------- */
      if (path === '/api/chat' && request.method === 'GET') {
        const since = parseInt(url.searchParams.get('since'), 10) || 0;
        const log = (await env.POSTS.get('chat:log', 'json')) || [];
        return json({ msgs: log.filter((m) => m.t > since).slice(-100), ts: now() });
      }

      /* ---------- 开发聊天室：发 ---------- */
      if (path === '/api/chat' && request.method === 'POST') {
        const b = await request.json().catch(() => ({}));
        const text = clean(b.text, 300);
        if (!text) return json({ error: '内容不能为空' }, 400);

        const log = (await env.POSTS.get('chat:log', 'json')) || [];
        if (log.length && now() - log[log.length - 1].t < 1200) {
          return json({ error: '发太快了，稍等一秒' }, 429);
        }
        const msg = {
          id: Math.random().toString(36).slice(2, 10),
          nick: clean(b.nick, 16) || '访客',
          text,
          t: now(),
        };
        log.push(msg);
        await env.POSTS.put('chat:log', JSON.stringify(log.slice(-300)));
        return json({ ok: true, msg });
      }

      /* ---------- 管理员：清空聊天室 ---------- */
      if (path === '/api/admin/chat' && request.method === 'DELETE') {
        if (!isAdmin(request, env)) return json({ error: '无权限' }, 403);
        await env.POSTS.delete('chat:log');
        return json({ ok: true });
      }

      return json({ error: '接口不存在' }, 404);
    } catch (e) {
      return json({ error: '服务器错误：' + (e && e.message ? e.message : '未知') }, 500);
    }
  },
};
