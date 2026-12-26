// The app's own address (Cloudflare Pages, put there by .github/workflows/site.yml). It hands on the web version and the Android app,
// so that nobody has to visit GitHub, and it keeps the phones that want breaking news. Their addresses arrive encrypted; nothing here can read them.
const FROM = 'https://powergenerationmur.github.io/NarraPaper/', RELEASES = 'https://github.com/PowerGenerationMur/NarraPaper/releases/';
const PASS = ['content-type', 'content-range', 'accept-ranges', 'etag', 'last-modified', 'cache-control'];
const json = (x, status = 200) => new Response(JSON.stringify(x), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });

async function phones(q, box) {
  if (q.method === 'GET') {
    const all = []; let cursor;
    do { const p = await box.list({ prefix: 'phone ', cursor }); all.push(...p.keys.map(k => k.metadata?.code).filter(Boolean)); cursor = p.list_complete ? null : p.cursor } while (cursor && all.length < 5000);
    return json(all);
  }
  const x = await q.json().catch(() => null);
  if (!/^[0-9a-f]{64}$/.test(x?.id)) return json({ error: 'id' }, 400);
  if (q.method === 'DELETE') { await box.delete('phone ' + x.id); return json({ ok: true }) }
  if (q.method !== 'POST' || !/^NP1\.[\w-]{100,980}$/.test(x.code)) return json({ error: 'code' }, 400);
  await box.put('phone ' + x.id, '', { metadata: { code: x.code } }); return json({ ok: true });
}

export default {
  async fetch(q, env) {
    const url = new URL(q.url), path = url.pathname.slice(1);
    if (path === 'phones') return phones(q, env.PHONES);
    if (q.method !== 'GET' && q.method !== 'HEAD') return new Response('', { status: 405 });
    if (path === 'get' || path === 'get.html') return env.ASSETS.fetch(q);
    // The Android app: the newest version, or the very one that version.json named, so that a copy kept on the way is never an older one.
    const apk = path === 'NarraPaper.apk', v = url.searchParams.get('v'), app = apk || path === 'version.json', ask = {};
    for (const h of ['range', 'if-none-match', 'if-modified-since']) if (q.headers.has(h)) ask[h] = q.headers.get(h);
    let r; try { r = await fetch(app ? (env.RELEASES || RELEASES) + (apk && /^\d{1,9}$/.test(v) ? 'download/v1.' + v : 'latest/download') + '/' + path : (env.FROM || FROM) + path, { method: q.method, headers: ask, cf: { cacheTtlByStatus: { '200-299': 60, '400-599': 0 } } }) } catch { r = null }
    if (!r || r.status >= 400) return new Response(r?.status === 404 ? 'Not found' : 'NarraPaper is not reachable right now. Try again in a minute.', { status: r?.status === 404 ? 404 : 502 });
    const h = new Headers({ 'x-content-type-options': 'nosniff' }); for (const k of PASS) if (r.headers.has(k)) h.set(k, r.headers.get(k));
    if (!r.headers.has('content-encoding') && r.headers.has('content-length')) h.set('content-length', r.headers.get('content-length'));
    if (apk) { h.set('content-type', 'application/vnd.android.package-archive'); h.set('content-disposition', 'attachment; filename="NarraPaper.apk"'); h.set('cache-control', 'no-cache') }
    if (path === 'version.json') { h.set('content-type', 'application/json'); h.set('cache-control', 'no-cache') }
    if (path === 'push.json' && r.status === 200) { const { push, phones } = await r.json(); return json({ push, phones, join: true }) }
    return new Response(r.body, { status: r.status, headers: h });
  }
};
