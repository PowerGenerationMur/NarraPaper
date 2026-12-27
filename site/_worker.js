// The app's own address (Cloudflare Pages, put there by .github/workflows/site.yml). It hands on the web version and the Android app,
// so that nobody has to visit GitHub, and it keeps the phones that want breaking news. Their addresses arrive encrypted; nothing here can read them.
// The test copy (.github/workflows/beta.yml, env.BETA) carries its own page and app, and takes only the news and the recordings from the real site.
const FROM = 'https://powergenerationmur.github.io/NarraPaper/', RELEASES = 'https://github.com/PowerGenerationMur/NarraPaper/releases/';
const PASS = ['content-type', 'content-range', 'accept-ranges', 'etag', 'last-modified', 'cache-control'], TRIES = 20;
// The page names what it may load itself (tools/csp.mjs). These keep other sites from framing it and it from the camera, the microphone and the like.
const SAFE = { 'x-content-type-options': 'nosniff', 'x-frame-options': 'DENY', 'content-security-policy': "frame-ancestors 'none'", 'referrer-policy': 'strict-origin-when-cross-origin', 'strict-transport-security': 'max-age=31536000', 'permissions-policy': 'camera=(), microphone=(), geolocation=(), payment=(), usb=()', 'cross-origin-opener-policy': 'same-origin' };
const json = (x, status = 200) => new Response(JSON.stringify(x), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
const text = new TextEncoder(), raw = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));

/* Only the watch on the news may read the list: it signs its question with the key whose public half is in push.json (tools/phones.mjs, pass). */
async function watch(q, pub) {
  const m = (q.headers.get('authorization') || '').match(/^NP1 (\d{13})\.([\w-]{86})$/); if (!m || Math.abs(Date.now() - m[1]) > 3e5) return false;
  try { const k = await crypto.subtle.importKey('raw', raw(await pub()), { name: 'ECDSA', namedCurve: 'P-256' }, false, ['verify']); return await crypto.subtle.verify({ name: 'ECDSA', hash: 'SHA-256' }, k, raw(m[2]), text.encode(`NarraPaper phones ${q.method} ${m[1]}`)) } catch { return false }
}
async function phones(q, box, pub, home) {
  const known = await watch(q, pub);
  if (q.method === 'GET') {
    if (!known) return json({ error: 'not for you' }, 401);
    const all = []; let cursor;
    do { const p = await box.list({ prefix: 'phone ', cursor }); all.push(...p.keys.filter(k => k.metadata?.code).map(k => ({ id: k.name.slice(6), code: k.metadata.code }))); cursor = p.list_complete ? null : p.cursor } while (cursor && all.length < 20000);
    return json(all);
  }
  if (q.method !== 'POST' && q.method !== 'DELETE') return json({ error: 'method' }, 405);
  if (!known) {
    // Another site's page can't sign anybody up, and one connection only so many phones in an hour. Its address is kept for that hour, as a fingerprint.
    const from = q.headers.get('origin'); if (from && from !== home) return json({ error: 'origin' }, 403);
    const ip = q.headers.get('cf-connecting-ip'); if (ip) {
      const k = 'try ' + [...new Uint8Array(await crypto.subtle.digest('SHA-256', text.encode(ip + new Date().toISOString().slice(0, 13))))].slice(0, 12).map(b => b.toString(16).padStart(2, '0')).join(''), n = +await box.get(k) || 0;
      if (n >= TRIES) return json({ error: 'too many' }, 429); await box.put(k, String(n + 1), { expirationTtl: 3600 });
    }
  }
  const body = await q.text(); if (body.length > 2000) return json({ error: 'size' }, 413);
  let x = null; try { x = JSON.parse(body) } catch { }
  if (!/^[0-9a-f]{64}$/.test(x?.id)) return json({ error: 'id' }, 400);
  if (q.method === 'DELETE') { await box.delete('phone ' + x.id); return json({ ok: true }) }
  if (typeof x.code !== 'string' || !/^NP1\.[\w-]{100,980}$/.test(x.code)) return json({ error: 'code' }, 400);
  await box.put('phone ' + x.id, '', { metadata: { code: x.code } }); return json({ ok: true });
}

async function answer(q, env) {
  const url = new URL(q.url), path = url.pathname.slice(1), own = env.BETA && !/^(voice|feeds)\//.test(path);
  const mine = p => env.ASSETS.fetch(new Request(new URL('/' + p, url))), push = async () => (await (env.BETA ? mine('push.json') : fetch((env.FROM || FROM) + 'push.json', { cf: { cacheTtlByStatus: { '200-299': 60, '400-599': 0 } } }))).json();
  if (path === 'phones') return phones(q, env.PHONES, async () => (await push()).push, url.origin);
  if (q.method !== 'GET' && q.method !== 'HEAD') return new Response('', { status: 405 });
  if (path === 'get' || path === 'get.html') return env.ASSETS.fetch(q);
  // The Android app: the newest version, or the very one that version.json named, so that a copy kept on the way is never an older one.
  const apk = path === 'NarraPaper.apk', v = url.searchParams.get('v'), app = apk || path === 'version.json', ask = {};
  for (const h of ['range', 'if-none-match', 'if-modified-since']) if (q.headers.has(h)) ask[h] = q.headers.get(h);
  let r; try { r = own ? await env.ASSETS.fetch(q) : await fetch(app ? (env.RELEASES || RELEASES) + (apk && /^\d{1,9}$/.test(v) ? 'download/v1.' + v : 'latest/download') + '/' + path : (env.FROM || FROM) + path, { method: q.method, headers: ask, cf: { cacheTtlByStatus: { '200-299': 60, '400-599': 0 } } }) } catch { r = null }
  if (!r || r.status >= 400) return new Response(r?.status === 404 ? 'Not found' : 'NarraPaper is not reachable right now. Try again in a minute.', { status: r?.status === 404 ? 404 : 502 });
  const h = new Headers(); for (const k of [...PASS, ...(own ? ['location'] : [])]) if (r.headers.has(k)) h.set(k, r.headers.get(k));
  if (!r.headers.has('content-encoding') && r.headers.has('content-length')) h.set('content-length', r.headers.get('content-length'));
  if (apk) { h.set('content-type', 'application/vnd.android.package-archive'); h.set('content-disposition', 'attachment; filename="NarraPaper.apk"'); h.set('cache-control', 'no-cache') }
  if (path === 'version.json') { h.set('content-type', 'application/json'); h.set('cache-control', 'no-cache') }
  if (path === 'push.json' && r.status === 200) { const { push, phones } = await r.json(); return json({ push, phones, join: true }) }
  return new Response(r.body, { status: r.status, headers: h });
}
export default {
  async fetch(q, env) { const r = await answer(q, env), out = new Response(r.body, r); for (const k in SAFE) out.headers.set(k, SAFE[k]); return out }
};
