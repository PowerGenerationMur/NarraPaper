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

// How many phones opened the app on each day in Baghdad. Only the day, the kind of phone and a number are kept: no address, no mark of a phone, no time.
const ON = ['android', 'iphone', 'web'], today = () => new Date(Date.now() + 108e5).toISOString().slice(0, 10);
async function count(q, url, days) {
  const cors = { 'access-control-allow-origin': '*', 'cache-control': 'no-store' }, on = url.searchParams.get('on');
  if (q.method !== 'POST') return new Response('', { status: 405, headers: cors });
  if (!ON.includes(on)) return new Response('', { status: 400, headers: cors });
  if (!days) return new Response('', { status: 503, headers: cors });
  try { await days.prepare('INSERT INTO days (day, kind, n) VALUES (?1, ?2, 1) ON CONFLICT (day, kind) DO UPDATE SET n = n + 1').bind(today(), on).run() } catch { return new Response('', { status: 503, headers: cors }) }
  return new Response(null, { status: 204, headers: cors });
}
// People who asked for the trial version, by their own hand (the page behind the app's name): a name, an e-mail, the kind of phone and the day. No internet address.
async function join(q, box) {
  const say = status => new Response(status === 204 ? null : '', { status, headers: { 'access-control-allow-origin': '*', 'cache-control': 'no-store' } });
  if (q.method !== 'POST') return say(405);
  const said = await q.text().catch(() => ''); let x = null; if (said.length < 1000) try { x = JSON.parse(said) } catch { }
  const name = typeof x?.name === 'string' ? x.name.replace(/[\p{Cc}\p{Cf}]/gu, ' ').trim() : '', email = typeof x?.email === 'string' ? x.email.trim().toLowerCase() : '';
  if (!name || name.length > 60 || email.length > 120 || !/^[^\s@,;<>"]+@[a-z0-9.-]+\.[a-z]{2,}$/.test(email)) return say(400);
  if (!box) return say(503);
  try {
    // A stranger cannot fill the list: so many in a day, and so many in all. An e-mail that is there already stays as it is, and the answer does not tell.
    const n = await box.prepare('SELECT COUNT(*) AS n, COALESCE(SUM(day = ?1), 0) AS d FROM testers').bind(today()).first();
    if (n.n >= 2000 || n.d >= 300) return say(429);
    await box.prepare('INSERT INTO testers (email, name, kind, day) VALUES (?1, ?2, ?3, ?4) ON CONFLICT (email) DO NOTHING').bind(email, name, ON.includes(x.on) ? x.on : 'web', today()).run();
  } catch { return say(503) }
  return say(204);
}
const safe = x => String(x).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), KIND = { android: 'أندرويد', iphone: 'آيفون', web: 'ويب' };
const print = async x => new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(x)));
// The numbers, for the owner alone. Without a password on the site there is no such page.
async function numbers(q, env) {
  if (!env.NUMBERS_PASSWORD || !env.COUNTS) return new Response('Not found', { status: 404 });
  let said = ''; try { said = new TextDecoder().decode(Uint8Array.from(atob((q.headers.get('authorization') || '').replace(/^Basic /, '')), c => c.charCodeAt(0))).replace(/^[^:]*:/, '') } catch { }
  const [a, b] = await Promise.all([print(said), print(env.NUMBERS_PASSWORD)]); let off = 0; for (let i = 0; i < 32; i++) off |= a[i] ^ b[i];
  if (off) return new Response('NarraPaper', { status: 401, headers: { 'www-authenticate': 'Basic realm="NarraPaper", charset="UTF-8"', 'cache-control': 'no-store' } });
  const { results } = await env.COUNTS.prepare('SELECT day, kind, n FROM days WHERE day > ?1 ORDER BY day DESC').bind(new Date(Date.now() + 108e5 - 30 * 864e5).toISOString().slice(0, 10)).all(), by = {};
  for (const r of results) (by[r.day] ??= {})[r.kind] = r.n;
  const people = (await env.COUNTS.prepare('SELECT email, name, kind, day FROM testers ORDER BY day DESC, name').all().catch(() => ({ results: [] }))).results, mails = people.filter(p => p.kind !== 'iphone').map(p => p.email).join(', ');
  const sum = x => ON.reduce((s, k) => s + (x[k] || 0), 0), rows = Array.from({ length: 30 }, (_, i) => new Date(Date.now() + 108e5 - i * 864e5).toISOString().slice(0, 10)).map(d => [d, by[d] || {}]), most = Math.max(1, ...rows.map(r => sum(r[1]))), week = rows.slice(1, 8).reduce((s, r) => s + sum(r[1]), 0) / 7;
  return new Response(`<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>أرقام NarraPaper</title><style>body{margin:0;background:#2a1508;color:#fff3d6;font:16px/1.5 system-ui,sans-serif}main{max-width:640px;margin:auto;padding:24px 16px}h1{font-size:22px;margin:0 0 16px}.top{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:20px}.top div{background:#fff3d6;color:#2a1508;border-radius:14px;padding:12px 16px}.top b{display:block;font-size:34px;line-height:1.2}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{padding:7px 6px;text-align:start;border-bottom:1px solid #ffffff22}th{color:#ffc862;font-weight:600}td:first-child{white-space:nowrap}i{display:block;height:4px;border-radius:2px;background:#ffc862;margin-top:3px}p{color:#e7c587;font-size:14px}</style><main><h1>أرقام NarraPaper</h1><div class="top"><div>اليوم<b>${sum(rows[0][1])}</b></div><div>معدل آخر 7 أيام<b>${Math.round(week)}</b></div></div><table><tr><th>اليوم<th>المجموع<th>أندرويد<th>آيفون<th>ويب</tr>${rows.map(([d, x]) => `<tr><td dir="ltr">${d}<td>${sum(x)}<i style="width:${Math.round(sum(x) / most * 100)}%"></i><td>${x.android || 0}<td>${x.iphone || 0}<td>${x.web || 0}</tr>`).join('')}</table><p>كل جهاز ينحسب مرة باليوم، بتوقيت بغداد. المعدل ما يحسب اليوم لأنه بعده ما كمل. الأرقام تقريبية.</p><h1 style="margin-top:32px">ساعدنا نكبر: ${people.length}</h1>${people.length ? `<p>هذي إيميلات المختبرين، جاهزة للصق في Google Play Console. أصحاب الآيفون بالجدول بس.</p><textarea id="m" readonly dir="ltr" rows="4" style="width:100%;box-sizing:border-box;font:14px monospace;border-radius:10px;padding:10px">${safe(mails)}</textarea><button onclick="m.select();navigator.clipboard.writeText(m.value).then(()=>this.textContent='انّسخت')" style="font:600 16px system-ui;padding:12px 20px;border:0;border-radius:12px;background:#ffc862;color:#2a1508;margin:8px 0 16px">نسخ الإيميلات</button><table><tr><th>الاسم<th>الإيميل<th>الجهاز</tr>${people.map(p => `<tr><td style="white-space:normal">${safe(p.name)}<td dir="ltr" style="overflow-wrap:anywhere">${safe(p.email)}<td>${KIND[p.kind] || ''}</tr>`).join('')}</table>` : '<p>بعد ما سجل أحد.</p>'}</main></html>`, { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex', 'x-content-type-options': 'nosniff' } });
}

export default {
  async fetch(q, env) {
    const url = new URL(q.url), path = url.pathname.slice(1);
    if (path === 'phones') return phones(q, env.PHONES);
    if (path === 'count') return count(q, url, env.COUNTS);
    if (path === 'join') return join(q, env.COUNTS);
    if (path === 'numbers' && q.method === 'GET') return numbers(q, env);
    if (q.method !== 'GET' && q.method !== 'HEAD') return new Response('', { status: 405 });
    if (/^(get|privacy)(\.html)?$/.test(path)) return env.ASSETS.fetch(q);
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
