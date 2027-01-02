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
// What readers think of the app: stars, a short comment if they like, the kind of phone and the day. The number that the app made up for itself only lets a new rating take the place of the old one.
async function rate(q, box) {
  const say = status => new Response(status === 204 ? null : '', { status, headers: { 'access-control-allow-origin': '*', 'cache-control': 'no-store' } });
  if (q.method !== 'POST') return say(405);
  const said = await q.text().catch(() => ''); let x = null; if (said.length < 3000) try { x = JSON.parse(said) } catch { }
  const text = typeof x?.text === 'string' ? x.text.replace(/[\p{Cc}\p{Cf}]+/gu, ' ').trim() : '';
  if (![1, 2, 3, 4, 5].includes(x?.stars) || typeof x.id !== 'string' || !/^[0-9a-f]{32}$/.test(x.id) || text.length > 300) return say(400);
  if (!box) return say(503);
  try {
    const n = await box.prepare('SELECT COUNT(*) AS n, COALESCE(SUM(day = ?1), 0) AS d FROM ratings').bind(today()).first();
    if (n.n >= 20000 || n.d >= 500) return say(429);
    await box.prepare('INSERT INTO ratings (id, stars, text, kind, day) VALUES (?1, ?2, ?3, ?4, ?5) ON CONFLICT (id) DO UPDATE SET stars = ?2, text = ?3, kind = ?4, day = ?5').bind(x.id, x.stars, text, ON.includes(x.on) ? x.on : 'web', today()).run();
  } catch { return say(503) }
  return say(204);
}
const safe = x => String(x).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), KIND = { android: 'أندرويد', iphone: 'آيفون', web: 'ويب' };
// The numbers and the list of testers, for the owner alone: a page of its own that can stand on the home screen as an app. The password is asked once
// on each phone; after that a signed cookie opens it for a year. A new password ends every cookie. Without a password on the site there is no such page.
const bytes = x => new TextEncoder().encode(x), hex = x => [...new Uint8Array(x)].map(b => b.toString(16).padStart(2, '0')).join('');
const print = async x => hex(await crypto.subtle.digest('SHA-256', bytes(x)));
const same = async (a, b) => { const [x, y] = await Promise.all([print(a), print(b)]); let off = 0; for (let i = 0; i < x.length; i++) off |= x.charCodeAt(i) ^ y.charCodeAt(i); return !off };
const sign = async (x, key) => hex(await crypto.subtle.sign('HMAC', await crypto.subtle.importKey('raw', bytes(key), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']), bytes('numbers ' + x)));
const YEAR = 31536000, TESTERS = 12;
const LOOK = `:root{color-scheme:dark;background:#2c1408}*{box-sizing:border-box}body{margin:0;min-height:100vh;background:linear-gradient(#61331a,#2c1408 60vh) fixed;color:#fff3d6;font:16px/1.55 system-ui,"Segoe UI",Tahoma,sans-serif}main{max-width:640px;margin:auto;padding:max(20px,env(safe-area-inset-top)) 16px max(32px,env(safe-area-inset-bottom))}header{display:flex;align-items:center;gap:12px;margin-bottom:18px}header img{border-radius:11px}h1{font-size:21px;margin:0;flex:1}h2{font-size:18px;margin:28px 0 10px}p{margin:0 0 12px;color:#e7c587;font-size:14px}button,.b{font:600 16px/1.2 system-ui,Tahoma,sans-serif;min-height:46px;padding:12px 18px;border:0;border-radius:12px;background:#ffc862;color:#2a1508;cursor:pointer}.q{background:#ffffff1f;color:#fff3d6}:focus-visible{outline:3px solid #22d3c5;outline-offset:2px}.top{display:grid;grid-template-columns:1fr 1fr;gap:10px}.top div{background:#fff3d6;color:#2a1508;border-radius:14px;padding:11px 14px;font-size:14px;line-height:1.35}.top b{display:block;font-size:32px;line-height:1.2;font-variant-numeric:tabular-nums}.top .wide{grid-column:1/-1}.top .wide span{color:#b87503}li .s{grid-column:1;color:#ffc862;letter-spacing:2px;font-size:15px}.bar{height:9px;border-radius:5px;background:#ffffff2b;overflow:hidden;margin:10px 0 14px}.bar i{display:block;height:100%;border-radius:5px;background:#22d3c5}ul{list-style:none;margin:14px 0 0;padding:0;border-top:1px solid #ffffff26}li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:0 10px;align-items:center;padding:11px 2px;border-bottom:1px solid #ffffff26}li b{overflow-wrap:anywhere}li a{grid-column:1;color:#e7c587;font-size:14px;overflow-wrap:anywhere;direction:ltr;text-align:right;text-decoration:none}li small{grid-column:2;grid-row:1/3;text-align:center;font-size:12.5px;line-height:1.5;color:#e7c587}em{font-style:normal;background:#22d3c5;color:#02292c;border-radius:6px;padding:1px 7px;font-size:12px;font-weight:700;margin-inline-start:6px}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{padding:7px 6px;text-align:start;border-bottom:1px solid #ffffff22}th{color:#ffc862;font-weight:600}td i{display:block;height:4px;border-radius:2px;background:#ffc862;margin-top:3px}summary{cursor:pointer;font-weight:700;font-size:18px;padding:12px 0;margin-top:16px}form{display:grid;gap:12px;margin-top:24px}input{font:18px system-ui;padding:13px 14px;border-radius:12px;border:1px solid #d9a441;background:#1f1108;color:#fff3d6;width:100%}#at{font-size:13px;margin:18px 0 0}`;
const page = (body, status, more = {}, script = '') => {
  const once = crypto.randomUUID();
  return new Response(`<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex"><meta name="theme-color" content="#61331a"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><meta name="apple-mobile-web-app-title" content="أرقام نارا"><link rel="manifest" href="/numbers/app.webmanifest"><link rel="icon" href="/icon-192.png"><link rel="apple-touch-icon" href="/icon-180.png"><title>أرقام نارا بيبر</title><style>${LOOK}</style></head><body><main>${body}</main>${script && `<script nonce="${once}">${script}</script>`}</body></html>`, { status, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex', 'x-content-type-options': 'nosniff', 'referrer-policy': 'same-origin', 'content-security-policy': `default-src 'self'; style-src 'unsafe-inline'; script-src 'nonce-${once}'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'`, ...more } });
};
const door = (say, status = 200) => page(`<header><img src="/icon-192.png" alt="" width="46" height="46"><h1>أرقام نارا بيبر</h1></header><p>صفحة خاصة بصاحب التطبيق. تكتب كلمة السر مرة وحدة على هذا الجهاز.</p><form method="post" action="/numbers"><input type="text" name="user" value="narrapaper" autocomplete="username" hidden><label for="p">كلمة السر</label><input id="p" name="password" type="password" autocomplete="current-password" required autofocus><p role="alert" style="margin:0;color:#ff9d7a">${say}</p><button>دخول</button></form>`, status);
async function sheet(env) {
  const all = x => x.all().then(r => r.results).catch(() => []), dayOf = i => new Date(Date.now() + 108e5 - i * 864e5).toISOString().slice(0, 10);
  const [days, people, given, words] = await Promise.all([all(env.COUNTS.prepare('SELECT day, kind, n FROM days WHERE day > ?1 ORDER BY day DESC').bind(dayOf(30))), all(env.COUNTS.prepare('SELECT email, name, kind, day FROM testers ORDER BY day DESC, name')), all(env.COUNTS.prepare('SELECT stars, COUNT(*) AS n FROM ratings GROUP BY stars')), all(env.COUNTS.prepare("SELECT stars, text, kind, day FROM ratings WHERE text <> '' ORDER BY day DESC LIMIT 100"))]);
  const votes = given.reduce((s, r) => s + r.n, 0), mean = votes ? (given.reduce((s, r) => s + r.n * r.stars, 0) / votes).toFixed(1) : '';
  const by = {}; for (const r of days) (by[r.day] ??= {})[r.kind] = r.n;
  const sum = x => ON.reduce((s, k) => s + (x[k] || 0), 0), rows = Array.from({ length: 30 }, (_, i) => [dayOf(i), by[dayOf(i)] || {}]), most = Math.max(1, ...rows.map(r => sum(r[1]))), week = rows.slice(1, 8).reduce((s, r) => s + sum(r[1]), 0) / 7;
  // Google Play is only for Android. Who signed up in a browser may have an Android phone too.
  const play = people.filter(p => p.kind !== 'iphone'), now = new Date(Date.now() + 108e5).toISOString().slice(11, 16);
  return `<div class="top"><div>سجلوا بـ«ساعدنا نكبر»<b>${people.length}</b></div><div>مستخدمين اليوم<b>${sum(rows[0][1])}</b></div><div class="wide">تقييم التطبيق<b>${votes ? `${mean} <span aria-label="من 5">★</span>` : 'بعد ماكو'}</b>${votes ? `عدد المقيّمين: ${votes}` : ''}</div></div>
${words.length ? `<details open><summary>تعليقات القراء</summary><ul>${words.map(w => `<li><b><bdi>${safe(w.text)}</bdi></b><span class="s" role="img" aria-label="${w.stars} من 5">${'★'.repeat(w.stars)}${'☆'.repeat(5 - w.stars)}</span><small>${KIND[w.kind] || ''}<br><bdi>${safe(w.day.slice(5).split('-').reverse().join('/'))}</bdi></small></li>`).join('')}</ul></details>` : ''}
<h2>قائمة المسجلين</h2><p style="margin:0">${play.length >= TESTERS ? `كملوا الـ${TESTERS}: عندك ${play.length} للتجربة على Google Play.` : `للتجربة على Google Play: ${play.length} من ${TESTERS}، باقي ${TESTERS - play.length}.`}</p><div class="bar"><i style="width:${Math.min(100, Math.round(play.length / TESTERS * 100))}%"></i></div>
${play.length ? `<button type="button" data-copy="${safe(play.map(p => p.email).join(', '))}">نسخ إيميلات المختبرين</button>` : ''}
${people.length ? `<ul>${people.map(p => `<li><b>${safe(p.name)}${p.day === dayOf(0) ? '<em>اليوم</em>' : ''}</b><a href="mailto:${safe(p.email)}">${safe(p.email)}</a><small>${KIND[p.kind] || ''}<br><bdi>${safe(p.day.slice(5).split('-').reverse().join('/'))}</bdi></small></li>`).join('')}</ul>` : '<p style="margin-top:14px">بعد ما سجل أحد. أول ما يسجل واحد يطلع هنا.</p>'}
<details><summary>المستخدمين كل يوم</summary><p>معدل آخر 7 أيام: ${Math.round(week)}. كل جهاز ينحسب مرة باليوم، بتوقيت بغداد، والأرقام تقريبية.</p><table><tr><th>اليوم<th>المجموع<th>أندرويد<th>آيفون<th>ويب</tr>${rows.map(([d, x]) => `<tr><td><bdi>${d.slice(5).split('-').reverse().join('/')}</bdi><td>${sum(x)}<i style="width:${Math.round(sum(x) / most * 100)}%"></i><td>${x.android || 0}<td>${x.iphone || 0}<td>${x.web || 0}</tr>`).join('')}</table></details>
<p id="at">آخر تحديث <bdi>${now}</bdi></p>`;
}
// The open page asks again every minute, and at once when the owner comes back to it.
const LIVELY = `const S=document.getElementById('sheet');let busy=false;async function again(){if(busy||document.hidden)return;busy=true;try{const r=await fetch('/numbers/sheet',{cache:'no-store'});if(r.status===401)return location.reload();if(r.ok){const was={};S.querySelectorAll('details').forEach(d=>{was[d.querySelector('summary').textContent]=d.open});S.innerHTML=await r.text();S.querySelectorAll('details').forEach(d=>{d.open=was[d.querySelector('summary').textContent]??d.open})}}catch{}finally{busy=false}}
setInterval(again,60000);document.addEventListener('visibilitychange',again);document.getElementById('new').onclick=again;
S.onclick=async e=>{const b=e.target.closest('[data-copy]');if(!b)return;const was=b.textContent;try{await navigator.clipboard.writeText(b.dataset.copy);b.textContent='انّسخت'}catch{prompt('انسخها من هنا',b.dataset.copy)}setTimeout(()=>{b.textContent=was},2000)};`;
async function numbers(q, env, url, path) {
  if (!env.NUMBERS_PASSWORD || !env.COUNTS) return new Response('Not found', { status: 404 });
  const key = env.NUMBERS_PASSWORD, now = Math.floor(Date.now() / 1000), cookie = (v, age) => `np-numbers=${v}; Path=/numbers; Max-Age=${age}; HttpOnly; Secure; SameSite=Lax`;
  if (path === 'numbers/app.webmanifest') return new Response(JSON.stringify({ name: 'أرقام نارا بيبر', short_name: 'أرقام نارا', id: '/numbers', start_url: '/numbers', scope: '/numbers', display: 'standalone', lang: 'ar', dir: 'rtl', background_color: '#2c1408', theme_color: '#61331a', icons: [192, 512].map(n => ({ src: `/icon-${n}.png`, sizes: `${n}x${n}`, type: 'image/png' })) }), { headers: { 'content-type': 'application/manifest+json', 'cache-control': 'max-age=3600' } });
  const [, till, mark] = /(?:^|;\s*)np-numbers=(\d{1,12})\.([0-9a-f]{64})(?:;|$)/.exec(q.headers.get('cookie') || '') || [], known = !!till && +till > now && await same(mark, await sign(till, key));
  if (q.method === 'POST') {
    // Only from this page itself, and not more than thirty wrong passwords an hour from the whole world. A phone that is already in stays in.
    if (q.headers.get('origin') !== url.origin) return new Response('', { status: 403 });
    if (path === 'numbers/out') return new Response(null, { status: 303, headers: { location: '/numbers', 'set-cookie': cookie('', 0) } });
    if (path !== 'numbers') return new Response('', { status: 404 });
    const hour = new Date().toISOString().slice(0, 13), tries = await env.COUNTS.prepare('SELECT n FROM tries WHERE hour = ?1').bind(hour).first().catch(() => null);
    if (tries?.n >= 30) return door('محاولات غلط هواية. جرب بعد ساعة.', 429);
    const said = new URLSearchParams((await q.text().catch(() => '')).slice(0, 2000)).get('password') || '';
    if (!await same(said, key)) { await env.COUNTS.prepare('INSERT INTO tries (hour, n) VALUES (?1, 1) ON CONFLICT (hour) DO UPDATE SET n = n + 1').bind(hour).run().catch(() => { }); return door('كلمة السر غلط.', 401) }
    const end = String(now + YEAR); return new Response(null, { status: 303, headers: { location: '/numbers', 'set-cookie': cookie(`${end}.${await sign(end, key)}`, YEAR), 'cache-control': 'no-store' } });
  }
  if (q.method !== 'GET') return new Response('', { status: 405 });
  if (path === 'numbers/sheet') return known ? new Response(await sheet(env), { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff' } }) : new Response('', { status: 401 });
  if (path !== 'numbers') return new Response('Not found', { status: 404 });
  if (!known) return door('');
  return page(`<header><img src="/icon-192.png" alt="" width="46" height="46"><h1>أرقام نارا بيبر</h1><button type="button" class="q" id="new">تحديث</button></header><div id="sheet">${await sheet(env)}</div><form method="post" action="/numbers/out"><button class="q">خروج من هذا الجهاز</button></form>`, 200, {}, LIVELY);
}

export default {
  async fetch(q, env) {
    const url = new URL(q.url), path = url.pathname.slice(1);
    if (path === 'phones') return phones(q, env.PHONES);
    if (path === 'count') return count(q, url, env.COUNTS);
    if (path === 'join') return join(q, env.COUNTS);
    if (path === 'rate') return rate(q, env.COUNTS);
    if (/^numbers(\/|$)/.test(path)) return numbers(q, env, url, path.replace(/\/$/, ''));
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
    // The recordings of the last hours (.github/workflows/now.yml) are not on the site yet, or they are newer than what it has: a story that was read again.
    const NOW = (env.RELEASES || RELEASES) + 'download/now/', recent = () => fetch(NOW + 'now.json', { cf: { cacheTtlByStatus: { '200-299': 20, '400-599': 0 } } }).then(x => x.ok ? x.json() : {}).catch(() => ({}));
    const said = at => fetch(NOW + voice[1] + (at ? '?' + at : ''), { method: q.method, headers: ask, cf: { cacheTtlByStatus: { '200-299': 86400, '400-599': 0 } } }).catch(() => null), at = /^\?\d{9,11}$/.test(url.search) ? +url.search.slice(1) : 0;
    // The same recording on the site comes first: it got the sound of the studio there (tools/studio.py).
    const here = () => fetch((env.FROM || FROM) + 'voice/index.json', { cf: { cacheTtlByStatus: { '200-299': 60, '400-599': 0 } } }).then(x => x.ok ? x.json() : {}).catch(() => ({})), key = voice?.[1].slice(0, -4);
    let r; if (at && voice && voice[1] !== 'index.json' && (await recent())[key]?.at === at && (await here())[key]?.at !== at) { r = await said(at); if (!r?.ok && r?.status !== 304) r = null }
    if (!r) try { r = await fetch(app ? (env.RELEASES || RELEASES) + (apk && /^\d{1,9}$/.test(v) ? 'download/v1.' + v : 'latest/download') + '/' + path : (env.FROM || FROM) + path, { method: q.method, headers: ask, cf: { cacheTtlByStatus: { '200-299': 60, '400-599': 0 } } }) } catch { r = null }
    if (voice && voice[1] === 'index.json') {
      const [a, b] = await Promise.all([r?.ok ? r.json().catch(() => ({})) : {}, recent()]);
      for (const k in b) if (!(a[k]?.at >= b[k].at)) a[k] = b[k];
      return new Response(JSON.stringify(a), { headers: { 'content-type': 'application/json', 'cache-control': 'no-cache', 'access-control-allow-origin': '*' } });
    }
    if (voice && r?.status === 404) r = await said(at);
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
