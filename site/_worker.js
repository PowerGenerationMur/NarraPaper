// The app's own address (Cloudflare Pages, put there by .github/workflows/site.yml). It hands on the web version and the Android app,
// so that nobody has to visit GitHub, and it keeps the phones that want breaking news. Their addresses arrive encrypted; nothing here can read them.
const FROM = 'https://powergenerationmur.github.io/NarraPaper/', RELEASES = 'https://github.com/PowerGenerationMur/NarraPaper/releases/';
const PASS = ['content-type', 'content-range', 'accept-ranges', 'etag', 'last-modified', 'cache-control'];
const json = (x, status = 200) => new Response(JSON.stringify(x), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });

async function phones(q, box) {
  // The free plan allows only a thousand listings a day, and the watch on the news asks every minute and a half. So all phones also stand
  // together under one name, which may be read far more often. It is made anew every hour, in case two phones wrote it at the same moment.
  const kept = JSON.parse(await box.get('all') || 'null'), write = codes => box.put('all', JSON.stringify({ at: kept?.at || 0, codes }));
  if (q.method === 'GET') {
    if (kept && Date.now() - kept.at < 36e5) return json(Object.values(kept.codes));
    const all = {}; let cursor;
    try {
      do { const p = await box.list({ prefix: 'phone ', cursor }); for (const k of p.keys) if (k.metadata?.code) all[k.name.slice(6)] = k.metadata.code; cursor = p.list_complete ? null : p.cursor } while (cursor && Object.keys(all).length < 5000);
      await box.put('all', JSON.stringify({ at: Date.now(), codes: all }));
    } catch (e) { if (!kept) throw e; return json(Object.values(kept.codes)) }
    return json(Object.values(all));
  }
  const x = await q.json().catch(() => null);
  if (!/^[0-9a-f]{64}$/.test(x?.id)) return json({ error: 'id' }, 400);
  if (q.method === 'DELETE') { await box.delete('phone ' + x.id); if (kept) { delete kept.codes[x.id]; await write(kept.codes) } return json({ ok: true }) }
  if (q.method !== 'POST' || !/^NP1\.[\w-]{100,980}$/.test(x.code)) return json({ error: 'code' }, 400);
  await box.put('phone ' + x.id, '', { metadata: { code: x.code } }); if (kept) await write({ ...kept.codes, [x.id]: x.code }); return json({ ok: true });
}

export default {
  async fetch(q, env) {
    const url = new URL(q.url), path = url.pathname.slice(1);
    if (path === 'phones') return phones(q, env.PHONES);
    if (q.method !== 'GET' && q.method !== 'HEAD') return new Response('', { status: 405 });
    if (path === 'get' || path === 'get.html') return env.ASSETS.fetch(q);
    // The agency that agreed, as it is this minute. If it refuses, the page takes the copy on the site.
    if (path === 'live/ar' || path === 'live/en') {
      const r = await fetch((env.AGENCY || 'https://shafaq.com/rss/') + path.slice(5), { headers: { 'user-agent': 'Mozilla/5.0 (Android) NarraPaper/1.0' }, cf: { cacheEverything: true, cacheTtlByStatus: { '200-299': 45, '300-599': 0 } } }).catch(() => null), x = r?.ok ? await r.text() : '';
      return /<item[\s>]/.test(x) ? new Response(x, { headers: { 'content-type': 'text/xml; charset=utf-8', 'cache-control': 'max-age=30' } }) : new Response('', { status: 502 });
    }
    // The radio in the car: the stories on the site, and those whose recording is only a few hours old.
    const car = /^car\/(ar|en)\.json$/.exec(path)?.[1];
    if (car) {
      const [a, b] = await Promise.all([fetch((env.FROM || FROM) + path, { cf: { cacheTtlByStatus: { '200-299': 60, '400-599': 0 } } }), fetch((env.RELEASES || RELEASES) + 'download/now/now.json', { cf: { cacheTtlByStatus: { '200-299': 20, '400-599': 0 } } })].map(x => x.then(r => r.ok ? r.json() : null).catch(() => null)));
      if (!a?.stories) return json({ error: 'none' }, 502);
      const known = new Set(a.stories.map(x => x.id)), last = Object.entries(b || {}).filter(([k, x]) => k.startsWith(car) && x.h && !known.has(x.id)).sort((x, y) => y[1].at - x[1].at).filter(([, x]) => !known.has(x.id) && known.add(x.id));
      return json({ ...a, stories: [...last.map(([key, x]) => ({ id: x.id, key, h: x.h, region: x.region, time: x.time, pic: x.pic, sec: x.t.at(-1) })), ...a.stories].sort((x, y) => y.time - x.time) });
    }
    const voice = /^voice\/(index\.json|[a-z0-9]{4,60}\.mp3)$/.exec(path);
    // The Android app: the newest version, or the very one that version.json named, so that a copy kept on the way is never an older one.
    const apk = path === 'NarraPaper.apk', v = url.searchParams.get('v'), app = apk || path === 'version.json', ask = {};
    for (const h of ['range', 'if-none-match', 'if-modified-since']) if (q.headers.has(h) && voice?.[1] !== 'index.json') ask[h] = q.headers.get(h);
    let r; try { r = await fetch(app ? (env.RELEASES || RELEASES) + (apk && /^\d{1,9}$/.test(v) ? 'download/v1.' + v : 'latest/download') + '/' + path : (env.FROM || FROM) + path, { method: q.method, headers: ask, cf: { cacheTtlByStatus: { '200-299': 60, '400-599': 0 } } }) } catch { r = null }
    // The recordings of the last hours (.github/workflows/now.yml) are not on the site yet.
    const NOW = (env.RELEASES || RELEASES) + 'download/now/';
    if (voice && voice[1] === 'index.json') {
      const [a, b] = await Promise.all([r?.ok ? r.json().catch(() => ({})) : {}, fetch(NOW + 'now.json', { cf: { cacheTtlByStatus: { '200-299': 20, '400-599': 0 } } }).then(x => x.ok ? x.json() : {}).catch(() => ({}))]);
      return new Response(JSON.stringify({ ...b, ...a }), { headers: { 'content-type': 'application/json', 'cache-control': 'no-cache', 'access-control-allow-origin': '*' } });
    }
    if (voice && r?.status === 404) r = await fetch(NOW + voice[1], { method: q.method, headers: ask, cf: { cacheTtlByStatus: { '200-299': 86400, '400-599': 0 } } }).catch(() => null);
    if (!r || r.status >= 400) return new Response(r?.status === 404 ? 'Not found' : 'NarraPaper is not reachable right now. Try again in a minute.', { status: r?.status === 404 ? 404 : 502 });
    const h = new Headers({ 'x-content-type-options': 'nosniff' }); for (const k of PASS) if (r.headers.has(k)) h.set(k, r.headers.get(k));
    if (!r.headers.has('content-encoding') && r.headers.has('content-length')) h.set('content-length', r.headers.get('content-length'));
    if (voice) { h.set('content-type', 'audio/mpeg'); h.set('access-control-allow-origin', '*') }
    if (apk) { h.set('content-type', 'application/vnd.android.package-archive'); h.set('content-disposition', 'attachment; filename="NarraPaper.apk"'); h.set('cache-control', 'no-cache') }
    if (path === 'version.json') { h.set('content-type', 'application/json'); h.set('cache-control', 'no-cache') }
    if (path === 'push.json' && r.status === 200) { const { push, phones } = await r.json(); return json({ push, phones, join: true }) }
    return new Response(r.body, { status: r.status, headers: h });
  }
};
